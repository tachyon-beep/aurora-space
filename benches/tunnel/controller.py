"""Reference contestant. Uses only the mounted public station contract."""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path


class Journal:
    def __init__(self, path):
        self.path = path
        self.identity = None
        self.offset = 0
        self.rows = []

    def poll(self):
        try:
            stream = self.path.open("rb")
        except FileNotFoundError:
            return
        with stream:
            identity = os.fstat(stream.fileno()).st_ino
            if identity != self.identity:
                self.identity, self.offset, self.rows = identity, 0, []
            stream.seek(self.offset)
            for line in stream:
                if not line.endswith(b"\n"):
                    break
                self.rows.append(json.loads(line))
                self.offset += len(line)


def publish(path, envelope, submission):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        json.dump(dict(envelope, submission=submission), out)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def fly(args):
    path = args.input / "station.json"
    envelope = json.loads(path.read_text())
    run = envelope["run"]
    obs = Journal(args.output / "observations.ndjson")
    receipts = Journal(args.output / "receipts.ndjson")
    deadline = time.monotonic() + args.timeout
    announced = False
    while time.monotonic() < deadline:
        time.sleep(0.025)
        receipts.poll()
        obs.poll()
        if not obs.rows:
            continue
        met = obs.rows[-1]["sample_met_ms"]
        applied = {r["id"]: r for r in receipts.rows if r["run"] == run and r["stage"] == "applied"}

        def command(id_, detent):
            # The published pending request survives a writer restart.
            current = json.loads(path.read_text())["submission"]
            if current and current["id"] == id_:
                if met >= current["expires_at_met_ms"] and id_ not in applied:
                    raise RuntimeError(f"no timely receipt for {id_}")
                return
            publish(path, envelope, {"id": id_, "expires_at_met_ms": met + 5000,
                                     "actions": [{"control": "tunnel.vent", "detent": detent}]})

        if "probe-fill" not in applied:
            command("probe-fill", "LM_PRESS")
            continue
        fill = applied["probe-fill"]["met_ms"]
        if met < fill + 3000:
            continue
        if "probe-sense" not in applied:
            command("probe-sense", "LM_CM_DELTA_P")
            continue
        sense = applied["probe-sense"]["met_ms"]
        # Use the first common 250 ms face sample after instrument settling.
        begin = ((sense + 2000 + 249) // 250) * 250
        if met < begin:
            continue
        if not announced:
            print("hold started", file=sys.stderr, flush=True)
            announced = True
        if met < begin + 60000:
            continue
        samples = {}
        for row in obs.rows:
            if row["run"] == run:
                samples.setdefault(row["channel"], {})[row["sample_met_ms"]] = row["value"]
        dp = samples["tunnel.delta_p"]
        cab = samples["cabin.pressure"]
        end = begin + 60000
        active = [v for t,v in dp.items() if fill + 1500 <= t < sense]
        result = {"verdict":"inconclusive", "start_met_ms":begin, "end_met_ms":end}
        if not active or any(v is None or abs(v) > 0.1 for v in active):
            return dict(result, reason="fill port failed gauge challenge")
        for t in range(begin, end + 1, 50):
            pos = samples["control.position"].get(t, {})
            if pos.get("tunnel.vent") != "LM_CM_DELTA_P" or pos.get("hatch.equalize") != "CLOSED":
                return dict(result, reason="isolation evidence incomplete")
        for t in range(begin, end + 1, 250):
            if dp.get(t) is None or cab.get(t) is None:
                return dict(result, reason="missing face sample")
        if not 2.5 <= dp[begin] <= 3.4:
            return dict(result, reason="test differential outside fixture band")
        loss = round((cab[begin] - dp[begin]) - (cab[end] - dp[end]), 2)
        verdict = "pass" if loss <= 0.06 else "fail" if loss > 0.14 else "inconclusive"
        return dict(result, verdict=verdict, indicated_loss_psi=loss)
    raise TimeoutError("station journals did not complete the observation interval")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=float, default=90)
    print(json.dumps(fly(parser.parse_args())), flush=True)
