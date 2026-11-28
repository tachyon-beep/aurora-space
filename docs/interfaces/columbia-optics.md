# Columbia · optical landmark sighting

**Bench contract `csm107-optics-bench.1`.** Acquire lunar landmark A1 through Columbia's optics, track it across the field, obtain five useful marks and leave the operational state vector unmodified. A mark captures the instrument angles, inertial attitude and computer time through the onboard mark routine. The equipment will happily mark the wrong crater. Recognizing the feature, deciding whether a mark is good and interpreting the subsequent computer prompt belong to the team.

The historical reference is unusually specific. The Apollo 11 flight plan gives an A1 map reference, sighting geometry and five requested marks, with an instruction to withhold incorporation. The mission report records five sextant marks in manual-resolved mode. Those sources establish an observable outcome without prescribing which agent looks through which instrument. [Flight plan p. 3-53](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/a11final-fltpln.pdf) · [Mission report table 8.6-V](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A11_MissionReport.pdf)

## What arrives at T−12

Issue the [Columbia station JSON](columbia-optics.station.json), the A1 chart and predicted pass card, the CSM-107 P22 checklist, the Comanche 55 display conventions, labeled calibration scenes and an unlabelled moving rehearsal scene. The scored fixture starts at lunar day lighting in sighting attitude with the optics uncovered, powered and previously zeroed, IMU aligned, P22 running and known-landmark coordinates entered. The optics mode starts in CMC, ZERO off, MED, RESOLVED and telescope slaved to the sextant. The grip is centered and buttons released. The simulated spacecraft executes the fixture's prescribed pitch history while its orbit evolves. A whole-vehicle run obtains that attitude from Columbia's flight controls. The optical hand control can never rotate the spacecraft. [CSM-107 checklist, P22 pp. 3-5–3-6](https://www.ibiblio.org/apollo/Documents/Apollo11_Checklist_CSM107.pdf)

## Eyes, hands and a mark

| Equipment | What the public harness gets |
| --- | --- |
| Scanning telescope (SCT) | A 60° field, its reticle and whatever terrain is illuminated, in focus and in view. Acquire the pattern of features and relate it to the chart. |
| Sextant (SXT) | A 1.8° field at 28× with a fixed and a steerable line of sight. The spacecraft turns the fixed line, and the shaft and trunnion position the steerable line. Render the optical combination and reticle at the eyepiece. Register the chosen feature at the intended crossing. Each view has its own geometry, resolution and boresight. A frame carries pixels, dimensions and local capture time. |
| Telescope angle counters | The exposed shaft and trunnion counter faces report mechanism position. Compare their motion with the eyepiece while slewing or zeroing. A counter can move while the operator tracks the wrong feature. |
| Lower equipment bay DSKY | Lit program, verb, noun, registers and legends, including the mark request and later navigation-change display. Shaft and trunnion values can be read when the selected display actually presents them. A frame of a view contains no landmark ID, true pointing error or hidden quality flag. |
| Optics selectors and hand controller | CMC can drive the optics using its navigation estimate. In MAN, DIRECT maps lateral and vertical grip displacement to shaft and trunnion drives. RESOLVED transforms manual input into image motion. Speed changes manual drive response. The telescope trunnion may be fixed or slaved. ZERO drives the zeroing sequence. |
| MARK, MARK REJECT and navigation keyboard | Press MARK while the feature coincides with the reticle and the computer requests marks. MARK REJECT lets the crew withdraw the latest eligible mark. Key the subsequent P22 prompts through the DSKY. Five marks, five button presses and five correct feature identifications are separately testable. |

The CSM-107 checklist calls for a 20–30 second interval between marks. This is a procedural choice with a moving target. It is not a station-file rate limit. Collins describes using automatic acquisition before working manually at the optics. In a deliberately biased fixture automatic pointing may center the neighboring feature. [CSM-107 P22 procedure](https://www.ibiblio.org/apollo/Documents/Apollo11_Checklist_CSM107.pdf) · [Crew debrief §11.3](https://nasa.gov/wp-content/uploads/static/history/alsj/a11/a11tcdb.html) · [Block II optics procedures §4.7.5, later edition](https://www.ibiblio.org/apollo/Documents/SM2A-03-BLOCKII-4.6_4.8.pdf)

## Station contract

Use the exact file envelope, 50 ms input tick, receipts, idempotent replay, conflict, expiry, observation cursors and DSKY/image formats from the [descent contract](lm-powered-descent.md#on-the-wire). The catalog's `at` labels describe installed equipment. The mount belongs to Columbia. Anyone there, including installed team software, can drive it. The two eyepieces can be sampled concurrently. Program selection and navigation updates share the spacecraft's one CMC.

Selectors use `detent` and latch. Axes use `axis_fraction` with center zero and the catalog sign convention. Release or 250 ms without renewal returns the grip to center. The optics retain their resulting pointing subject to the selected mode. A `button` takes only `pressed` (boolean). The rising edge operates the contact, a hold produces no new edge, and release or 250 ms lease expiry re-arms it. The DSKY uses `key` and `pressed` with the descent keyboard rules. Positions are mechanical readbacks including inhibited inputs. Blank or obscured scenes retain reticle and illumination behavior appropriate to that eyepiece. Nothing in a local application receipt certifies a mark was accepted.

Example submission after switching to manual tracking, followed by its local receipt and one independently sampled sextant frame. The image dimensions are illustrative bench values.

```json
{"id":"sight-17","expires_at_met_ms":297780300,"actions":[{"control":"optics.mark","pressed":true}]}
```

```json
{"cursor":71,"run":"bench-a1-01","id":"sight-17","stage":"applied","met_ms":297780100,"results":["moved"]}
```

```json
{"run":"bench-a1-01","channel":"sxt.eyepiece","seq":290,"sample_met_ms":297780100,"value":{"frame":"sxt-290","width_px":512,"height_px":512}}
```

The additional `sct.angle_counters` channel uses `counter_faces`, an object with `shaft` and `trunnion` strings transcribing only the characters visible on each mechanical counter, preserving signs, leading zeros and display precision. Publish labeled face photographs or diagrams and scale with the fixture. Sweep shaft and trunnion separately against a known angular reference and compare each face at rest, at travel limits and while the other axis moves. [Block II guidance manual §§2-5.1–2-5.2](https://www.ibiblio.org/apollo/Documents/apollolunarexcuracel_1.pdf)

**How to fly the sighting.** Use the broad scene and pass card to acquire. Bring the feature onto the appropriate sextant reticle, read the mark request, press and release MARK, and continue to track between sightings. Record the image and its acquisition time alongside each contact so a late/off-target sight can be rejected and repeated. At the end, inspect the P22 proposed change and follow the fixture's non-incorporation instruction. A controller can process both images, fly the hand controller and operate the keyboard. It can also divide those functions among any number of collaborators.

## Proof inventory

For each row, save the public file submission, local receipt, observed face or images and a private reference trace aligned to the same MET. Drive every listed detent or key and both button edges. The inhibited case must still exercise the physical input. The private trace distinguishes a working switch in a disabled circuit from a disconnected switch that happens to look right.

| Catalog control | Positive witness | Counterexample or boundary |
| --- | --- | --- |
| `optics.mode` | With a known CMC tracking request, switch CMC→MAN→CMC and compare servo response to independently predicted moving sight lines. | In CMC apply a manual grip input. It moves locally while the drive continues following the CMC. |
| `optics.zero` | From nonzero shaft/trunnion, assert ZERO and complete the CSM-107 zero interval, then return OFF and reacquire. | Interrupt before the documented 15 seconds. Check actual CMC response and residual pointing. |
| `optics.coupling` | Apply the same two-axis inputs in DIRECT and RESOLVED at a nonzero shaft angle. Compare direction in each reticle with the wiring reference. | At an orientation where the mappings nearly coincide the test has little power. Repeat rotated and with motors inhibited. |
| `optics.speed` | At LO, MED and HI measure angular displacement over equal intervals before reaching a stop. | Centered grip and an unpowered drive produce zero commanded motion at all three settings. |
| `optics.telescope_trunnion` | Sweep SXT. Check the SCT scene against ZERO_DEG, OFFSET_25_DEG and SLAVE_TO_SXT separately, including return to slave. | Fixed SCT settings must leave the independent sextant sight line intact. |
| `optics.hand.horizontal`, `optics.hand.vertical` | Exercise each alone at −1, a negative interior value, zero, a positive interior value and +1. Track the reticle-relative displacement with the other axis centered. Repeat diagonally. | Test travel limits, lease expiry, reversal and loss of manual authority. Check the published frame polarity. |
| `optics.mark` | On a known feature during a mark request, compare the latched time and instrument angles with an independently rendered line of sight. | Press outside the accepting routine, hold across ticks, retry the same ID, then deliberately mark the wrong feature. Only the last case can yield a valid but inaccurate measurement. |
| `optics.mark_reject` | Mark a known offset, release, reject it, then replace it. Check the mark history and resulting P22 solution. | Reject with no eligible mark and retry a lost receipt. Neither may erase an older unrelated measurement. |
| `nav.dsky.key` | In suitable prompts, prove each digit, sign, VERB, NOUN, CLR, PRO, KEY_REL, ENTR and RSET against the appropriate CMC response and visible face. Exercise down, hold and release. | Repeat with keyboard unavailable and with a conflicting key. Rejecting a proposed navigation update must preserve the pre-pass solution propagated to the comparison epoch. |

**End-to-end qualification.** Run A1 and a held-out displaced-landmark pass. Score angular residual at mark time, time-tag error, target identification, accepted/rejected mark history and navigation state after the final prompt. Include a blank-field pass and a reticle misalignment. Calibrate SCT/SXT field, magnification, inversion, reticles, response curves, pixel quantization and lag against configuration-specific optics evidence. Set angular tolerance from resolvable angle per pixel plus calibration uncertainty, and timing tolerance from exposure and latch uncertainty before testing the candidate. Halve the physics step with the same input and acquisition times. Swapping agent names or splitting image processing from actuation must leave instrument results identical. The five historical marks provide a mission-level check, not a substitute for calibrating individual marks.

**Status.** The ten control entries and five observation channels are specified. The release still needs measured servo and eye geometry, a registered A1 scene, a reference CMC mark trace and bench execution. Attitude maneuvers, stowage, lighting and hardware power switching sit outside this configured sighting slice.
