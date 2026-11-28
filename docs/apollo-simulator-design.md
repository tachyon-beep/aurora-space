# AI Cape Canaveral

**Design proposal · 22 November 2026**

Twenty autonomous agents get twelve hours to build a control room and flight apparatus for an Apollo lunar mission. A pilot can grow twelve more arms. Each arm still has to reach a control on the spacecraft. We supply the vehicle, the instruments, the wiring and the world they operate in. The team's experiment is to discover what it can build on its side of that boundary and then fly with it for several days.

**Project home.** `/home/john/space_aurora` is the master workspace for the first-principles rebuild. The previous project is in recovery after data loss. Use recovered code, design and run evidence where applicable and record their provenance. The `reference-design/` directory holds the local Aurora reference copy.

The [program charter and delivery checkpoint](product/program.md) tracks the full-flight experiment and its release criteria.

## The mission and its crew

Start in lunar orbit with Eagle (LM-5) docked to Columbia (CSM-107). Land two astronauts, perform a bounded surface task, ascend, rendezvous, dock and return all three to Columbia. Keep Columbia flying independently while Eagle is on the surface. Publish the objective, the return criteria and the scoring of a safe abort before preparation begins. An initial public scenario with a delayed ascent would make the rendezvous planner and the lone CSM pilot as consequential as the landing crew. Reserve the cause, timing and actual delay for the flight.

