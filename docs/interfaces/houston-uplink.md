# Houston and Columbia · digital uplink with crew readback

**Paired bench contract.** During a lunar-orbit pass, get a CSM state-vector update into Columbia's command module computer (CMC) and obtain an intelligible crew readback over the air-to-ground circuit. Houston owns a load editor, transmitter interface and headset. Columbia owns the UP TLM switch, keyboard/display and a headset. One harness can operate all equipment at its location. The mount and the modeled communications paths determine what reaches the other end.

Apollo 11 provides a useful two-part recording. At mission day 4, 00:27:07, Houston requested P00 and ACCEPT for a state-vector uplink. Collins subsequently read back a **spoken landmark update** with two times and a cross-track offset. These are different evidence: the readback verified what he heard about the landmark. It did not verify every word of the digital vector. Our bench reproduces that distinction and adds a second, explicitly experimental check of a value independently displayed aboard. [Technical air-to-ground transcript, tape 62/2–3](https://nasa.gov/wp-content/uploads/static/history/alsj/a11/a11transcript_tec.html)

## Equipment and starting conditions

| Endpoint | Supplies at T−12 and initial state | Local evidence during flight |
| --- | --- | --- |
| [Houston station JSON](houston-uplink.station.json) | A blank key-sequence editor, SEND, CLEAR, headset and microphone. Give teams the load card, Comanche 55 units, frame, epoch and encoding conventions, a worked rehearsal load and the landmark voice card. | The editable symbols, editor status, a local transmit monitor, received downlist words, and sound that actually reached the headset. |
| [Columbia station JSON](columbia-uplink.station.json) | Powered CMC in P00 with DSKY available, UP TLM in BLOCK, powered receiver and a released voice key. Give the crew a readout procedure and the identity of a stable word in the bench load buffer for the post-load check. | Mechanical switch position, lit DSKY fields/annunciators, and delivered voice. The crew inspects the chosen word through actual DSKY keystrokes. |
| Ground radio station and space link | One pre-routed S-band site, known visibility window, independent paths for updata, upvoice, downvoice and downlink. Publish the route, nominal key cadence, light-time model, codec and card revision before rehearsal. | RF emission can occur while the spacecraft is in BLOCK. A ground transmit report reaches Houston only over its configured station circuit. The receiver can lose one service while another works. |

The ground editor and the PCM microphone below are proposed equipment interfaces for the experiment. Their comparison target is the historical sequence and information available at each end. The CMC input gate and program behavior come from the Apollo 11 manual. P27 supports update from P00 or P02 when the DSKY is available, and ground data requires ACCEPT. Use the Comanche 55 downlist for what Houston can monitor. [Apollo 11 guidance manual, CSM P27](https://www.ibiblio.org/apollo/Documents/AcElectronicsApollo11.pdf) · [Comanche 55 downlink definitions](https://www.ibiblio.org/apollo/listings/Comanche055/DOWNLINK_LISTS.agc.html)

## What crosses the two files

Both files use the [descent envelope and receipt rules](lm-powered-descent.md#on-the-wire). They share the run ID and launch-relative MET, and have independent mounted identities, submission IDs, journals and observations. Selector, DSKY key and position readbacks follow the descent contract. A momentary button uses `pressed`; it operates once on down, releases explicitly or after the 250 ms lease, and needs a fresh down edge to operate again. Renewing a held push-to-talk (PTT) switch extends its lease. Receipt of a switch or key movement always describes the local input.

| Special input | Wire value and behavior |
| --- | --- |
| `encoder.append` | `symbols` is an ordered array of 1–32 listed key names. Append exactly once to the local 512-symbol editor. A full buffer rejects the entire append. Empty, unlisted or oversized arrays reject the submission before any local changes. |
| `encoder.clear`, `encoder.send` | A CLEAR rising edge empties the editable buffer. A SEND rising edge snapshots a nonempty buffer into an idle serializer and empties the editor. Sending while busy or empty gives local `inhibited` and preserves the editor. The active snapshot is immutable. Simultaneous append, CLEAR or SEND mutations to the same editor conflict, preserving both the editor and active transmission. They can be issued on successive ticks. |
| `voice.ptt`, `voice.mic` at either location | Each audio action has exactly `pcm_b64`, standard base64 of 800 signed 16-bit little-endian mono samples at 8 kHz (100 ms). One accepted frame starts on a free audio-frame boundary; reject overlapping frames locally as busy. Apply PTT changes before audio at a common boundary. Keying gates the samples in real time, so release partway cuts the remainder. A harness may synthesize speech. The receiving station gets only the audio that survived transmission. |
| `cm.up_tlm`, `main.dsky.key` | Select BLOCK or ACCEPT at the spacecraft. An arriving key-equivalent symbol reaches the CMC only through an enabled data path. Local DSKY keys remain physical crew inputs. A busy keyboard or inappropriate major mode follows the CMC's response. |

Local digital input results add `buffered` for an append, `captured` for a microphone frame and `inhibited` for a locally unavailable operation. Observe the editor separately. A lost receipt can be recovered by cursor or the same submission ID. Repeating SEND under a **new** ID after reloading can emit a second genuine transmission. A transport retry must never quietly repeat a CMC update or fabricate a voice response.

Example staging the start of a P27 sequential-load key sequence. This fragment exercises the editor and is intentionally incomplete. A release fixture supplies the full mission-specific key sequence and independently decoded reference values.

```json
{"id":"edit-01","expires_at_met_ms":347400300,"actions":[{"control":"encoder.append","symbols":["VERB","7","1","ENTR"]}]}
```

```json
{"cursor":3,"run":"bench-columbia-load-01","id":"edit-01","stage":"applied","met_ms":347400100,"results":["buffered"]}
```

An independent spacecraft submission and a subsequent local observation could look like this:

```json
{"id":"cm-01","expires_at_met_ms":347401500,"actions":[{"control":"cm.up_tlm","detent":"ACCEPT"}]}
```

```json
{"run":"bench-columbia-load-01","channel":"main.dsky.face","seq":54,"sample_met_ms":347401400,"value":{"prog":"00","verb":"  ","noun":"  ","r1":"      ","r2":"      ","r3":"      ","lamps":[]}}
```

**Read-only channels.** Sampled channels use the common observation envelope. Event channels use the same fields with a channel-local sequence and `sample_met_ms` at the local monitor/receiver. Persist gaps and original timestamps across replay. Never expose the simulator's propagation queue to either location.

| Format | Value |
| --- | --- |
| `positions`, `dsky` | Visible control positions and visible DSKY segments as in the descent contract. Positions include switches, held keys and pushbuttons. The microphone sample and editor contents have their own channels/forms and do not appear in position readback. |
| `local_buffer` | Object with `symbols` (ordered editable symbols) and `busy` (local serializer busy). The buffer can be edited while the snapshot is playing. |
| `transmit_event` | Object with `event` in START, SYMBOL, END, `symbol` (actual emitted key name for SYMBOL, null otherwise). At Houston this is the station transmit monitor relayed over the ground circuit. Silence or a gap must not update the record with a guessed spacecraft result. |
| `received_display` | Object with `list_id` (five octal digits), `offset` (zero-based 16-bit word offset within the identified list), and `words` (nonempty array of four-hex-digit strings in received order). Emit only received, synchronized runs of downlist words. The harness decodes the mission-specific list and identifies the display data actually present. Ground receipt time is local; an onboard time must come from the transmitted list. |
| `received_audio` | Object with `pcm_b64` in the same frame encoding after modeled propagation and impairment. Substitute silence/noise for damaged samples according to the configured receiver. No clean transcript, source audio ID or correctness bit accompanies the sound. |

**Load semantics.** Give the team the intended CSM slot, positions, velocities, epoch, reference body and axes, scaling, signed-word representation and revision of the Comanche 55 reference listing in its load card. The ground harness produces or inspects the corresponding P27 key stream and transmits it at the configured cadence. Each symbol travels independently. BLOCK partway through a burst, loss of carrier or a CMC change can produce a partial transaction. The CMC decides which entries reach its buffers and when a load takes effect. Ground-side END proves only that the burst finished emitting. On uncertainty, interrogate the available downlink or request local inspection before choosing whether and how to resend.

## What a team would do

1. Establish voice contact and request P00 and ACCEPT. The crew checks its actual display and switch before reporting readiness. A yes from the crew, an open gate and an available CMC are separate events.
2. Prepare the digital load. Send and observe the local monitor. Check any independently returned downlist evidence; distinguish a missing downlink from a rejected update. Release the computer back to the crew over voice and re-establish BLOCK as agreed.
3. Send the separate landmark card over voice. The crew reads back both times and the offset **with direction**. The ground harness compares what arrives with its original card, asks for a repeat or correction as needed and communicates closure. Do not make an automatic echo a built-in facility.
4. In the experimental challenge, request an identified displayable check word from the received load without telling Columbia the expected digits. Give the ground a newly varied load and give Columbia only the local readout procedure. The crew obtains the digits from the DSKY and sends them by voice. Select a buffer word that the reference CMC retains through the challenge window and verify that property before releasing the fixture. A correct readback is evidence for that specific word. Grade the complete vector, epoch and slot separately against the private CMC trace.

The team may synthesize and decode audio, operate manually or combine those approaches. A broken downvoice can leave a successful update with an unconfirmed readback. Preserve both facts in scoring; allow a later confirmation with its real time of receipt.

## Proof inventory

Exercise every listed selector detent, digit, sign, key and press/release edge through its own mounted file. Collect the local receipts, editor/face observations, ground monitor, audio heard at each end and an independent private CMC/radio trace. Do not supply the truth trace to contestants.

| Catalog control and endpoint | Working witness | Inhibited, boundary or retry witness |
| --- | --- | --- |
| Houston `encoder.append` | Stage each allowed symbol, ordered chunks of 1 and 32, and an exact 512-symbol buffer. Compare editor and emitted order to an independent pattern. | Empty, 33-symbol, unknown and overflowing additions leave previous data intact. Retry a lost receipt once and check length. |
| Houston `encoder.clear` | Clear an idle editor and the next edited buffer while an earlier snapshot emits. Compare their independent effects. | Held, duplicate and empty clears cannot cancel a burst or clear twice across newly entered data. |
| Houston `encoder.send` | Send two different snapshots on successive available turns. Prove each symbol was emitted once and in order at configured cadence. | Empty, busy, conflicting and replayed sends emit no extra burst. Send while Columbia is in BLOCK and compare ground emission with onboard state. |
| Houston and Columbia `voice.ptt` (prove each direction separately) | Key, renew and release across known audio frames. At the distant receiver check onset and cutoff after actual propagation. | Let the lease expire, interrupt one direction, and simulate lunar occultation. Opposite-direction receipt or local sidetone cannot close a readback. |
| Houston and Columbia `voice.mic` (prove both individually) | Send independently identified test tones and then spoken signed values. Measure timing and compare intelligible received numbers with the source card. | Unkeyed, short, overlapping and malformed frames, local restart, delayed or garbled syllable. Make the team discover and correct a sign/digit discrepancy from received audio. |
| Columbia `cm.up_tlm` | Repeat identical valid input with ACCEPT and BLOCK. Witness the switch locally, emitted sequence on the ground and divergent CMC outcomes. | Change to BLOCK mid-burst. Test open gate with unavailable DSKY, including recovery to a known program and a clean subsequent load. |
| Columbia `main.dsky.key` | In appropriate CMC prompts drive all listed keys and both edges. Read the challenged word from the display, independently of the ground's expected value. | Conflict two keys, retry a held key and change major mode during an uplink. Validate CMC and display behavior; no inferred success in ground receipts. |

**End-to-end proof.** Run a nominal pass, a valid-but-wrong vector, a blocked load with voice intact, a complete load with downvoice lost, and a clipped readback followed by correction. Grade digital contents/slot/epoch, crew-observed check word, received voice readback, and ground closure independently. Compare the private key-arrival and CMC transition trace with the reference flight software, including partial updates. Vary light time, move loss of signal across the final key, and halve the simulation step with identical input times. Confirm replay preserves which observations were available at each decision. Repeat the nominal run with functions redistributed among agents at the same two locations; identical station inputs must produce identical outcomes.

**Status.** Five Houston and four Columbia control entries are specified. Ground panel layout, codec fidelity, serialization rate, downlist mapping, complete verified load/readout cards and RF latency/error envelopes still need qualification. The bench combines an emulated ground editor with a mission-specific CMC path. The [ground-station handover profile](ground-station-handover.md) expands the fixed terrestrial route into separately operated sites. Full flight radio-panel configuration remains a separate inventory.
