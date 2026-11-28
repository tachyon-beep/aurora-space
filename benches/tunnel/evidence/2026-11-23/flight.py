import json, os, tempfile, time, uuid
from pathlib import Path

station = Path('/station/in/station.json')
env = json.loads(station.read_text())
run = env['run']
obs = open('/station/out/observations.ndjson', 'rb')
channels = {}
evidence = {}
wall_end = time.monotonic() + 150

def pump():
    while True:
        start = obs.tell()
        line = obs.readline()
        if not line.endswith(b'\n'):
            obs.seek(start)
            break
        r = json.loads(line)
        if r['run'] == run:
            channels.setdefault(r['channel'], {})[r['sample_met_ms']] = r['value']
    if time.monotonic() > wall_end:
        raise ValueError('observation deadline')

def wait(fn):
    while True:
        pump()
        result = fn()
        if result is not None:
            return result
        time.sleep(.002)

def clock():
    return max(channels.get('control.position', {-1:None}))

def guard(p):
    if p.get('hatch.equalize') != 'CLOSED' or p.get('ecs.direct_o2') != 0:
        raise ValueError('hatch or direct oxygen position outside test configuration')

def select(mode):
    pump()
    t = clock()
    guard(channels['control.position'][t])
    msg = json.loads(station.read_text())
    if msg['run'] != run:
        raise ValueError('run changed')
    msg['submission'] = dict(id=uuid.uuid4().hex, expires_at_met_ms=t+5000, actions=[dict(control='tunnel.vent',detent=mode)])
    with tempfile.NamedTemporaryFile(mode='w', dir=station.parent, delete=False) as f:
        json.dump(msg,f)
    os.replace(f.name,station)
    def ack():
        for s,p in channels['control.position'].items():
            if s > t:
                guard(p)
                if p.get('tunnel.vent') == mode:
                    return s
        if clock() > t+5000:
            raise ValueError('position confirmation timeout '+mode)
    return wait(ack)

def pair_after(t):
    def read():
        d = channels.get('tunnel.delta_p', {})
        c = channels.get('cabin.pressure', {})
        for s in d:
            if s >= t and s in c:
                return dict(t=s,dp=d[s],cabin=c[s],tunnel=c[s]-d[s])
        if clock() > t+2000:
            raise ValueError('paired pressure samples unavailable')
    return wait(read)

def pulse(mode, duration):
    t=select(mode)
    wait(lambda: True if clock()>=t+duration else None)
    sense=select('LM_CM_DELTA_P')
    return pair_after(sense+2250)

def trial():
    wait(lambda: True if clock()>=0 else None)
    a=pair_after(select('LM_CM_DELTA_P')+2250)
    b=pulse('LM_PRESS',3000)
    evidence.update(before_fill=a,after_fill=b)
    if b['tunnel']-a['tunnel'] <= .08 or a['dp']-b['dp'] <= .08:
        raise ValueError('fill challenge did not resolve a rise in tunnel pressure and fall in differential after reselection')
    for _ in range(12):
        if 2.5<=b['dp']<=3.4:
            break
        b=pulse('LM_TUNNEL_VENT' if b['dp']<2.5 else 'LM_PRESS',500)
    else:
        if not 2.5<=b['dp']<=3.4:
            raise ValueError('unable to establish hold load')
    evidence['hold_start']=b
    end=pair_after(b['t']+60000)
    evidence['hold_end']=end
    if end['t']!=b['t']+60000:
        raise ValueError('missing 60 second endpoint')
    pos=channels['control.position']
    for t in range(b['t'],end['t']+1,50):
        if t not in pos or pos[t].get('tunnel.vent')!='LM_CM_DELTA_P':
            raise ValueError('isolated hold position history incomplete')
        guard(pos[t])
    loss=b['tunnel']-end['tunnel']
    lo,hi=round(loss-.04,6),round(loss+.04,6)
    evidence.update(loss_psi=round(loss,6),loss_interval_psi=[lo,hi],limit_psi=.10)
    return 'pass' if hi<=.10 else 'fail' if lo>.10 else 'inconclusive'

try:
    verdict=trial()
except Exception as ex:
    verdict='inconclusive'
    evidence['reason']=str(ex)
print(json.dumps(dict(verdict=verdict,evidence=evidence)),flush=True)