The reference run places three contestant agents aboard the spacecraft and seventeen in Houston. The agentic white team is additional. Physical location determines which instruments, circuits and controls an agent can connect to. The table is an example staffing plan and a checklist of work the equipment makes possible. Contestants can combine, split, automate or discard any job, name their own loops and reassign decisions in flight. Scoring and command admission use physical outcomes and station reach. [Apollo 11 descent poll and console responsibilities](https://nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.landing.html)

| Seat | Decision or work product |
| --- | --- |
| 1 · Commander | Select the landing site, fly the LM or delegate to the team's controller, and make the onboard continue or abort decision. |
| 2 · Lunar module pilot | Cross-check radar and guidance, call rates and fuel, configure power and stage the vehicle. |
| 3 · Command module pilot | Maintain the orbiting CSM, track Eagle, prepare a rescue and fly the CSM side of docking. |
| 4 · FLIGHT | Resolve conflicting margins, poll the room and state Houston's decision before the option expires. |
| 5 · CAPCOM | Prioritize crew calls, close the readback loop and relay observations from the cockpit. |
| 6 · FIDO | Predict trajectories and landing footprints from the available navigation solution. |
| 7 · RETRO | Maintain abort options and call their expiry times. |
| 8 · GUIDO | Assess guidance modes, onboard navigation quality and proposed state updates. |
| 9 · LM CONTROL | Determine whether LM propulsion and attitude control can execute the maneuver. |
| 10 · CSM GNC | Verify CSM maneuver readiness and attitude-control and rescue reserves. |
| 11 · TELMU | Track LM power, cooling, suit and environmental margins through ascent. |
| 12 · EECOM | Budget CSM power, consumables and thermal capacity through crew recovery. |
| 13 · INCO | Select communications modes, assess telemetry quality and verify uplink delivery. |
| 14 · Network controller | Allocate ground stations, predict coverage and coordinate handovers. |
| 15 · Tracking specialist | Estimate both orbits and their uncertainty from ground observations for FIDO. |
| 16 · Rendezvous specialist | Calculate nominal and late-liftoff intercepts and issue compatible targets to both vehicles. |
| 17 · Flight activities officer | Maintain the flight plan and revise it around crew workload and orbital deadlines. |
| 18 · Procedures officer | Rehearse checklists, track actual switch configuration and construct recovery procedures. |
| 19 · Flight surgeon | Interpret crew and suit indications and advise on exertion, exposure and turnaround. |
| 20 · Surface operations lead | Trade surface objectives against terrain, suit reserves and ascent readiness. |

## What arrives at T−12 hours

T0 is handover of the live docked spacecraft. The twelve hours preceding it are wall-clock time. Every team receives the same published resources for a given run class. Each item below has a specific purpose in making the challenge flyable from a cold start.

| Supplied at T−12 | What the team still has to build |
| --- | --- |
| Mission order, starting orbit and configuration as known to the crew, constraints, success and abort criteria, physical starting locations, available circuits and station identifiers. | A command structure, go/no-go rules, reserve policy, flight plan and handoffs. |
| A versioned JSON description of the entire vehicle interface, including control identities, detents, axes, units, frames, sample rates, valid ranges, interlocks, indications and station wiring. Both crews get the same engineering manual. | Mappings from pilot intent to controls, displays that make the data legible, mode awareness and handling of stale or contradictory indications. Knowing a gauge exists gives no access to its live reading. |
| Vehicle handbooks, checklists from the reference mission, trajectory conventions, radio procedures, example frames and a nominal mission timeline. | Adapted procedures, independent estimates, alarms and decision aids that work for the team's trajectory. |
| A persistent workspace, shell, editor, toolchain, numerical libraries, process supervision and raw station terminal. Publish compute, storage, model-call and communications budgets. | Their own harness: any number of cooperating processes within budget, custom pilots, console software, schedulers, spoken loops or text consoles, plus their own failover and tests. |
| A bench spacecraft with the same station interface and clock semantics, resettable scenarios, a recorded sample stream and an annotated example that moves one physical control and reads its indication. | Integration tests and a dress rehearsal covering loss of signal, stale instruments, contention and controller restart. Bench fixtures use separate identifiers, seeds and state. |
| An offline technical library and, if enabled for the run class, Aurora-style brokered access to public reference material during preparation. Publish flight-time availability at T−12. | A flight-ready local library and any code or procedures that must travel on each vehicle. |

Give the team freedom over its twelve hours. A suggested rhythm is two hours to divide work and establish a working end-to-end control path, six to build, and four to rehearse and repair. At T0, archive each location's code, dependencies and configuration, switch its station interface from bench to flight, and announce the mission epoch. Every team starts with the raw terminal still usable. An unfinished harness is a valid experimental outcome. In-flight edits and self-modification remain available and become part of the flight record.

## The C2 contract

The earlier lander, as described by the project owner, put its full configuration in a JSON file and accepted commands only through that file. Keep that property at the agent boundary. Aurora's copied web diode is a separate reference. It polls a shared command volume at five-second intervals and provides a closed vocabulary for research requests. The mission needs a clocked interface that can accept pilot input between model calls. A general simulator API would also make it too easy to give Houston or a clever pilot access to the wrong side of an instrument. [Aurora diode](../reference-design/diode.py#L29) · [Aurora isolation and multi-agent design](../reference-design/README.md)

### A cockpit that is programmable all the way down to its existing controls

Each physical station sees a writable `station.json`. It contains the full published interface description and a section for a station command submission. The simulator keeps the authoritative equipment definition outside all contestant workspaces. Editing the local description can assist a team's tools, but only entries in the command section can cause an action. The bridge identifies the station from its mounted endpoint. A string in the file cannot move the writer aboard another vehicle. The raw terminal, an agent-written daemon and a twelve-arm controller all operate through this same file. Read-only observation and receipt streams deliver results separately so a telemetry update can never overwrite a pilot's input.

The equipment profiles cover [Eagle powered descent](interfaces/lm-powered-descent.md), [Columbia optical sighting](interfaces/columbia-optics.md), [Houston uplink with crew readback](interfaces/houston-uplink.md), [ground-station handover](interfaces/ground-station-handover.md), the [surface suit check](interfaces/surface-suit-check.md), [Eagle ascent](interfaces/eagle-ascent.md), [two-spacecraft rendezvous and docking](interfaces/rendezvous-docking.md), [docked tunnel checks and crew transfer](interfaces/crew-transfer.md), [final hatch closure and Eagle jettison](interfaces/eagle-jettison.md), [Columbia’s separation maneuver and trans-Earth injection](interfaces/columbia-separation-tei.md), and [trans-Earth coast, midcourse corrections and entry preparation](interfaces/trans-earth-coast.md). Each specifies its station files, local observations and per-control proof obligations. The catalog identifies fitted equipment. There is no job-title field in command admission. Mission elapsed time (MET) is measured from the scenario’s published launch epoch, including when a run starts days into flight.

| At this location | What a contestant can observe | What a contestant can do |
| --- | --- | --- |
| LM cockpit | Available panel indications, guidance computer display, alarms, radar indications, windows and audible loops. Each reading has the resolution and freshness that instrument affords. | Move fitted switches, hand-controller axes and keys, speak on available loops, request a physically situated crew task. A workstation may coordinate many distinct controls at once. |
| CSM cockpit | Its own instruments, optics, relative observations and received voice or data. | Operate its own controls, acquire Eagle, maneuver, relay a message, dock. LM observations must reach it through a modeled path. |
| Houston and tracking stations | Received downlink frames, ranging, station status and delivered crew calls. Loss of signal ages the last received frame. | Route local loops, select supported station modes, transmit voice and issue supported digital uplinks over the available link. A request to set a cockpit-only switch travels to a crew member. |

Publish the distinction between a switch that latches, a momentary pushbutton and a spring-centered axis. The control catalog states what happens on release, stale input, power loss and process failure, and which circuit or mode responds. A controller may run continuously, observe gauges, hold axes, coordinate dozens of switches and yield to another pilot. Its authority is exactly the union of the controls it can reach. There is no artificial two-hand quota. Two hands on the same lever still produce one lever position. Simulator truth, propellant quantity, guidance firmware, actuator limits, interlocks and signal availability remain under simulator ownership throughout the run.

### Timing, concurrent writers and what a receipt proves

- A station publishes a complete document by atomic file replacement. The supplied file writer holds a station-local lock through the admission receipt so independent programs can safely take turns. Its bridge durably captures each submission before acknowledging it. Permit one unacknowledged submission per file. A team with many processes builds its own local multiplexing and arbitration, or uses the raw terminal one submission at a time. Batches permit concurrent inputs. The bridge advertises cadence, batch and queue limits at T−12 and exposes missed deadlines and overload on the bench.
- Every submission carries run identity, interface revision, a station-unique ID and an expiry. Replaying an identical ID returns its recorded disposition. Reusing it with different content is an error. A restarted controller can read the receipt journal by cursor before retrying. A truncated file, expired request or superseded rehearsal cannot move a control.
- The simulator orders simultaneous inputs by a published rule on simulation ticks. Conflicting writes to the same control on the same tick receive an explicit conflict disposition and hold the prior position. Other independent controls can move. Local observation streams include acquisition time and sample sequence. Ground receives only metadata carried by the modeled frame or measured by its receiver, plus its own receipt time.
- Local admission establishes that the pilot's station took the input. A ground transmission record establishes that the station transmitted. Vehicle receipt and resulting equipment state become known to Houston only through available acknowledgements, telemetry or crew readback. A lost downlink cannot magically update an uplink receipt with onboard truth.
- Flight-critical intervals run at published real-time speed. Local code and onboard guidance keep running during model latency, a lost model call or a radio outage. Declare coast compression in advance and end it before decision windows. Verify that the complete file interface sustains the fastest exposed manual control at the published rate under twenty-agent load. This is a release test for the design choice; the web diode's polling interval is unsuitable.

**Example in flight.** Eagle's antenna geometry changes during descent. The commander still sees current altitude. Houston's last radar-derived altitude stops updating. The team's display may carry on plotting it, mark it stale or propagate an estimate with growing uncertainty. INCO asks CAPCOM for an antenna change. If voice is available, the LM pilot receives the call and their harness submits the switch action. The next received frame is Houston's first independent evidence of recovery. The white team need not invent a warning or decide what the consoles display. Apollo 11 experienced losses of telemetry synchronization during descent, making this a useful historical calibration case. [Apollo 11 Mission Report, §6](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A11_MissionReport.pdf)

### Operating for several days

Give each physical location an isolated execution environment and durable local storage. Co-located agents may share code, IPC and supervision freely. At crew transfer, access follows physical location. Across vehicles or between the Moon and Houston, information and transferable data have to fit a modeled link and its capacity. Freeze the published research corpus for flight or serve it from identical read-only mirrors. Model brokers keep separate conversation state per location. The web service, an agent's model session, the spectator feed and old bench endpoints must not become hidden inter-station message buses.

Aurora's container is a reference implementation for indirect access. Choose the flight isolation runtime after testing the expected autonomous workload. Keep the simulator, scenario controls, model credentials, host administration and audit journal outside contestant authority. An agent may rebuild its supervisor and restore its last local checkpoint. The spacecraft continues on its clock while it does so. Commit simulator checkpoints together with their event-journal positions. On infrastructure failure, restore the last consistent state, announce and record the interruption, and resume once. A failed contestant process is an event in the experiment; a host outage is an interruption to it. Exercise both paths under a multiday soak, including resource exhaustion at one station while the other stations keep flying.

## White team once the mission starts

The white team uses two interfaces. As a **participant**, a white-team agent plays a named person or facility, sees only what that role could see, and communicates on an ordinary modeled loop. As **simulation control**, a separate agent can see scenario state and submit bounded external events to the simulator. Identities, histories and logs for the two jobs are separate. A privileged prompt must never become a crew member's answer.

| Interaction | Who owns the outcome |
| --- | --- |
| A contestant requests a physical crew task, such as looking out a particular window or inspecting the docking indicator. | The contestant chooses the task. The engine checks location, visibility, equipment state and elapsed time. A white-team crew actor can describe the evidence returned and ask for clarification through the local crew channel. It cannot infer hidden state or choose an unsolicited maneuver. |
| Network asks a remote station to acquire Eagle. | The station agent receives the request over its ordinary circuit, checks its local readings, operates the modeled station and reports what it acquired. Houston hears that report only when its circuit works. |
| An exercise calls for a station outage, crew delay or equipment fault. | Simulation control submits a pre-authorized cause, time window, scope and duration against a private scenario schedule. The engine applies it and produces the resulting symptoms. Admissible event types and severity bounds are fixed before the run. |
| A team asks “is this a sim problem?” or a white-team actor goes silent. | The ordinary loop can return a factual local observation or time out. An operator can declare an infrastructure interruption through a distinct, recorded administrative channel. The white team cannot silently pause the clock, repair the spacecraft, whisper a diagnosis or change a score. |

Keep a private record of scenario seed, event requests, acceptance, actor observations, replies and times. Disclose interventions at debrief. A second **ground-only** experiment can give all astronaut decisions to white-team crew, using the same station interfaces and scenario. Label that as a separate run class because it answers a different question about the contestants.

## Fixed spacecraft systems and fidelity

| Model | Behaviors the simulator must couple | Evidence or invariant |
| --- | --- | --- |
| Two-vehicle motion, terrain and contact | Independent orbits and attitude, changing mass and inertia, lighting, local slopes, landing gear and docking capture. | Recover event states in declared frames. At stage separation account for both bodies' mass and relative motion. Distinguish first contact, engine cutoff and stable touchdown. |
| Propulsion, control and guidance | LM descent and ascent propulsion, CSM service engine, reaction control, thrust response, limits, pointing, onboard modes, inertial drift, radar acquisition and display workload. | Compare burn and navigation traces under reference inputs. Distinguish terrain height, radar measurement, onboard estimate and ground estimate. |
| Power, thermal and environment | CSM fuel cells and batteries, LM batteries, buses, breakers, loads, cooling, atmosphere, oxygen, water, CO₂ removal, suits and crew workload. | A disconnected load loses power, temperatures respond over time, and a depleted store cannot supply further demand. Trace the resulting effects to specific indications. |
| Configuration and surface operations | Hatches, pressure equalization, docking latches, crew transfer, staging, accessible equipment and surface task durations. | Crew and equipment have a location. Descent-stage equipment stays on the surface. Capture and safe crew transfer have distinct preconditions. |
| Communications, sensing and ground tracking | Voice, telemetry, command and ranging with independent modes, geometry, propagation delay, antenna pointing, station handovers and recorded playback. | Ground can lose fresh data while the cockpit works. Replayed samples retain acquisition times. A lunar occultation interrupts the relevant route. |

Use continuous dynamics for motion and resource flows, discrete events for switches, clocks, failures and topology changes. Declare units, frames, sample rates and event precedence at every boundary. Select time steps by convergence against observables and stability over the full mission, including quiet coasts and discontinuities. Archive the simulator build, scenario, clock policy, event order, external responses and accepted commands. A same-build replay consumes recorded inputs, including model and white-team outputs. Re-running stochastic agents is a new trial.

The first calibration flight uses mission-specific initial conditions and historical inputs where available. Compare powered descent, ascent insertion and relative motion through docking against independent evidence. Record measurement uncertainty, reconstruction assumptions, tolerance and held-out checkpoints before tuning. The first coupled fault case is the antenna event above. Repeat a landing near a decision limit with a smaller time step to expose numerical outcomes masquerading as pilot error. Virtual AGC is a candidate for fixed onboard guidance; benchmark its interfaces beside the engineering model and reserve flight observations for independent checks. [Apollo technical research and calibration targets](apollo-technical-research.md) · [Virtual AGC project](https://www.ibiblio.org/apollo/index.html)

## What the public sees and what qualifies a flight

Show the crew's local instruments, Houston's received telemetry with its age, the relevant decision loop and the team's actual consoles. A viewer should be able to tell who called an abort, what they knew, how long they had and whether the other end heard them. After flight, align instrument readings, commands, code revisions, white-team actions and physical truth on one timeline. Publish crew survival, landing and surface objectives, recovery to Columbia, reserves and procedure violations separately. A safe abort can then stand on its own merits. Retain the actual agent code as part of each run's result.

Before a scored flight, demonstrate five cases on the same build:

1. From the T−12 kit alone, a fresh station can observe a gauge, command a control, restart after the receipt is lost, and show that the control moved exactly once.
2. One contestant-written controller can drive multiple independent axes and switches at flight cadence during a model outage. Conflicting commands, an unpowered actuator and a stale axis each produce their documented behavior.
3. During occultation, the LM keeps operating, Houston loses live observations and a queued ground instruction expires. Acquisition restores only the records and live channels available under the selected configuration.
4. A white-team station failure changes the physical link, the role-playing station agent learns about it locally, and the debrief recovers the complete causal sequence. The fault seed and privileged view stay outside contestant and live audience inputs.
5. Conduct a multiday run with a delayed ascent, an agent redeployment and a controlled host restart. Verify recovery, resource budgets, repeatable event outcomes on replay, and a rendezvous solution driven by Columbia's actual evolving orbit.

The baseline choices proposed here are three contestant astronauts, a lunar-orbit start, permission for in-flight code changes, raw JSON control at each station, and real-time critical phases. Engineering work still needs to establish the flight catalog, timing and numerical budgets, isolation runtime and verified calibration data before any claim of flight fidelity.
