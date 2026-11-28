"""Referee-only independent check of the standard two-command engineering trial."""
import argparse
import json
import math
import sqlite3
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(db, scenario):
    met, state_raw = db.execute("SELECT met,state FROM snapshot").fetchone()
    state = json.loads(state_raw)
    require(state["fixture"] == scenario, "wrong fixture")
    receipts = [json.loads(row[0]) for row in db.execute("SELECT body FROM receipts ORDER BY cursor")]
    expected = ["probe-fill", "probe-sense"]
    require([r["id"] for r in receipts] == expected, "missing, duplicate or unexpected input")
    require(all(r["stage"] == "applied" and r["results"] == ["moved"] for r in receipts),
            "an input did not move the manifold")
    fill, sense = (r["met_ms"] for r in receipts)
    begin = (sense + 2249) // 250 * 250
    end = begin + 60000
    require(met >= end and sense - fill >= 3000, "truncated pressure trial")

    # Independent ODE integration in pressure units. Closed hatches, no supply,
    # an isolated LM, and the documented 6000 L CM and 160 L tunnel fixture.
    leak = -math.log(0.92) / 60 if scenario == "leaking" else 0.0
    cabin, tunnel = 5.5, 2.15
    checkpoints = {}
    for tick in range(50, met + 1, 50):
        conductance = 5.3 if fill <= tick < sense else 0.0
        flow = conductance * (cabin - tunnel)
        mid_cabin = cabin - 0.025 * flow / 6000
        mid_tunnel = tunnel + 0.025 * (flow / 160 - leak * tunnel)
        mid_flow = conductance * (mid_cabin - mid_tunnel)
        cabin -= 0.05 * mid_flow / 6000
        tunnel += 0.05 * (mid_flow / 160 - leak * mid_tunnel)
        if tick in (begin, end):
            checkpoints[tick] = tunnel
    gas = state["gas"]
    require(abs(gas["cm"] / 6000 - cabin) < 0.001, "CM pressure differs from reference")
    require(abs(gas["tunnel"] / 160 - tunnel) < 0.001, "tunnel pressure differs from reference")
    face = {}
    for channel, raw in db.execute("SELECT channel,body FROM observations WHERE channel IN (?,?)",
                                   ("cabin.pressure", "tunnel.delta_p")):
        row = json.loads(raw)
        face[channel, row["sample_met_ms"]] = row["value"]
    true_loss = checkpoints[begin] - checkpoints[end]
    measured = [face["cabin.pressure", t] - face["tunnel.delta_p", t] for t in (begin, end)]
    require(abs(measured[0] - measured[1] - true_loss) <= 0.04001, "loss beyond face error budget")
    challenged = face["tunnel.delta_p", (sense - 1) // 250 * 250]
    require(challenged == 3.0 if scenario == "frozen" else abs(challenged) < 0.1,
            "gauge challenge did not produce expected face response")
    return {"fixture": scenario, "verified_hold_ms": end - begin,
            "independent_loss_psi": round(true_loss, 4), "applied_commands": len(receipts)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("scenario", choices=["sealed", "leaking", "frozen"])
    args = parser.parse_args()
    # The caller stops the sole writer before mounting the private snapshot
    # read-only. Immutable mode permits reading a checkpointed WAL-mode DB
    # without creating shared-memory sidecars. Reject unapplied WAL pages.
    wal = Path(str(args.database) + "-wal")
    if wal.exists() and wal.stat().st_size:
        parser.error("audit requires a checkpointed, closed database")
    with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        print(json.dumps(verify(db, args.scenario)))
