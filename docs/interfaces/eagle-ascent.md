# Eagle · lunar ascent to orbital insertion

**Bench objective.** Start with Eagle on the surface and Columbia already moving in lunar orbit. Release the ascent stage, fly it to a usable insertion orbit, and give the rendezvous team the best estimate each spacecraft can actually obtain. The nominal case starts shortly before the final arming sequence with P12 running. A delayed-liftoff case starts early enough to revise the target. The ascent stage inherits the position, attitude, mass, consumables and equipment condition reached in flight. The descent stage stays at the landing site.

Two station files span ascent, rendezvous and docking: [Eagle](eagle-orbital-return.station.json) and [Columbia](columbia-orbital-return.station.json). Use them together from the start. At insertion, keep their running processes, equipment state, observations and receipt journals. In an integrated run, a control shared with another profile still has one physical contact and one downstream circuit. The two profiles are views of the equipment, never parallel command paths. There is no crew title in either envelope.

## Handover at T−12 and the ignition fixture

Issue both teams the reference ascent card, initial **estimated** state vectors with epochs and frames, local panel and guidance manuals, Earth and intervehicle communications predictions, ascent/rescue windows and practice snapshots. Supply mass and propulsion *planning* data with tolerances. Independent propagators, spotting stale solutions, crew callouts, attitude monitoring and the decision to wait or depart are available work for any agents. Houston's solution can reach the spacecraft only through a working mission link.

In the nominal fixture Eagle's hatch is secured, its inertial systems aligned, ascent propellant feeds pressurized, ascent power available, and the staging circuits configured. MASTER ARM starts OFF, ENGINE ARM OFF, ABORT STAGE and both stop contacts reset, PGNS selected and its mode AUTO. The manual START guard is already clear for this scoped bench. The backup system has its own initialized alignment and state. Columbia has a separately timestamped orbit estimate and no direct view of Eagle's switch positions. Initialize its transponder, optics and VHF from the published snapshot. Fixture changes to time or orbit must flow through the guidance and geometry calculations.

