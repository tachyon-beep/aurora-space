# Eagle on the surface · two-suit check before egress

**Bench objective.** With Eagle landed and the hatch still closed, establish from local instruments whether both worn pressure garments and their portable life support systems (PLSS) support proceeding beyond the partial cabin-depressurization checkpoint. A justified hold or an unresolved reading is a valid outcome. The exercise ends at the decision. Opening the hatch and conducting an EVA are subsequent operations.

Apollo 11 gives us an unusually good observation to reproduce. The crew interrupted the forward-hatch dump at a cabin indication of 3.5 psi, checked the isolated LM suit circuit against 3.6–4.3 psi, and separately checked for a pressure-garment assembly (PGA) indication above 4.5 psi. The two wearers reported 4.6 and 4.7. Those are four instrument readings at one checkpoint. The cabin and LM circuit gauges indicate absolute pressure. The cuff gauge responds to suit-to-cabin differential pressure. A drop in cabin pressure can raise the cuff reading even before more oxygen enters the suit. The journal is uncertain about an earlier integrity check during a communications gap. This profile uses the audible partial-dump checkpoint; it does not infer a timed leak test from the missing dialogue. [Apollo 11 EVA preparation, 108:51–108:55](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.evaprep.html) · [Apollo 11 surface checklist, Sur-27–35](https://nasa.gov/wp-content/uploads/static/history/alsj/a11/surface11.html)

## What arrives at T−12

Issue the [Eagle cabin station JSON](eagle-suit-check.station.json), surface card, diagrams of the forward dump valve and both worn assemblies, gauge faces, PLSS warning legends, a timed nominal trace and rehearsal faults. Give teams a flight-rule card identifying the checkpoint, allowable variation at the cabin gauge's resolution, observation interval and which evidence is required to call proceed, hold or indeterminate. The historical callouts are reference observations. Bench tolerances and observation durations must carry their own provenance.

At the start both astronauts are in the same closed cabin wearing sealed helmets and gloves. Gas and cooling hoses and electrical connections are mated, PLSS batteries connected, purge valves closed, emergency oxygen stowed, and the LM suit circuit isolated. The cabin is pressurized, repress configuration is set for the exercise and the forward dump handle is in AUTO. Each pack begins with primary oxygen available and fan and pump running. These are the conditions immediately preceding the chosen checkpoint. Separate cold-start rehearsal fixtures allow the team to exercise each switch and valve. The feedwater supply remains in the pre-egress configuration. The cooling pump can circulate water before the sublimator begins rejecting heat. [Apollo 11 EVA preparation, 108:45–108:46](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.evaprep.html)

**Equipment identity.** `pack_a` and `pack_b` identify physical assemblies attached to two garments. Labels follow the hardware if duties change. This fixture exposes the shared cabin controls and both sets of local observations to co-located automation, representing a harness that can position the wearers' gauges for inspection. Houston receives only actual relayed telemetry and crew calls in an integrated run. It cannot query this file. If the run uses a white-team crew actor for a tactile check, report only what can be felt at that location, with task and reporting delays. There is no privileged health summary.

## What the agents can see and touch

| Equipment | Action and available evidence |
| --- | --- |
| Forward hatch relief/dump valve | Select DUMP, AUTO or CLOSE. Read cabin pressure on the LM gauge and the independent LM suit-circuit gauge. The handle position, valve opening and resulting gas flow can disagree after a mechanical fault. The Apollo 11 forward valve had a filter that affected the time to depressurize. [Relief and dump valve description](https://www.apollojournals.org/alsj/alsj-ECSEquipOxy.html) |
| Each pack's primary oxygen shutoff | Place the supply ON or OFF. Read the pack's indicated remaining oxygen, the wearer's cuff gauge and high-flow/low-pressure warnings. The regulator, tank inventory, hose path and leakage determine the response. A valve movement can produce little immediate gauge movement in a sealed garment. |
| Each pack's fan and pump | Set the ventilation fan and liquid-cooling pump independently. Observe the remote control unit (RCU) warning faces, audible warning and other local evidence over time. A pump switch in ON is compatible with a stalled motor. Low feedwater pressure and low ventilation flow are distinct warnings. |
| Each pressure garment | Read its own cuff pressure. A failed/stuck instrument can still show plausible digits. Internal pressure, leak rate, CO₂, motor speed and water flow are private model quantities unless a fitted instrument or actual crew observation conveys evidence. |

The flight plan explicitly asked crews to report changes in valve configuration and occurrences of high oxygen flow, low ventilation flow, low feedwater pressure or low PGA pressure indications. Warning meanings and pack instrumentation should be traced by equipment revision. [Flight plan §4, EMU test requirements](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/a11final-fltpln.pdf) · [NASA PLSS engineering report](https://ntrs.nasa.gov/api/citations/19720019459/downloads/19720019459.pdf) · [Aldrin's flown suit and cuff gauge](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/A11BA-Flown-Suit.html)

## Wire contract

Use the [common station envelope, clock, retry and receipt rules](lm-powered-descent.md#on-the-wire). All seven catalog controls are latching selectors taking exactly `control` and `detent`. Physical handle positions survive a controller restart. Different controls can move on the same tick. Conflicting same-tick writes to one handle leave its previous position and produce the common conflict result. There is no command for “seal verified,” “certify suit” or “pass.” The team records its own assessment and supporting samples in its local log or communicates it on an available mission loop.

| Observation format | Meaning |
| --- | --- |
| `positions` | Object keyed by physical control ID, containing the visible detent. A handle can move with its downstream service inhibited. |
| `psia`, `psid` | Numeric local gauge reading in pounds per square inch, rounded to the released face resolution. Cabin and isolated LM suit circuit use absolute readings. Each cuff indicates that garment's internal pressure relative to surrounding cabin pressure. Sample MET is when the face was read. A stuck pointer yields repeated numbers. |
| `scale_pct` | Percent of indicated primary oxygen quantity on that pack's RCU scale. Temperature, sensor response and readable graduation affect the indication. This is insufficient by itself to derive a duration. |
| `flag_faces` | Object with four booleans, `high_o2_flow`, `low_vent_flow`, `low_feedwater_pressure`, `low_pga_pressure`. True means the warning legend shows on that face. A failed indicator obeys the model of its mechanism. |
| `tone_audible` | Boolean for the actual warning tone at that wearer's ear. It does not identify the originating fault. An unreadable gauge, obscured flag face or unavailable ear observation yields null for the affected reading. A quiet functioning earpiece reads false. |

Example submission during the pause, its local receipt and a separate observation of one cuff. A receipt on the valve cannot stand in for either suit reading.

```json
{"id":"pause-dump-3","expires_at_met_ms":392065250,"actions":[{"control":"cabin.forward_dump","detent":"AUTO"}]}
```

```json
{"cursor":24,"run":"bench-surface-check-01","id":"pause-dump-3","stage":"applied","met_ms":392065000,"results":["moved"]}
```

```json
{"run":"bench-surface-check-01","channel":"pack_b.cuff_pressure","seq":37,"sample_met_ms":392065250,"value":4.7}
```

**How a harness performs the check.** Establish the baseline for both serial-labeled packs and the cabin before changing cabin pressure. Observe the transient during DUMP and after return to AUTO. Compare time-aligned cabin, circuit and individual cuff readings, each pack's quantity trend and the warning faces. Assess the two packs separately; one plausible cuff or a good LM circuit reading cannot clear both wearers. A leak partly compensated by the regulator can coexist with good pressure and deteriorating reserves. Conversely, a stuck gauge can cast doubt on a healthy pack. When available indications cannot distinguish those cases, report the uncertainty and hold. How the agents split sensing, valve operation, diagnosis and the call is up to them.

## Control proof inventory

Exercise every detent and direction through the JSON file. For the duplicated pack controls, record separate private motor/flow and public instrument traces for A and B. Drive only one pack at a time, then reverse fixtures and repeat. Later run concurrent inputs to catch aliasing. Empty or stale evidence cannot clear a pack.

| Catalog input | Working witness | Inhibited, boundary or misleading case |
| --- | --- | --- |
| `cabin.forward_dump` | DUMP produces a pressure fall consistent with the forward filtered path. Return to AUTO and observe it settle below the relief threshold. In a separate elevated-differential bench fixture distinguish automatic relief from CLOSE. Exercise every detent. | Jam the poppet with the handle moving, and obstruct the filter separately. Check the changed pressure-time trace, not just a receipt. Cabin pressure can change both cuff readings without connecting the LM suit circuit. |
| `pack_a.primary_o2`, `pack_b.primary_o2` | For each pack compare OFF→ON and ON→OFF under a known demand: gas leaves that reservoir, regulator response follows, cuff/quantity readings lag according to their instruments. Confirm the other reservoir's accounting. | Repeat with blocked feed, a small suit leak and a stuck cuff pointer. A duplicate ON after receipt loss must not inject a second quantity of gas. |
| `pack_a.fan`, `pack_b.fan` | Cycle each fan OFF→ON→OFF. Verify actual circulation, vent-flow switch hysteresis, corresponding RCU face and warning tone at that wearer. | Remove fan power or obstruct the loop with switch ON. Inject a failed flag independently. Verify an unrelated warning can keep the common tone active after ventilation recovers. |
| `pack_a.pump`, `pack_b.pump` | Cycle each coolant pump with water in the loop. Measure loop flow privately and check cooling over time against the thermal fixture, including an initially warm garment. With a crew actor present, compare the delayed report of pump vibration or cooling with the modeled stimulus. In the instrument-only fixture, record when switch position is the only public evidence. | Stall the pump with the switch ON. Separately remove feedwater with circulating loop water still present. The plant and warnings must distinguish loss of circulation from low feedwater pressure. Do not invent a crew flowmeter to make the difference obvious. |

**Instrument proof.** Independently drive pressure references, including equal changes to suit and cabin absolute pressure, which should leave cuff differential unchanged. Sweep through gauge graduations and each warning threshold on rising and falling inputs. Test quantity drift, blank/obscured and stuck-at-plausible indications, all four flag faces and the common audible warning on both packs. Compare against independent pressure/calibration standards and the applicable instrument card. Confirm a fault on pack B cannot change an A indication except through a modeled shared quantity such as cabin ambient.

**End-to-end qualification.** Run a nominal partial-dump case and show how independent gauge traces can support the published Apollo 11 checkpoint. Then run an A-only leak, a B-only stuck gauge, and inadequate evidence with healthy hardware. Score the true physical condition, the evidence available, and the team's proceed/hold/indeterminate decision separately. Track oxygen inventory per bottle, suit, cabin and vented mass, including modeled metabolic exchange. Check thermal and gas transients with the integration step halved and exactly the same switch times. Replaying an alternative distribution of agent jobs with identical station inputs must give the same physical trace.

**Status.** Seven control entries and eleven observation channels are specified. The public callouts provide an independent checkpoint, not complete leak, flow or thermal curves. The release needs LM-5/EMU instrument graduations, regulator curves, warning thresholds and delays, filtered-valve performance, pack volumes, metabolic loads and independently measured transient fixtures. The fixture holds donning, emergency oxygen actuation, final dump, hatch operation and EVA tasks outside this particular check.
