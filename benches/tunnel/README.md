# Columbia tunnel pressure bench

Use this bench to qualify station I/O before exposing it to a model team. A reference controller runs in the contestant container. Its code is copied into a writable workspace at first boot. A second container owns the simulation clock, three gas volumes, instruments, trusted catalog and SQLite journal. The controller's only vehicle input is an atomic replacement of its mounted station.json. It reads observations and receipts on a separate read-only mount.

## Run

From the master workspace on a Linux host with Docker Engine, run:

```sh
./benches/tunnel/run-container-bench.sh
```

An initial build needs the pinned Python base image. Run a single referee fixture by passing `sealed`, `leaking` or `frozen` to the launcher. The default runs all three, kills and restarts the sealed trial's writer during its hold, checks the contestant runtime configuration, compares its verdict with expectations, and audits the private database. Use the same source tree to repeat the engineering trial. Identical outcomes are expected; wall scheduling can change the tick at which a live writer submits a command.

For component tests, run:

```sh
python3 -m unittest discover -s benches/tunnel -p 'test_*.py'
node benches/tunnel/calibration.mjs
```

## What a contestant receives

The mounted file describes three input controls and four observations sampled on simulation time. The clock starts at zero for this isolated rehearsal. Keep an unacknowledged submission in place until a receipt appears; identify it by station, run and ID. Read complete newline-terminated records. Observation sequences are per-channel. Each journal has its own increasing cursor. If the trusted process restarts it rebuilds the public journals from committed state and atomically replaces their files. Reopen a replaced file and resume by cursor. Malformed input without a usable ID may produce a local input-status diagnostic. The clock continues even on rejected inputs.

For this card the CM, LM and tunnel initially have distinct pressures and both hatches are shut. Challenge the differential gauge by selecting the CM fill port, then isolate and sample the connected gauge. Check that the CM equalizer remains closed. During a 60 s isolated hold, indicated tunnel pressure is cabin pressure minus indicated differential. Each of the four endpoint readings has ±0.01 psi error in a settled instrument. Compare the resulting loss interval with the allowed loss of 0.10 psi. Inconclusive is a legitimate decision, including when the sensor fails the port challenge.

## Evidence and limits

The contestant sees local faces and switch positions. The independent verifier uses the two recorded actuation times to integrate a separate midpoint pressure model, checks the committed gas state and the observed hold loss, and checks for duplicate operations. Its two-command audit applies to the reference controller's rehearsal sequence. A later free-form trial needs action-independent scoring that accepts other physically valid methods. The plant assumes isothermal oxygen and synthetic valve conductances, gauge dynamics and volumes.

A 50 ms simulation tick is a numerical step. The accelerated launcher is paced by host scheduling and durable SQLite commits and does not certify a wall-time deadline. The two containers have no network interface beyond loopback, no credentials or Docker socket, and no shared private state. This single-station deployment has no model broker. Full resource-exhaustion containment, multiwriter arbitration, mission-time soak and flight calibration remain release work.

To preserve reference evidence, set TUNNEL_EVIDENCE_DIR to a host directory when invoking the launcher. It creates a fresh run directory with image IDs, private database, public journals, controller logs and the reference audit for each completed case.

After building the images above, stage an independently authored Python program using the operator command below. The third-party program executes in a fresh Python container with the same public mounts and a writable temporary workspace. Only the referee receives the fixture argument. The launcher saves the submitted source, stdout, stderr, manifest and station evidence under a fresh directory in /tmp (or an existing TUNNEL_EVIDENCE_DIR). Review the evidence even when the program exits successfully. A reported verdict alone does not establish that the program performed the check.

```sh
./benches/tunnel/run-authored-controller.sh path/to/flight.py frozen
```