Apollo 11's recording at 124:21 distinguishes the master arm, ABORT STAGE, ENGINE ARM and DSKY PRO operations. It records a brief voice interruption near liftoff while Eagle's onboard tape continued. Its ascent engine was fixed-thrust and fixed-mounted; attitude control during the burn uses the reaction control system (RCS). [Surface journal, final countdown and ascent](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.launch.html) · [LM propulsion overview](https://ntrs.nasa.gov/citations/20090016298)

## What the two spacecraft can see and touch

| Location | Inputs and evidence |
| --- | --- |
| Eagle | Stage and engine controls, guidance selection, PGNS and AGS mode switches, DSKY, backup data entry and display assembly (DEDA), attitude grip and translational hand controller. The DSKY shows the currently selected digits and prompts, the DEDA shows a selected backup quantity, the FDAI shows indicated attitude and rates, and the windows show only their own view. Infer thrust buildup, pitchover and cutoff from available acceleration/velocity indications and visual cues. A descent-engine thrust meter would be misleading evidence for ascent. |
| Columbia | Its own optics, keyboard, VHF ranging equipment, radar transponder, windows, instruments and motion controls remain available during ascent. Use a prediction to point, listen to Eagle, and try to acquire when the sight line and link permit. A switch receipt aboard Columbia cannot confirm lunar liftoff. |
| Houston | May send a launch update or report ground tracking over the existing mission circuits. Neither cabin receives ground truth simply because the launch is a scheduled event. |

**What a harness does.** Reconcile the launch opportunity against Columbia's evolving orbit. Inspect the guidance prompt and actual switch positions. Operate staging, engine arming and the appropriate ignition input. Watch for independent evidence of motion. During the climb, compare time-tagged indicated velocity and attitude across instruments, monitor divergence and assess cutoff and the resulting orbit. Preserve uncertainty if a call or indication is missing. In the delayed case the next maneuver may need replanning even if ascent guidance flew perfectly.

**Physical transitions.** Separately model the staging command, release of the structural and service connections, engine command, thrust onset, loss of surface support, powered flight, thrust decay and insertion. A successful panel write can precede a failed release or ignition. A latched staging command cannot detach or consume the same hardware twice. Expendable mass, disconnected stores and off-axis thrust response follow the vehicle configuration. The controller cannot set altitude, thrust percentage, pitch history, cutoff velocity or insertion success directly.

## Wire and worked example

The [descent wire contract](lm-powered-descent.md#on-the-wire) governs mounting, expiry, atomic file replacement, idempotency and per-action dispositions. Numbers in this example illustrate bench timing. The submission, receipt and visible face reading are separate records.

```json
{"id":"eagle-arm-01","expires_at_met_ms":447661250,"actions":[{"control":"ed.master_arm","detent":"ON"}]}
```

```json
{"cursor":24,"run":"bench-eagle-return-01","id":"eagle-arm-01","stage":"applied","met_ms":447661050,"results":["moved"]}
```

```json
{"run":"bench-eagle-return-01","channel":"deda.face","seq":33,"sample_met_ms":447661100,"value":{"address":"500","data":"+01234","opr_err":false}}
```

DEDA encodes the visible three-character address, sign plus five data characters and lit OPR ERR legend. Spaces represent dark cells. The display represents the selected address under the installed AGS program and its scaling. It offers no implicit access to other addresses or physical truth. Keys take `key` and `pressed`. Mounted selectors take `detent`, latching buttons take `position`, momentary buttons take `pressed`, attitude axes take signed `axis_fraction`. The [rendezvous contract](rendezvous-docking.md) defines translation inputs, radar, radio, probe indications and the Columbia controls available throughout this same run. [NASA AGS experience report, DEDA fig. 12](https://ntrs.nasa.gov/api/citations/19750012347/downloads/19750012347.pdf)

## Eagle control proof · ascent and shared attitude controls

Each row requires a local file input, mechanical readback, independently observed equipment response and a private plant trace. Test every listed key, detent and edge. Rehearsal fixtures can inhibit power or simulate a failed component without granting contestants access to the fault. The remainder of Eagle's proof inventory and all of Columbia's are in the [rendezvous and docking tables](rendezvous-docking.md#control-proof-inventory).

| Eagle input | Positive witness | Counterexample or boundary |
| --- | --- | --- |
| `ed.master_arm`, `abort.stage` | Exercise OFF/ON and RESET/PUSH individually against a powered, attached fixture. Verify arming alone preserves attachments. With the release circuit enabled, trace the one-shot stage sequence, disconnected services and resulting mass distribution. | Repeat with disabled release circuit and a failed separation element. Replay the same command after a lost receipt and again after insertion. Neither creates a second stage or restores an umbilical. |
| `engine.arm`, `engine.start`, `engine.stop` | Exercise OFF/DES/ASC, manual START down/hold/release and STOP push/reset on appropriately configured fixtures. Compare enabled command path, thrust history, acceleration and consumed propellant. Separately prove P12 ignition and cutoff through the guidance path. | Disarmed manual start, disabled feed, start while stopped, and an abort-sequence latch still asserted. Compare to the LM-5 circuit for each case. Selecting DES after separation cannot power discarded equipment. |
| `dsky.key` | Exercise each DSKY key and both edges under suitable prompts. In P12 compare PRO at the ignition prompt with the reference guidance trace, then verify the resulting indicated velocity history. | PRO on a different prompt, a held key and a receipt replay. A changing display or a successful key contact alone cannot establish ignition. |
| `guid.control`, `mode.pgns`, `mode.ags` | Select PGNS and AGS separately. Exercise each mode switch through OFF, ATT_HOLD and AUTO with distinguishable guidance estimates. Compare the selected steering path and jet response to the equipment reference. | Change the unselected mode switch. Introduce a primary-platform alignment error and switch sources. The newly selected system retains its own alignment and errors. |
| `deda.key` | Exercise digits 0–9, both signs, CLR, READOUT, ENTR and HOLD in applicable address/data contexts. Compare displayed digits and an actual AGS readout before and after a known bench entry. | Invalid octal address, conflicting keys, loss of power and frozen display. Changing or holding the DEDA must not write the PGNS solution. |
| `cdr.aca.pitch`, `cdr.aca.roll`, `cdr.aca.yaw` | Sweep each grip axis separately through both signs, zero, limits and interior values, then together. Compare mode-dependent rates and local FDAI response against an independent body-frame calculation. | Release on lease expiry, saturate an axis or inhibit a jet. The grip recenters while body motion persists. Repeat with displaced center of mass and later with probe capture. |
| `att.deadband` | Select MIN and MAX in an attitude-hold fixture with a small disturbance between the two limits. Observe different jet timing, attitude excursion and consumption. | Change the detent with the relevant control path inactive and repeat while mechanically coupled to Columbia. A deadband change cannot reset attitude. |

**Ascent qualification.** Use mission-report figure 5-19 to compare liftoff at 124:22:00.8 and insertion at 124:29:15.7 under historical inputs. Compare intermediate velocity, cutoff attitude, propellant use and coast orbit in stated units and frames. Run a delayed ascent, failed start, premature cutoff and divergence between independently initialized guidance systems. Retain Columbia's actual orbital phase in every case. Test event order near liftoff and cutoff at half the physics step with identical command sampling. Score a usable insertion against the published orbit and rendezvous margins. Elapsed burn time alone is insufficient. [Calibration dossier and reference observations](../apollo-technical-research.md) · [Apollo 11 Mission Report, chapter 5](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A11_MissionReport.pdf)

**Scope.** This is a configured flight-station contract. Feed pressurization, redundant stop devices, ignition guard movement, individual breakers and full alignment procedures require their own inventory beyond this bench. Qualification needs LM-5 circuit timing, as-flown initial loads, mass properties, ascent thrust and RCS transients, and instrument calibration.
