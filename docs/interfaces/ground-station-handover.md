# Ground network · two-station handover

**Bench objective.** Move Columbia's uplink, telemetry and downvoice from ground site A to site B during an overlap in lunar visibility. Leave B carrying usable traffic as A sets. The two sites can receive at the same time. Enabling B's receiver, radiating from B, routing Houston's command symbols to B, and selecting B's returned telemetry are four separate acts. A team can succeed at one while failing at the others.

Apollo 11 lost uplink lock and command capability when the Grand Bahama transmitter stopped about 30 seconds early on ascent. Bermuda recovered two-way lock at the scheduled handover. This is a historical failure signature for the bench. The lunar pass below uses synthetic sites and different propagation delays. A Goddard acquisition study separately describes antenna pointing, two-way RF acquisition and PCM synchronization. It also describes observing the ground receiver follow the ground transmitter sweep as evidence of coherent turnaround. [Apollo 11 Mission Report §6](https://sma.nasa.gov/SignificantIncidents/assets/apollo-11-mission-report.pdf) · [R. H. Newman, *Typical Acquisition Procedure*, pp. 261–264](https://ntrs.nasa.gov/api/citations/19650025875/downloads/19650025875.pdf)

## T−12 kit and starting state

Issue [site A](handover-site-a.station.json), [site B](handover-site-b.station.json) and [Houston routing](handover-houston.station.json) files. A and B deliberately have the same revision and control names. Their mounted locations bind them to different dishes. Supply site coordinates, predicted pointing tracks, local horizon masks, overlap estimate, clock and calibration cards, circuit diagram, frame format, radio test traffic and a practice pass. A starts in AUTO, receiving and radiating, with all three Houston routes on A. B starts on PROGRAM with zero trims, receiver and transmitter in STANDBY. Both terrestrial coordination circuits are up. Button contacts are released. Initial position and panel observations precede input.

The isolated fixture plays ordinary time-coded spacecraft telemetry and identifiable downvoice clips. Houston's ordinary uplink input carries periodic test symbols through the selected circuit. The simulator records their reception at Columbia for debrief. In the combined mission the actual crew and [Houston load encoder](houston-uplink.md) supply this traffic. Neither fixture grants Houston a remote transmitter switch. A site may be operated by installed team software or by a white-team site operator answering the same terrestrial loop. The team chooses who plans, negotiates, operates and verifies.

## What each location can see and touch

| Location | Available controls | Evidence at that location |
| --- | --- | --- |
| Either ground site | Program or automatic antenna tracking, independent azimuth/elevation trims, receiver acquisition, transmit carrier, terrestrial talk key and microphone. | Mechanical switch and trim positions, actual dish encoders, receiver level, carrier lock, PCM frame sync, a ground-derived coherent-return indication, forward power meter and locally decoded frames. Both teams can hear the ground coordination loop if their circuit works. |
| Houston | Independent switches for the outgoing uplink circuit, incoming telemetry and incoming spacecraft voice. Terrestrial loop talk key and microphone. | Its own switch positions, frames and audio actually delivered by the selected return circuits, plus site reports on the ground loop. The switch position alone says nothing about a remote dish or whether Columbia received a symbol. |

**Harness behavior.** Use the pass prediction to point B and acquire while A still serves. Compare encoders with the prediction, carrier with frame sync, and frame contents across the overlap. Coordinate the transmitter transfer over the ground circuit. Check B's local two-way evidence and the arrival of useful data at Houston. A team can switch downvoice and telemetry at different times or revert either one while A is still viable. If two carriers arrive together, the link model determines capture, interference or loss from power, frequency, timing and receiver state. There is no hidden ownership token that quietly suppresses the losing transmission.

## Wire contract

Use the [common station envelope](lm-powered-descent.md#on-the-wire), including the 50 ms input tick, expiry, per-mounted-station replay, conflict rules and local receipts. Selectors take one catalog `detent` and latch. A `setting` takes one finite numeric `value` in degrees on the inclusive −2.0…+2.0 grid at 0.1° increments. Compare as decimal tenths. In PROGRAM add the terms to predicted site-local azimuth (positive clockwise from north) and elevation (positive up). Apply servo dynamics, travel limits and horizon obstruction separately. AUTO uses receiver tracking error after acquisition, drops to the published reacquisition behavior on loss, and retains the manual trims for the next return to PROGRAM. For this bench the loss behavior holds the last demanded angles until reacquisition or a mode change. Trim bounds and fallback are bench choices.

A site's transmitter can emit carrier independently of the Houston uplink circuit. Only the selected site's terrestrial feed receives outgoing modulation. A route change applies to traffic entering the switch after its effective tick. Previously launched samples finish their journey. Never relabel an old frame as a new B frame on reconnect. The terrestrial `loop.ptt`, `loop.mic` and received audio use the [100 ms PCM and push-to-talk contract](houston-uplink.md#what-crosses-the-two-files). This loop connects the three ground endpoints and never substitutes for air-to-ground voice. The bench fixes upvoice and command modulation to the same outgoing route.

| Channel format | Value and clock |
| --- | --- |
| `positions`, `az_el_deg` | Positions follow the common contract, excluding microphone samples. Encoders return an object with `az_deg` in [0,360) and `el_deg` in degrees above the site horizon, quantized to dial resolution. Capture time is local. |
| `receiver_face`, `relative_power` | Receiver object has `level_dbm` (rounded meter value or null for unreadable), and lit indications `carrier_lock`, `pcm_sync`, `coherent_return` (booleans). The last is derived from observed turnaround response to the site's configured acquisition sweep after propagation. Forward power is a percent of calibrated local rated output. It can remain high while Columbia is occulted. |
| `frame_record`, `routed_frame` | A local frame contains `bytes_b64`, standard base64 of the synchronized frame in wire order. Houston receives `site` (A or B, tagged at terrestrial ingress) and `bytes_b64`. Channel sequence and sample MET are local acquisition/receipt metadata. Infer onboard time and duplicated or missing flight frames from their transmitted contents. |
| `received_audio` | Received PCM frames as in the uplink profile. Houston's `downvoice.rx` carries spacecraft audio from the selected site and `loop.rx` carries ground coordination. Reception gaps can differ. |

Example B-site input, B's local receipt, and a separate Houston observation. The observation is a synthetic four-byte fixture frame, not evidence produced by the switch receipt.

```json
{"id":"b-acquire-8","expires_at_met_ms":390000250,"actions":[{"control":"rx.mode","detent":"ACQUIRE"},{"control":"antenna.az_trim","value":0.3}]}
```

```json
{"cursor":18,"run":"bench-handover-01","id":"b-acquire-8","stage":"applied","met_ms":390000100,"results":["moved","moved"]}
```

```json
{"run":"bench-handover-01","channel":"telemetry.rx","seq":812,"sample_met_ms":390001350,"value":{"site":"A","bytes_b64":"AQIDBA=="}}
```

## Control proof inventory

Run each site row twice with independent inputs, once per physical mount. Reverse the geometry in a second pass so that proficiency at acquiring B cannot mask a broken receive chain at A. Record the command, local receipt, local indication, remote evidence when available and the private antenna/RF/circuit trace.

| Input and mount | Working witness | Inhibited or misleading case |
| --- | --- | --- |
| `antenna.track`, A and B | In PROGRAM follow a moving prediction. Acquire, select AUTO and follow a deliberately biased actual track. Return to PROGRAM and recover the stored trims. | With no acquisition, AUTO cannot follow a hidden spacecraft position. Break lock, observe the specified hold and reacquire. |
| `antenna.az_trim`, `antenna.el_trim`, A and B | Sweep each independently through both bounds, interior values and zero. Compare encoder sign, settling and signal level with a known beam crossing. Exercise a combined offset. | Reject off-grid and out-of-range values. In AUTO, setting a trim must leave closed-loop pointing unaffected until PROGRAM is reselected. |
| `rx.mode`, A and B | STANDBY→ACQUIRE under illumination. Observe level, carrier, then correctly decoded frames after configured acquisition delays. Return to STANDBY. | Supply carrier with invalid frame synchronization. A lock indication can light while zero usable frames emerge. |
| `tx.carrier`, A and B | STANDBY→RADIATE→STANDBY. Check local forward power and independently measure delayed coherent return and receipt of routed test symbols. | Leave modulation routed to the other site, mask the spacecraft, or overlap transmitters. The local power meter alone must not imply usable uplink. |
| `route.uplink`, Houston | For NONE, A, B trace distinct test symbols from terrestrial ingress to each site's modulator and on to the modeled spacecraft. | Select B while its transmitter is off. Check a route change mid-stream and do not redeliver symbols launched earlier. |
| `route.telemetry`, Houston | Select A, B and NONE with distinct frame patterns and verify delivered bytes, provenance and silence after in-flight frames drain. | Cut only B's backhaul. B can still see good local PCM while Houston receives a gap. |
| `route.downvoice`, Houston | Use distinguishable recordings on the two inputs. Check A, B and NONE independently of telemetry selection. | Switch to a carrier with voice missing while telemetry continues. A stale clip must never replay as a fresh crew call. |
| `loop.ptt`, `loop.mic`, each of A, B and Houston | Test each endpoint as sender and receiver. Key, renew, send calibrated tone and spoken call, release mid-frame and verify actual far-end sound. | Test unkeyed speech, timeout, overlapping/bad frames, disconnected site leg and retry after a lost receipt. Cutting RF alone leaves the ground loop usable. |

**Flight qualification.** Measure uplink interruption at the spacecraft, missing/duplicated telemetry frames and unintelligible voice intervals at Houston separately. Publish permitted gaps from the run's link budget and mission objective before rehearsal. Repeat the early-shutdown fault, wrong-route and terrestrial-only outage, an abbreviated overlap, and loss of visibility at both sites. Use an independent light-time/visibility calculation and known frame sequence to score the traces. Re-run with the physics step halved at fixed input and acquisition times, then redistribute the ground functions among agents. Event order and outcomes should agree within declared timing resolution. The historical 30 seconds is a fault input for one test, never an allowed outage by default.

**Status.** This specifies two identical seven-control terminals and a five-control Houston switch position. Site geometry, receiver thresholds and hysteresis, servo rates, acquisition sweep, dial precision, multipath/capture response and terrestrial transport latency need calibrated fixtures and a running bench before any control is marked proved.
