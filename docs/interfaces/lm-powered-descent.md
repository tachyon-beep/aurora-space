# Eagle cockpit interface · powered descent

**Proposed bench contract, revision `lm5-descent-bench.1`.** Hand the team a powered Eagle in P63 immediately before the ignition confirmation prompt. End the nominal exercise when the engine has shut down and the vehicle has either settled or failed to settle. This isolates a flyable segment without asking the harness to perform LM activation first. The same equipment remains accessible if the team goes off nominal. An abort branches into the vehicle's abort sequence. Following that branch through rendezvous needs a further profile.

The [station JSON](lm-powered-descent.station.json) is the complete machine-readable catalog for this slice. `cdr` and `lmp` identify the left and right crew positions and their installed hardware. Both positions are in Eagle's cabin. One program can work both, two agents can coordinate, or a crew can run a controller built in Houston and installed aboard before flight. Houston can subsequently advise or transmit over the modeled link. Its local file cannot operate Eagle's cockpit.

## What comes through the crew's eyes and ears

| Available evidence | What an agent has to interpret |
| --- | --- |
| Two eye-point window views | The commander looks through a marked landing-point-designator (LPD) scale. During the braking attitude the desired site can be outside the view. After pitchover the crew can relate the displayed angle to the marks, recognize a crater or shadow and judge drift. The right window has different geometry. Dust, illumination, the vehicle frame and occlusion affect the pixels. |
| One shared display and keyboard (DSKY) | Read the lit program, verb, noun, signed registers, flashing fields and annunciators. The displayed noun determines what the digits mean. If one process changes the display to investigate an alarm, the other processes see the changed face too. A program alarm and a dark display are different observations. |
| Attitude indicator, altitude and altitude-rate tapes, horizontal-velocity crosspointers | Read the instrument, its flags and the selectors. Track which source feeds the tapes. A scale switch can change pointer deflection at constant ground speed. A computer estimate can remain available while the landing radar fails to acquire. |
| Thrust indication, fuel and oxidizer quantity indications, low-quantity and contact lamps | Read what the selected instrument or circuit indicates. A low-quantity light starts a reserve assessment. A contact light comes from a gear probe and can precede footpad contact. Neither tells the pilot exactly how many seconds of hover remain or whether the lander is stable. |
| Cockpit speech and available air-to-ground voice | Local agents can call rates or speak to each other while Houston has lost the downlink. Voice transport and radio configuration belong to the wider mission interface. The standalone bench supplies recorded calls or silence on that circuit. |

