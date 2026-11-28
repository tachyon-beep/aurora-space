"""Trusted clock and local-file projections for the Columbia pressure bench."""
import argparse
import fcntl
import json
import os
import signal
import tempfile
import time
from pathlib import Path

import plant
from bridge import Bridge, read_station


def bench_envelope(path, run):
    envelope = json.loads(path.read_text())
    catalog = envelope["catalog"]
    catalog["controls"] = {k: catalog["controls"][k] for k in plant.DEFAULT_POSITIONS}
    catalog["observations"] = {k: catalog["observations"][k] for k in
                               ("control.position", "cabin.pressure", "tunnel.delta_p", "ecs.o2_flow")}
    catalog["profile"] = "Synthetic tunnel pressure and isolated leak hold"
    envelope.update(run=run, interface_revision="csm107-tunnel-bench.1")
    return envelope


def encode(record):
    return json.dumps(record, allow_nan=False, separators=(",", ":")) + "\n"


def project(db, directory, cursors):
    for stream in ("observations", "receipts"):
        path = directory / (stream + ".ndjson")
        rebuild = stream not in cursors
        records = db.records(stream, after=cursors.get(stream, 0))
        if rebuild:
            with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
                out.writelines(map(encode, records))
            os.chmod(out.name, 0o644)
            os.replace(out.name, path)
        elif records:
            with path.open("a") as out:
                out.writelines(map(encode, records))
        cursors[stream] = records[-1]["cursor"] if records else cursors.get(stream, 0)


def run(args):
    envelope = bench_envelope(args.catalog, args.run)
    if args.init_only:
        with (args.input / "station.json").open("x") as out:
            out.write(encode(envelope))
        return
    with (args.private / "clock.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        positions = dict(plant.DEFAULT_POSITIONS)
        gas = plant.initial_state(args.scenario)
        initial = dict(positions=positions, gas=gas, fixture=args.scenario)
        faces = plant.observe(gas, positions)
        db = Bridge(args.private / "station.sqlite", envelope, initial, initial_observations=faces)
        periods = envelope["catalog"]["observations"]

        def advance(state, actions, met):
            pos = state["positions"]
            results = []
            for action in actions:
                key = action["control"]
                value = action.get("detent", action.get("fraction"))
                results.append("already_at_position" if value == pos[key] else "moved")
                pos[key] = value
            state["gas"] = plant.step(state["gas"], pos, 50)
            readings = plant.observe(state["gas"], pos)
            due = {k: v for k, v in readings.items() if met % periods[k]["period_ms"] == 0}
            return state, due, results

        try:
            if db.state["fixture"] != args.scenario:
                raise ValueError("scenario differs from persisted run")
            cursors = {}
            project(db, args.output, cursors)
            stopping = False

            def stop(_signum, _frame):
                nonlocal stopping
                stopping = True

            signal.signal(signal.SIGTERM, stop)
            previous_diagnostic = None
            tick = 0
            while not stopping and (args.ticks is None or tick < args.ticks):
                start = time.monotonic()
                result = db.tick(read_station(args.input), advance)
                diagnostic = result if result and result.get("stage") == "diagnostic" else None
                if diagnostic != previous_diagnostic:
                    with (args.output / "input-status.json.tmp").open("w") as out:
                        out.write(encode({"met_ms": db.met_ms, "diagnostic": diagnostic}))
                    os.replace(out.name, args.output / "input-status.json")
                    previous_diagnostic = diagnostic
                project(db, args.output, cursors)
                tick += 1
                time.sleep(max(0, args.tick_seconds - (time.monotonic() - start)))
        finally:
            db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input", "output", "private"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--run", default="bench-tunnel-01")
    parser.add_argument("--scenario", choices=plant.SCENARIOS, default="sealed")
    local = Path(__file__).resolve().with_name("columbia-crew-transfer.station.json")
    parser.add_argument("--catalog", type=Path, default=local if local.exists() else
                        Path(__file__).resolve().parents[2] / "docs/interfaces" / local.name)
    parser.add_argument("--tick-seconds", type=float, default=0.05)
    parser.add_argument("--ticks", type=int)
    parser.add_argument("--init-only", action="store_true")
    run(parser.parse_args())