The 16 mm descent film was taken at the right-hand window. Use it to check the LMP renderer's landmark order, timing and framing after accounting for the camera mount. Putting that film under the commander's LPD grid would give a convincing picture with the wrong sight line. The flight journal records the actual calls, what the commander saw after pitchover, and the distinction between the contact call and engine shutdown. [Apollo 11 landing journal and film](https://nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.landing.html) · [LM crew timeline book, PDI through touchdown](https://www.ibiblio.org/apollo/Documents/apollo_11_lm_timeline_book.pdf)

## What moves under a pilot's hand

| Fitted control in this profile | Behavior to model and prove |
| --- | --- |
| DSKY keys | One physical key at a time, including PRO, digits and ENTR. In the configured P63 bench, PRO at the flashing ignition request permits the onboard sequence to proceed. The harness can check the thrust indication afterwards. DSKY diagnostic and display requests occupy the same keyboard. |
| PGNS mode selector and attitude control assembly (ACA) | The switch selects automatic or attitude-hold behavior. ACA grip displacement is a body-relative pilot input. In the appropriate P64 automatic configuration its pitch and roll inputs can redesignate the landing point. In attitude hold the grip commands rotational motion and centering lets the onboard control system hold the acquired attitude. |
| Rate-of-descent (ROD) rocker | Spring-centered UP and DOWN contacts. With PGNS in ATT HOLD, a net ROD input sampled by the landing guidance selects P66. In that mode, with automatic throttle configured, the crew flies attitude and changes the descent-rate demand. One recognized UP increment reduces downward rate by a nominal 1 ft/s. Demand, indicated rate and eventual vehicle response can all differ. |
| Thrust/translation controller assemblies (TTCA), THR CONT, MAN THROT and descent-engine command override | This profile exposes the two manual throttle lever positions and the switches selecting their path. Zero lever fraction denotes minimum lever travel. In automatic operation the manual contribution and computer command follow the propulsion wiring. In manual the selected station's throttle controls the request. The engine model supplies lag, operating range and response. Translation jets and their enable switches are catalog extensions. |
| ENGINE ARM, ENGINE STOP, ABORT, ABORT STAGE | Arming selects the permitted engine. STOP has a pushed and reset position. Pressing STOP and reading thrust decay are separate acts. ABORT and ABORT STAGE are distinct physical inputs with different paths through guidance, propulsion and staging. Model the switch contacts even if a downstream interlock or failed circuit prevents a response. |
| Display mode and crosspointer scale selectors | These change what the connected instrument shows. Bench initial configuration selects the altitude/altitude-rate tape function, descent tank set 1 and landing-velocity crosspointer function. The pilot can change tape data source and crosspointer scale. The other function selectors remain in their declared initial positions in this first profile. |

The mission-specific software detail matters. Changing PGNS to ATT HOLD alone can let the pilot maneuver without selecting P66. A subsequent ROD input must survive sampling by the guidance computer. A bridge that implements a single “enter manual landing” command would erase both the intermediate state and a real way to mishandle the transition. [Apollo 11 program notes, §1.7.11](https://www.ibiblio.org/apollo/Documents/apollo_11_program_notes_2.pdf) · [MIT Instrumentation Laboratory landing modes memo, P64–P66](https://www.ibiblio.org/apollo/Documents/Memo-Cherry-1969-03-21_text.pdf) · [Apollo 11 guidance manual, powered landing programs](https://www.ibiblio.org/apollo/Documents/AcElectronicsApollo11.pdf)

## On the wire

At T−12 the team gets the catalog, an initially idle station file, this grammar, a raw writer, observation and receipt readers, and bench fixtures. The writable envelope has exactly `interface_revision`, `run`, `catalog` and `submission`. Null submission is idle. The bridge looks up the trusted catalog for the mounted endpoint and revision each time. The local copy documents capabilities. Changing it cannot grant any. The bench tick, lease and sample periods in the JSON are proposed transport values. Qualification must establish that they capture the physical controls and indications at the required bandwidth.

**Nominal fixture.** Start the mission clock just before powered-descent ignition, with the published initial state and guidance target loaded, vehicle powered, necessary feeds enabled, descent engine armed, P63 running, PGNS AUTO, thrust AUTO, manual station CDR, both throttle levers at minimum and ENGINE STOP reset. Initialize the attitude grips and ROD rocker centered. Take the remaining source-selector positions from the published scenario card. Supply the first frame of actual indications before accepting input. Starting later fixtures in P64 or P66 uses separately named snapshots. A team can inspect and change the accessible hardware from any of them.

**Input.** Write a complete document by atomic replacement as specified in the [mission interface](../apollo-simulator-design.md). The following is a replacement value for `submission`. It is a bench example of simultaneous grip travel and stick centering during attitude hold.

```json
{
  "id": "lm-042",
  "expires_at_met_ms": 369805200,
  "actions": [
    {"control": "cdr.aca.pitch", "axis_fraction": 0.12},
    {"control": "cdr.aca.roll", "axis_fraction": 0.0}
  ]
}
```

| Catalog kind | Required action fields in addition to `control` | Lifetime |
| --- | --- | --- |
| selector | `detent`, one listed value | Remains in position until moved. |
| latching_button | `position`, PUSH or RESET | Mechanical position persists across a client restart. |
| axis | `axis_fraction`, number in the published closed range | Release to center 250 ms after last applied sample. Renew to keep holding. A release preserves the vehicle's resulting motion. |
| lever | `lever_fraction`, number in the published closed range | Throttle handle remains where placed. |
| rocker | `position`, UP, CENTER or DOWN | Direction holds until CENTER or the same 250 ms release lease. Guidance samples the contact signal. The receipt does not guarantee that the guidance computer saw an increment. |
| key | `key`, listed key, and `pressed`, boolean | A down edge followed by release represents a stroke. Repeated down is a held key. Release on lease expiry. A press while another key is held is a conflict. |

Process at most 32 actions per submission. Require a nonempty string ID, a nonnegative integer expiry in launch-relative MET milliseconds, a nonempty action array and exact action fields. Reject unknown controls, wrong value types, out-of-range values, duplicate controls in one batch, foreign runs or unsupported revisions before changing any input. The next 50 ms tick can apply the file only if strictly before expiry. Conflicting independent writes to the same physical input on that tick hold its prior state. Distinct inputs remain independent. Idempotency is keyed by run, mounted station and ID. A repeated identical submission returns the original result, even after expiry. Reusing its ID with different actions or expiry is an error.

**Receipts.** A read-only journal uses a monotonic cursor. A syntactically valid envelope with a usable ID receives an admission or rejection record. An admitted submission receives one disposition per action in input order at the applying tick. `moved`, `already_at_position`, `conflict` and `expired` describe the input mechanism. Malformed JSON has no trustworthy ID and produces a local parse diagnostic. A replay reads the journal before resubmitting. For example, this is the application record for the command above, assuming the pitch grip started centered and roll stayed centered.

```json
{"cursor":87,"run":"bench-descent-01","id":"lm-042","stage":"applied","met_ms":369805100,"results":["moved","already_at_position"]}
```

**Observations.** Each read-only record has `run`, `channel`, a channel-local increasing `seq`, `sample_met_ms` and `value`. Sample time means the instant a local reader captured the face or scene. A functioning reader can sample a stuck needle repeatedly. The transport supplies neither a hidden acquisition time for the radar solution nor a diagnosis of a stale physical instrument. Sequence gaps evidence a delivery gap. On reconnect, replay stored records with their original times and sequences. The harness chooses how to mark stale estimates. Example local record:

```json
{"run":"bench-descent-01","channel":"display.altitude_rate","seq":414,"sample_met_ms":369805100,"value":-4}
```

| Value format | Encoding |
| --- | --- |
| `positions` | Object keyed by catalog control ID, containing visible handle position in the action's units. DSKY keyboard value is the held key or null. This is a readback of physical inputs, including switches on unpowered equipment. |
| `dsky` | Object with `prog`, `verb`, `noun` (two visible characters each), `r1` through `r3` (one sign column and five digits) and `lamps` (lit legends). A space denotes an unlit character. Preserve leading zeros and sample the visible blink cycle. The harness detects flashing across frames. |
| `attitude_face` | Object with `roll_deg`, `pitch_deg`, `yaw_deg` read from the displayed ball, plus three-element `rate_needles` and `error_needles` in roll/pitch/yaw order as fractions of dial span and `flags` listing visible flag legends. Reproduce ball orientation at its poles from a bench attitude sweep. |
| `tape_ft`, `tape_ft_s_up` | Number read at the tape index, in feet or ft/s with positive up. Only report the pointer/tape position to readable instrument resolution. |
| `crosspointer` | Object with `forward` and `right` in signed fractions of full-scale indication. Decode speed using the visible selector and the released instrument calibration. |
| `twin_pointer_pct`, `paired_dials_pct` | Objects with `command` and `indicated` for thrust, or `fuel` and `oxidizer` for the selected tank set. Numbers in percent of indicated scale. Quantize to gauge readability. |
| `lamp`, `eye_image` | A lamp is `true` when lit. A window value is an object with `frame` (opaque read-only local PNG asset ID), `width_px` and `height_px`. A frame contains the eye-point projection. No scene labels or depth channel accompany it. |

An obscured or blank numeric face produces null only if the pilot can see that the face is unreadable. An unpowered analog needle that physically rests at zero still reads zero. Annunciator failure can look exactly like a dark lamp. Fixture calibration must publish face tick spacing, scale factors, deadbands, eye points, view geometry, pixel resolution and maximum delivery lag before teams rehearse. The numeric representation of a visible gauge must not increase its precision. This draft fixes field semantics and leaves engineering values awaiting source verification explicitly below.

## What a harness has to do to fly

1. **Acquire the cockpit.** Read selector positions and the DSKY ignition prompt, check freshness and issue a real PRO stroke if ready. Verify engine response on the thrust indication. A valid keystroke into an unexpected display is just as possible as a correct one.
2. **Monitor P63 braking.** The fixed onboard guidance performs the burn. Decode the display and monitor attitude, thrust, altitude source and radar-related lights. Maintain an independent estimate with an uncertainty bound across radar acquisition or a frozen tape. Time-stamp evidence supporting a continue or abort call.
3. **Judge the approach in P64.** Detect the new program on the DSKY. Read the indicated LPD angle and project it against the marks in the commander's view. Compare the visible target area with terrain, lighting and remaining maneuver margin. A harness can request redesignation using the ACA or choose crew-flown attitude. If the site is still outside the window, that is part of the decision.
4. **Close the outer loop in P66.** Select ATT HOLD, operate the rocker and verify the indicated program change. Read attitude, horizontal motion, altitude and signed vertical rate. Deflect the grip to change attitude, center it when appropriate, and use measured ROD inputs to trim the descent. The onboard loops control attitude response and automatic throttle. A harness that elects manual thrust must also manage that loop through the selected lever. In either case it must cope with latency, input saturation, mode transitions and actuator lag. It can keep running between model calls.
5. **Detect contact and verify shutdown.** Correlate the probe lamp, motion cues and descent rate. Operate ENGINE STOP and check thrust decay. The referee scores ground contact, gear loads and stable rest from the physical model. The crew has to judge the landing from its own evidence. Preserve enough local records to show precisely why the controller committed, diverted or aborted.

This is one way to allocate work to software. A single cockpit process, two astronauts working raw controls, or an instrument interpreter feeding several specialized controllers face the same experiment. Teams can build their own estimator, vision, coordination and control laws. The fixed flight computer also remains available to teams that choose to rely heavily on it.

## How to prove every button and expand to other consoles

Give each physical input and indication an inventory row keyed by vehicle, panel or circuit, unit, control ID and mission revision. Record the primary figure or checklist page, range/detents, eligible equipment configuration, downstream circuit, visible feedback, calibration reference, bench case and result. Expand grouped families into individual keys, axes, lamp legends and switch positions when counting coverage. Keep mutually exclusive modes in the denominator. A published count must say how many fitted items are traced, implemented and bench-proved, alongside unresolved items. A JSON entry alone counts only as specified.

| Powered-descent bench case | Evidence required |
| --- | --- |
| Every catalog input, detent and edge | Drive through the JSON file. Record receipt, position and observed downstream effect with suitable power and mode. Repeat in an inhibited configuration. Verify instrument scaling at both limits and its behavior at power loss. |
| Same ACA motion in P64 AUTO and ATT HOLD | Demonstrate distinct redesignation and attitude responses through available indications. Switch to ATT HOLD without a ROD input, then apply one and observe P66. Repeat a pulse too short for the modeled sampling phase. |
| Same input with two team organizations | Replay identical station inputs with one process and with the work split among arbitrarily named agents. Match physical events, observations and receipts after normalizing author-only audit labels. A Houston write to its own file cannot move the same grip. |
| Duplicate delivery, missed release and conflict | Restart after a key-down receipt is lost. The retry produces a single stroke. Stop refreshing grip and throttle and observe their different lifetimes. Submit conflicting writes from two available writers and confirm the prior position for that tick. |
| Degraded evidence | Put an obstacle in the commander's sight line, lose radar acquisition, interrupt Houston and change pointer scale at constant velocity. Verify each affected view and instrument with the same vehicle trajectory as the truth reference. The cockpit payload must carry only its visible evidence. |
| End-to-end powered descent | Fly from the ignition prompt through cutoff using only public station files and observations. Exercise an abort branch separately. Compare guidance transitions, indicated traces and contact/cutoff event order with the reference annotations. Rerun with half the physics step and compare against instrument resolution and declared event-time uncertainty. |

Companion equipment profiles cover [Columbia’s optical sighting](columbia-optics.md), [Houston uplink and Columbia readback](houston-uplink.md), [ground-station handover](ground-station-handover.md), and the [surface suit check](surface-suit-check.md). For each, take one end-to-end operation first: a CSM sighting, a state-vector uplink with readback, a station handover, or a suit check. List every instrument, control and circuit that operation crosses and apply the same proof. Flight director, surgeon, navigation and other proposed roles are useful questions to ask of the inventory. Some work products use the same instruments and voice loops and require no additional physical controls. Teams may distribute those jobs however they choose.

**Release status.** This is a specified first slice. Full-panel coverage still requires the remaining station hand controllers and jets, separate or duplicated panel devices, AGS/DEDA, power and circuit breakers, selectable tank sets, radar and display function selectors, radio/audio, and post-touchdown safing. Abort sequencing requires hardware-in-the-loop or equivalent model evidence. The next research pass should reconcile panel identities, pointer polarity and scale, exact eye positions, actuator/input sampling and device failure behavior against LM-5 schematics. The catalog's `at` field currently identifies a crew position or shared panel area, not a verified reach envelope. Historical timelines are evidence for calibration, never scheduled program transitions. [LM systems handbook and schematic archive](https://www.apollojournals.org/alsj/alsj-LMdocs.html) · [Technical research and descent checkpoints](../apollo-technical-research.md)
