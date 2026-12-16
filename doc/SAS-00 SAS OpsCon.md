# SAS-00 SAS Operational Concept (OpsCon)

| Item | Value |
|---|---|
| Identifier | SAS-00 |
| Version | 0.1 (draft) |
| Date | 2026-12-16 |
| System | SAS — Self-Adapting System |
| Organisation | ASLab — Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM) |
| Implementation | ROS 2 Lyrical Luth packages in this repository, `https://github.com/aslab/sas` |
| Model | SysML v2 model in [`model/sas/`](../model/sas/) (generic SAS) and [`model/myrobot/`](../model/myrobot/), [`model/tank/`](../model/tank/) (demo applications) |
| Derived from | A3Sys OpsCon v3.1 [A3SYS-OPSCON], the operational concept of SAS for the AIRSHIP A-1 craft |
| Conforms to | ISO/IEC/IEEE 29148:2018, Annex A |
| Status | Draft for review |

### Revision history

| Version | Date | Author | Changes |
|---|---|---|---|
| 0.1 | 2026-12-16 | ASLab-UPM | First draft. Generalises the A3Sys OpsCon v3.1 from the AIRSHIP A-1 craft to any ROS 2 system, using the MyRobot and Tank demo applications as worked examples |

### Preface

**Purpose.** This document describes what SAS does, why, and under what authority, from the point of view of the people who use it, operate it, or are affected by it. It describes how SAS is built only where a constraint on the product has been fixed.

**Relation to the A3Sys OpsCon.** SAS was first developed as A3Sys, the self-awareness, anticipation and adaptation layer of the AIRSHIP Wing-In-Ground craft A-1. The A3Sys OpsCon v3.1 [A3SYS-OPSCON] is the operational concept of that application and remains the baseline of the A-1 work in aslab/airship_a3sys. This document is the operational concept of SAS as a **reusable product**, independent of any one supervised system. It keeps the A3Sys identifiers for policies (P-*n*) and constraints (CO-*n*) where their meaning carries over, so that the two documents can be traced to each other. Appendix A lists how the A-1 terms map onto the generic ones.

**Audience.** Engineers who want to apply SAS to a system of their own (*application engineers*); owners and operators of systems supervised by SAS; SAS developers and knowledge engineers; evaluators; reviewers.

**Evolution.** Items marked **TBD** are open and are collected in Appendix B. Later changes are made as new versions of this document, kept under version control with the model and the code.

---

## 1 Scope

### 1.1 Identification

This OpsCon applies to **SAS, the Self-Adapting System**: a supervisory software layer that gives a ROS 2 system explicit knowledge of itself and uses that knowledge at run time to detect, anticipate and respond to degradations, within an authority level set by people. Its core is the SysSelf metacontroller of ASLab-UPM [SYSSELF].

SAS is delivered as a set of ROS 2 packages: the generic packages `sas`, `sas_interfaces`, `sas_console`, `sas_mockups` and `sas_model_tools`, plus one or more **application packages** for each supervised system. This repository contains two demo applications: MyRobot (`demos/myrobot/`) and Tank (`demos/tank/`).

### 1.2 Document overview

This document is intended to:

- explain to the owners and operators of a supervised system what SAS will do, under what authority, and with which limits;
- explain to application engineers what they must provide to apply SAS to a system;
- set out the **authority policy** of SAS (levels, ceilings, adaptation modes and their enforcement) so that it can be reviewed and agreed before SAS acts on any real system.

The rest of the document follows ISO/IEC/IEEE 29148 Annex A:

- Section 3: the current situation.
- Section 4: the reasons for change.
- Section 5: the proposed concept.
- Section 6: operational scenarios.
- Section 7: impacts.
- Section 8: analysis of the proposed system.

### 1.3 System overview

**Purpose.** Autonomous systems built on ROS 2 are assembled from many components: sensors, drivers, estimators, planners and controllers. Any of them can fail, degrade or stop being adequate for the situation. These systems usually handle faults with fixed rules per component, or not at all, and leave the rest to a human operator. SAS gives the system an explicit **self-model**: what components it has, which functions they realise, which requirements those functions must meet, which objectives they serve, and what value those objectives deliver to whom. SAS uses that model at run time for three purposes:

- **Awareness:** continuously assess whether components, functions and objectives are working and meeting their requirements.
- **Anticipation:** foresee degradations and their consequences for the objective before they become failures. Examples: a battery that will not cover the distance to the goal, a temperature that will cross its limit.
- **Adaptation:** find an alternative configuration that preserves as much value as possible, then report, propose or execute it, as far as the authority level in force allows. Examples: another sensor or controller for the same function, a power cycle of a component, or a fallback objective.

**General nature.** SAS is supervisory software. It works at the timescale of the mission or the process (seconds to minutes), never inside a control loop. It acts on the **reconfigurable part** of the supervised system: lifecycle, remapping and parameters of software nodes; power of components that are not safety-critical; and, at the highest level, the objective through a command path. It never commands actuators directly. It never changes the safety functions of the supervised system, such as failsafes, interlocks or hardware cutouts.

**The product.** One set of generic packages, which know nothing about the supervised system, and one application package per system, which holds everything specific to it:

- how its components are observed;
- how its state is evaluated;
- how reconfiguration requests reach it;
- its self-model and catalogue, generated from its SysML model;
- its deployment configurations and mock-ups.

The same code runs in every deployment. A **deployment configuration** decides where SAS runs, how far it may act (the authority ceiling), whether it may build new configurations at run time (the highest adaptation mode) and whether faults may be injected.

**Model-based engineering.** The SysML v2 model is the source of truth. The generic model (`model/sas/`) describes SAS itself. Each application model (`model/<application>/`) describes the supervised system and is the source of the self-model and catalogue that SAS loads at run time (requirement SA-02). The configuration items are generated from the model with `sas_model_tools`, covered by a release manifest, and checked at start-up.

**Sponsor and supplier.** SAS was developed by ASLab-UPM within the AIRSHIP project (Horizon Europe GA 101096487, tasks T7.2 and T7.3). It is released under the BSD-3-Clause licence.

```mermaid
flowchart LR
    subgraph People
        OP["SAS operator<br/>(SAS Control Console)"]
        SUP["Supervisor / crew<br/>(receives advisories)"]
        HC["Human in direct control"]
    end
    subgraph SAS["SAS (generic core + application)"]
        OBS[Observers] --> MC[Metacontroller]
        ANT[Anticipator] --> MC
        SM[(Self-model<br/>+ catalogue)] --- MC
        AM[Authority manager] -.level.-> EP
        MC --> EP["Effect points<br/>(each one guarded)"]
    end
    subgraph SoI["Supervised system (ROS 2)"]
        COMP["Components:<br/>sensors, estimators,<br/>planners, controllers"]
        RECONF["Reconfigurable part:<br/>lifecycle, parameters,<br/>power, objective"]
        SAFE["Safety functions<br/>(failsafes, interlocks, cutouts)"]
    end
    COMP -- diagnostics, data --> OBS
    EP -- "L2 advisories" --> SUP
    EP -- "L3–L5 reconfiguration" --> RECONF
    OP <--> AM
    OP <--> EP
    HC --> SoI
    SAFE -. "never touched by SAS" .- SAS
```

*Figure 1 — SAS operational context. Every output of SAS passes an authority guard. SAS never touches the safety functions of the supervised system, and never stands between the human in direct control and the system.*

---

## 2 Referenced documents

| Tag | Document |
|---|---|
| [A3SYS-OPSCON] | A3Sys — AIRSHIP Awareness, Anticipation and Adaptation System — OpsCon v3.1, 2026-12-14. aslab/airship_a3sys, `doc/OpsCon/A3Sys_OpsCon_v3.md` |
| [A3SYS-09] | A3Sys 09 — Applying A3Sys (how to write an application). aslab/airship_a3sys, `doc/A3Sys_09_Applying_A3Sys.md` |
| [A3SYS-11] | A3Sys 11 — The MyRobot Example: How to Run and Use It. aslab/airship_a3sys, `doc/A3Sys_11_MyRobot_Example.md` |
| [SYSSELF] | SysSelf metacontroller, ASLab-UPM. `https://github.com/aslab/sys_self_mc` |
| [SAS-01] | [SAS-01 Folder Structure](SAS-01%20Folder%20Structure.md) |
| [SAS-02] | [SAS-02 Packages](SAS-02%20Packages.md): packages, build, test, application interface |
| [MODEL] | SAS SysML v2 model, [`model/README.md`](../model/README.md) |
| [MYROBOT] | MyRobot demo application, [`demos/myrobot/README.md`](../demos/myrobot/README.md) |
| [TANK] | Tank demo application, [`demos/tank/README.md`](../demos/tank/README.md) |
| [29148] | ISO/IEC/IEEE 29148:2018, Systems and software engineering — Life cycle processes — Requirements engineering |
| [42010] | ISO/IEC/IEEE 42010:2022, Software, systems and enterprise — Architecture description |
| [SAE-J3016] | SAE J3016, Taxonomy and definitions for terms related to driving automation systems |
| [SV78] | T. B. Sheridan and W. L. Verplank, *Human and Computer Control of Undersea Teleoperators*, MIT, 1978 |
| [HW05] | E. Hollnagel and D. D. Woods, *Joint Cognitive Systems: Foundations of Cognitive Systems Engineering*, CRC Press, 2005 |

---

## 3 Current situation

### 3.1 Background, objectives and scope

Many ROS 2 systems already have some redundancy. A robot may have both a LiDAR and a depth camera that can feed its navigation. A process may have more than one controller able to drive an actuator. A component may recover if its power is cycled. What these systems usually lack is not the alternatives but the knowledge of **when** to use them, **why**, and **who** may decide.

### 3.2 Operational policies and constraints

Fault handling in such systems is typically decided at design time and built into the components. People hold all authority over reconfiguration and the objective. Safety rests on functions inside the supervised system, such as failsafes, watchdogs, interlocks and hardware cutouts, and on the human in direct control.

### 3.3 Description of the current situation

Current practice combines four mechanisms:

- **Component-level health reporting.** Nodes publish `diagnostic_msgs` statuses, or nothing. A healthy status says the node is alive, not that its output is right. A LiDAR driver that publishes scans of zeros is alive and reports OK.
- **Hard-coded fault handling.** Watchdogs, lifecycle restarts, behaviour-tree recovery branches and failsafes handle the faults their designers foresaw, each in its own place, with no shared view of what the system is trying to achieve.
- **Operator judgement.** Everything else falls to an operator, who must notice the problem, diagnose it, know which alternatives exist, and act, often under time pressure.
- **Post-hoc analysis.** Logs are analysed after a run, by hand.

### 3.4 Modes of operation of the current situation

The supervised system runs in its own operating modes (for MyRobot, navigating, parked and arrived; for Tank, heat-up, regulating and safe hold). No layer above it reasons about whether its current configuration is still adequate for its objective.

### 3.5 User classes and other involved personnel

The system owner decides how the system is operated. An operator or crew supervises it. A human in direct control (a pilot, a driver, a process operator) can take over. Developers build and maintain the components.

### 3.6 Support environment

Each component is developed, tested and maintained by its owner. Simulation and mock-ups are used to different degrees.

---

## 4 Justification for and nature of changes

### 4.1 Justification for changes

- **Failures that look healthy are not detected.** A component that is alive but wrong, such as a LiDAR publishing zeros or a controller whose output is stuck, passes every component-level check. It can be detected only from its data or from its effect on a function's requirement.
- **Faults are not related to objectives.** Component-level rules do not know which objective a fault threatens, nor what is lost by each response.
- **Existing redundancy is under-used.** Alternatives that exist in the system go unused, because no part of the system knows when they apply.
- **Anticipation is missing.** Shortfalls that could be predicted, such as energy against the remaining distance or temperature against its limit, are found only when they happen.
- **Authority is all or nothing.** Either a fault-handling rule always acts, or a human must. Nothing lets the degree of automation be set per deployment and changed during operation, under control.
- **Explanations are missing.** When an automatic response fires, the operator rarely learns what was detected, what was considered, and what the response gains or costs.

### 4.2 Description of desired changes

- An explicit, machine-readable **self-model** of the supervised system, derived from its engineering model.
- **Observation** of components and functions against requirements, including detection from data and from effects.
- **Anticipation** of shortfalls against thresholds.
- **Selection of alternatives** by expected value: VERIFIED configurations from a catalogue and, where allowed, NOT-VERIFIED configurations assembled at run time.
- **Graded authority** (L0–L5), bounded by a ceiling per deployment, set by people, and **enforced at every point** where SAS can produce an effect.
- An independent **console** in which the authority level is always visible.
- **Logging and deterministic replay** of every assessment and decision.
- A **mock-up deployment** on a laptop, in which all of this can be developed and tested with fault injection.

### 4.3 Priorities among changes

1. Safety of the supervised system is never reduced, whatever the authority level (P-2, P-4, CO-01, CO-03).
2. Authority is bounded, enforced everywhere and visible (P-1, P-8, P-9, P-10).
3. Awareness: correct, explainable assessment.
4. Adaptation from the VERIFIED catalogue.
5. Anticipation.
6. Adaptation with run-time assemblies (DYNAMIC mode).
7. Run-time verification of assemblies (future work).

### 4.4 Changes considered but not included

- **SAS inside control loops.** SAS works at mission timescale and leaves fast fault handling to the supervised system's own safety functions.
- **SAS changing safety functions.** Failsafes, interlocks and cutouts stay outside SAS's reach (CO-03).
- **Learning the self-model from data.** The self-model is engineered, from the SysML model. Learning it is research, not part of this concept.
- **A single fixed authority.** Rejected in favour of levels with a ceiling per deployment.

### 4.5 Assumptions and constraints

**Assumptions.**

- AS-02 The components of the supervised system publish health and performance diagnostics (`diagnostic_msgs` or equivalent). Where they do not, the application derives them from existing topics. MyRobot reads the LiDAR scan and the battery state directly.
- AS-05 Alternative configurations exist for at least some functions of the supervised system: another sensor, estimator or controller, a power cycle, or a fallback objective. Where no alternative exists, SAS can still be aware, anticipate and advise.
- AS-06 One self-model can combine the SAS metamodel (missions, objectives, functions, function designs, requirements, components) with the SysSelf value layer (values, stakeholders).
- AS-07 Third-party open-source software used by SAS may be written in any language and may contain compiled code. For example, the Pellet and HermiT reasoners run on the Java virtual machine.
- AS-08 A commodity Linux laptop is enough to run SAS-M.
- AS-09 The reconfigurable part of the supervised system exposes, or can be given, services through which SAS's requests arrive: lifecycle transitions, parameter sets, load switching, objective changes. The receivers refuse requests stamped below the level they require.

**Constraints.**

- CO-01 SAS has no direct path to actuators. It may affect the motion or the process only at L5, through a command path of the supervised system, and only where that path exists and the ceiling permits.
- CO-02 SAS runs on ROS 2 (Lyrical Luth in this repository) and interacts with the supervised system only through defined ROS 2 interfaces and logs. An application that needs no ROS at run time, such as Tank, uses the same core in one process.
- CO-03 SAS shall not modify the safety functions of the supervised system, or their software or parameters.
- CO-06 What SAS shows to the people supervising the system must not degrade their awareness of the situation or add workload that interferes with their task.
- CO-07 SAS is developed independently of the systems it supervises: its own repository, versioning, releases, tests and verification records. No supervised system shall depend on SAS to operate, and SAS depends on it only through its published interfaces.
- CO-08 SAS uses only open-source third-party software.
- CO-09 New SAS code is written in Python unless an interface, a platform or a reused tool requires another language. Existing open-source tools are reused whatever their language.
- CO-10 SAS-M runs on one Linux laptop with no external elements: no network, no external hardware, no simulator.
- CO-11 The SAS Control Console is independent of the supervised system's own operator interfaces. SAS keeps operating, within its fail-low rules, if the console is closed or lost. Everything the console does to test SAS is also available without it, from scenario files and the command line.
- CO-12 Fault injection is never available in a deployment over the system in operation (DEPLOY_SOI).

---

## 5 Concepts for the proposed system

### 5.1 Background, objectives and scope

SAS is an instance of the SysSelf metacontroller packaged so that it can be applied to any ROS 2 system. Its mission is to make the supervised system *aware of itself in relation to its objective*. That means knowing:

- what it is made of;
- what it can currently do;
- what it is trying to achieve, and for whom;
- how that is likely to change.

It then adapts its own configuration to keep delivering that value.

Objectives:

- O-1 Provide a continuously updated, explainable assessment of the supervised system in terms of components, functions, requirements, objectives and value.
- O-2 Anticipate degradations early enough to act at mission timescale.
- O-3 Select alternative configurations that preserve value, and report the expected change of value.
- O-4 Do so without reducing the safety of the supervised system, at any authority level.
- O-5 Make all of this applicable to a new system by modelling, not by changing the generic code.
- O-6 Make all of this testable on a laptop, with fault injection, before it touches a real system.

Strategy:

- model-based reasoning over an explicit ontology derived from the engineering model;
- search for alternatives across components, functions and objectives;
- a graded authority policy, enforced at every effect point;
- a mock-up deployment in which every level, scenario and fault can be exercised.

### 5.2 Operational policies and constraints

The policies keep the numbering of the A3Sys OpsCon v3.1.

- **P-1 Authority follows configuration and operator.** Each deployment configuration sets an **authority ceiling**. Within the ceiling, the SAS operator sets the current level. SAS never raises its own level and never exceeds the ceiling. The owner of the supervised system decides the ceiling for operation on the real system.
- **P-2 Human authority is never reduced.** SAS never overrides, delays or masks a command of the human in direct control, a stop or abort call, or a safety function of the supervised system.
- **P-3 VERIFIED and NOT-VERIFIED configurations.** SAS selects among VERIFIED configurations (the catalogue of the release). In DYNAMIC mode only (P-11), it may also select NOT-VERIFIED configurations that it assembles at run time from the self-model. Every configuration carries its label. A NOT-VERIFIED configuration must satisfy all the hard constraints before it can be selected:
  - it is within the level and the ceiling;
  - it makes no change to safety functions;
  - the safety functions stay operable;
  - human authority is kept;
  - the supervisors' situational awareness is kept;
  - its dependencies are complete.

  When two configurations offer equal value, the VERIFIED one is preferred.
- **P-4 Fail silent.** If SAS fails, hangs, or its reasoner reports an inconsistency, it does four things:
  - it stops issuing adaptations;
  - it falls to STATIC mode;
  - it raises a status flag;
  - it leaves the supervised system in the configuration in use, reporting that configuration's label.
- **P-5 Everything logged.** SAS logs the following, each with the level and mode in force and a time-stamp:
  - every assessment;
  - every decision, whether executed or not, with its reason and value change;
  - every configuration label;
  - every level change and every mode change.

  Every injected fault is logged as ground truth. The run-time ontology of dynamic assemblies is saved with the run.
- **P-6 Configuration freeze.** The SAS code, the self-model, the catalogue and the deployment configurations are not changed during operation. They are configuration items covered by a release manifest and checked at start-up. Where the deployment configuration requires it (`raise_only_when_at_rest`), the level is raised only while the supervised system is at rest. It may be lowered at any time.
- **P-7 No unsolvable silence.** When no alternative is found, SAS says so explicitly and waits for human input, or applies the fallback objective where the level permits.
- **P-8 Pervasive enforcement.** The authority level is enforced everywhere SAS can produce an effect outside itself, not only in its decision logic (§5.3.1). When the level is unknown, stale or inconsistent, every effect point counts it as L1. The same applies to the adaptation mode (P-11) and to fault injection (CO-12).
- **P-9 Raise by a human, lower by anyone.**
  - Raising the level requires an explicit, confirmed action of the SAS operator at the console.
  - Anyone may ask to lower the level, from the console or through the lower-request topic.
  - The level is lowered automatically on an internal fault, on loss of the console (to the console-loss level of the deployment configuration) and on any enforcement violation.
- **P-10 Authority level always visible.** The current level, the ceiling and the adaptation mode are shown permanently in the console, carried in every summary SAS sends out, and published on the authority topic.
- **P-11 Adaptation mode.** SAS works in one of two adaptation modes, independent of the authority level. In **STATIC** mode it uses only VERIFIED configurations. In **DYNAMIC** mode it may also use NOT-VERIFIED configurations, within the hard constraints of P-3 and as Table 5 allows. The deployment configuration sets the highest mode allowed, and the SAS operator selects the mode within it. SAS falls to STATIC on any fault.

### 5.3 Description of the proposed system

**a) Operational environment.** The environment of the supervised system when SAS runs over the real system; a simulation when it runs over a simulator (MyRobot in Gazebo, on a Pioneer 2-AT in a mine gallery); a scripted world when it runs over mock-ups.

**b) Major elements.**

- **Self-model.** An ontology of the supervised system built on the SAS metamodel: Mission → Objective (with fallback objectives) ← Function ← FunctionDesign → Component, with FunctionRequirements and metrics bound to them, extended where adopted with the SysSelf value layer (values and stakeholders). It has two parts. The read-only **release ontology** holds the application model and the VERIFIED catalogue. The **run-time ontology** imports it and holds the dynamic assemblies of DYNAMIC mode. SAS builds the release ontology at start-up and checks it for consistency with an OWL reasoner (Pellet or HermiT).
- **Catalogue.** The VERIFIED adaptations of the application. Each adaptation has a target, a required level and preconditions. Examples: `switch_controller` and `enter_safe_hold` in Tank; the switch of navigation to the camera, the LiDAR power cycle and the change to the safe waypoint in MyRobot.
- **Application.** The system-specific code, loaded by name from the deployment configuration. It turns raw inputs into observations of the self-model, evaluates derived metrics and anticipations, and names the effectors through which requests reach the system. It is the only place where knowledge of the supervised system is coded rather than modelled.
- **Observers.** They turn diagnostics and application inputs into component availability and metric values, and check them against the function requirements.
- **Anticipator.** It projects metrics against thresholds and gives predicted statuses to the metacontroller. Examples: battery range against the distance to the goal, temperature against its limit.
- **Metacontroller.** It runs the guarded MAPE-K cycle: update the self-model, infer the situation, check requirements, search alternatives, decide according to level and mode, and propagate value changes.
- **Configuration generator.** In DYNAMIC mode, when the catalogue offers no effective VERIFIED alternative, it builds candidate assemblies within a time budget and a maximum number of candidates. The built-in generator substitutes a missing component with an available one that realises the same function. Other generators (constraint solving, search) can be connected through the same interface; they are future work.
- **Hard-constraint check and configuration verifier.** Every candidate is checked against the hard constraints of P-3; a missing input counts as violated. An optional verifier then returns PASSED, FAILED or INCONCLUSIVE within its time budget; a time-out counts as INCONCLUSIVE. FAILED candidates are discarded. The verdict is evidence and never changes the label. Only a mock verifier exists today; real verifiers are future work (TBD-03).
- **Authority manager.** It holds the single current level and the ceiling, applies the raise and lower rules, and publishes the level with a heartbeat on `/sas/authority`.
- **Effect points.** These are the only parts of SAS that act outside it, each behind its own guard:
  - the logger;
  - the console gateway;
  - the advisory reporter;
  - the reconfiguration executor (shadow and active stack);
  - the hardware reconfigurator (load switching);
  - the objective and mission client (command path).
- **SAS Control Console** (§5.3.2).
- **Fault injector.** It injects faults into mock-ups and simulations, and internal faults into SAS. It is a separate element, outside the metacontroller: SAS sees only the effects of a fault, as it would of a real one. It is available only where the deployment configuration enables it, and never on DEPLOY_SOI (CO-12).
- **Mock-ups.** Software stand-ins for the supervised system with the same interfaces. The generic harness is in `sas_mockups`; the application's mock-ups are in its own package (`sas_myrobot_mockups`, the `TankWorld` of `sas_tank`).

```mermaid
flowchart LR
    O["Observe<br/>(observers, application)"] --> A["Assess<br/>(self-model, requirements)"]
    A --> P["Anticipate<br/>(thresholds, projections)"]
    P --> S["Search alternatives<br/>(VERIFIED catalogue)"]
    S -- "none effective,<br/>DYNAMIC mode" --> G["Generate assemblies"]
    G --> H["Hard constraints<br/>(P-3)"]
    H --> V["Verifier<br/>(optional)"]
    V --> D
    S --> D["Decide<br/>(level, mode, value)"]
    D --> E["Effect points<br/>(guarded)"]
    E --> L[("Log")]
    D -- "above the level" --> W["would-have,<br/>logged"]
```

*Figure 2 — The SAS awareness, anticipation and adaptation cycle. The path through the generator, hard constraints and verifier is taken only in DYNAMIC mode.*

#### 5.3.1 Pervasive enforcement of the authority level

The authority level is not a setting of one component that the others trust. It is a constraint that every part of SAS able to produce an effect outside SAS checks for itself, at the moment of acting:

1. **Ceiling in the deployment configuration.** The deployment configuration fixes the ceiling, the highest adaptation mode, the console-loss level and whether fault injection is available. It is a configuration item: SAS refuses to start if it is missing or altered.
2. **One authoritative level.** The authority manager holds the current level (at most the ceiling) and publishes it with a heartbeat. No other part may change it.
3. **Admissible decisions.** The metacontroller plans only with actions admissible at the current level. Actions above the level are still evaluated and logged, as *would-have* decisions.
4. **A guard at every effect point.** Each effect point runs as its own ROS node with its own view of the level. Immediately before acting, it checks that view against the level its action requires, and refuses and logs the action if the check fails or the view is stale. It also checks the label of the configuration against the adaptation mode (Table 5).
5. **Interfaces follow the level.** Interfaces of a level above the current one are inactive. They are activated before a raise is announced, and deactivated before a lower is announced.
6. **Level stamped on outputs.** Every output message and log record carries the level in force when it was produced. Receivers in the supervised system refuse requests stamped below the level they require (AS-09).
7. **Fail low.** A stale or inconsistent level, an enforcement violation or an internal fault lowers the level, to L1 or Fault (P-4). Nothing raises it except the operator (P-9).
8. **Visible.** The level, the ceiling and the mode are on the console, in every summary, on the authority topic and in every log record (P-10).
9. **Verified.** Tests show that each effect point produces no effect above the current level. The mock-up scenarios exercise every level and transition, including attempts to act above the level.

*Table 1 — Effect points and the lowest level that permits their effect*

| Effect point | Effect | Lowest level |
|---|---|---|
| Deployment configuration | Sets the ceiling | — (static) |
| Authority manager | Changes the current level | — (raise by the operator only; lower by anyone or automatically) |
| Metacontroller | Queues an adaptation for execution | The adaptation's level; otherwise logged as would-have |
| Logger | Records SAS state | L0 (replay), L1 (live) |
| Console gateway | Shows SAS state at the console | L1 |
| Advisory reporter | Informs the people supervising the system | L2 |
| Reconfiguration executor, shadow stack | Reconfigures a stack whose outputs reach nothing | L3 |
| Reconfiguration executor, active stack | Reconfigures the active stack | L4 with confirmation or pre-approval; L5 automatic |
| Hardware reconfigurator | Switches power of components that are not safety-critical | L4 with confirmation; L5 automatic |
| Objective and mission client | Changes the objective through the command path | L5 |
| Fault injector | Injects faults into mock-ups, simulation or SAS internals | Not an effect on the supervised system; only where enabled; never on DEPLOY_SOI |

#### 5.3.2 SAS Control Console

The SAS Control Console (`sas_console`) is an independent Tk application that connects to SAS through ROS 2. Tank and MyRobot also have terminal consoles (Textual) that run the mock-up and the SAS core in one process, without ROS.

- **Banner.** Always visible, whatever view is open. It shows:
  - the current level (number and name), colour-coded;
  - the ceiling;
  - the adaptation mode and the highest mode;
  - the deployment;
  - a conspicuous "fault injection enabled" indicator when fault injection is enabled.

  The banner indicates Fault and a stale link to SAS distinctly. Every level or mode change must be acknowledged.
- **Situation:** assessments and anticipations.
- **Subsystems:** components and hosts, with their status as SAS believes it, and the functions they support.
- **Configurations:** the design in use for each function, with its label; the alternatives SAS considers feasible, with their value; the hard constraints and the verifier's verdict.
- **Decisions:** pending, executed and would-have adaptations, with their reasons and value changes, and L4 adaptations waiting for confirmation.
- **Controls:**
  - raise the level within the ceiling, with confirmation;
  - lower the level in one action;
  - select the adaptation mode;
  - pre-approve VERIFIED adaptations for L4;
  - confirm or reject L4 adaptations;
  - start a replay;
  - check readiness.
- **Scenarios.** Where fault injection is enabled: select scenarios and inject faults.
- **Independence.** SAS does not need the console to run. If the console is lost, SAS lowers the level to the console-loss level and pending confirmations expire.

#### 5.3.3 Interfaces

*Table 2 — Interfaces of SAS*

| Interface | Direction | Content |
|---|---|---|
| `/diagnostics` | in | One status per component, named as in the self-model, with its metrics |
| Application inputs | in | Topics read by the application's ROS adapter (MyRobot: `sensor_msgs/LaserScan`, `sensor_msgs/BatteryState`) |
| `/sas/in/mission`, `/sas/in/stack_configuration`, `/sas/in/host_status` | in | Objective and phase; design in use per function; hosts and their nodes |
| `/sas/authority` | out | Level, ceiling, mode, heartbeat |
| `/sas/status`, console topics | out | Log records; situation and decisions for the console |
| `/sas/advisory` | out | Advisories to the people supervising the system (L2) |
| `/sas/{set_level, set_mode, confirm, pre_approve, readiness, start_replay, inject_fault}` | in (services) | Console and operator controls |
| `/sas/lower_request` | in | Lower requests from anyone (P-9) |
| `/sas/validate_trajectory` | in/out (service) | Feasibility of a proposed trajectory or mission, evaluated by the application |
| Effectors (names set in the deployment configuration) | out (service clients) | Reconfiguration of the shadow and active stacks, node migration, load switching, command path. MyRobot: `/nav2/sas_reconfigure`, `/nav2_shadow/sas_reconfigure`, `/pdu/switch_load`, `/mission/sas_command` |
| Fault injection | out | Faults into mock-ups, simulation and SAS internals; ground-truth log. Only where enabled |
| Recorded logs | in | JSONL logs replayed at L0 |

**c) Capabilities.**

- Instantiation of the self-model and a consistency check with an OWL reasoner.
- Status and performance monitoring of components and functions, including detection from data and from effects.
- Anticipation against thresholds; trajectory and mission validation.
- Search for alternatives among VERIFIED configurations and dynamic assemblies.
- Hard-constraint checking and, where present, verification.
- Decision under the authority policy and the adaptation mode, with pervasive enforcement.
- Explanation of the value impact of each decision.
- The operator console.
- Fault injection with ground-truth logging.
- Logging and deterministic replay.

**d) Inputs and outputs, from the user's point of view.**

- *Inputs:* what the parts of the supervised system report about themselves, the objective, and the operator's choice of level and mode.
- *Outputs:* what is wrong or about to go wrong; what it means for the objective and for whom; what SAS did or would have done, at which level; and what value is gained or lost.

**e) Cost of operations.** The effort of modelling each supervised system (Section 6, SC-15), and the compute SAS uses beside the supervised system. SAS-M needs only a laptop.

**f) Operational risk factors.**

| Risk | Mitigation |
|---|---|
| A wrong diagnosis leads to an unnecessary reconfiguration | Would-have decisions at L1, advice at L2 and the shadow stack at L3, to gain confidence before acting at L4–L5 |
| The authority level is higher than intended | The ceiling, pervasive enforcement and visibility |
| A NOT-VERIFIED configuration behaves worse than predicted | The hard constraints, Table 5, the shadow stack, and the verifier where present |
| Generation, verification or reasoning is too slow for the situation | Time budgets, with a time-out treated as INCONCLUSIVE; mission-timescale operation only |
| The self-model is out of date with the as-built system | Generation from the SysML model, release manifests, the readiness check at start-up |
| Advisories add workload for the people supervising the system | Advisories only at L2 and above, and only through the channels the owner approves (CO-06) |
| Fault injection is left enabled | CO-12, the deployment configuration and the console indicator |

**g) Performance characteristics (targets, to be set per application).**

- Detection-to-decision latency compatible with mission-timescale decisions, of the order of a second. In Tank, LQR takes over one second after an MPC exception (scenario T2).
- Lowering of the level effective well within the decision latency.
- No measurable effect on the timing of the supervised system.
- Deterministic replay of decisions from logs.
- Mock-up scenarios repeatable from a seed.
- Detection latency, false alarms and missed faults measurable against the injected ground truth.

**h) Quality attributes.**

- Explainability: every decision can be traced to model facts.
- Isolation from the supervised system's safety functions.
- Enforceability and visibility of authority.
- Modifiability: new components are added by modelling, not coding.
- Portability across deployments with the same code.
- Reusability across supervised systems.
- Openness: open-source dependencies only.

**i) Safety, security, integrity, continuity.** SAS is not a safety function. Safety is preserved by:

- isolation (P-2, P-4, CO-01, CO-03);
- the ceiling and its pervasive enforcement (P-1, P-8);
- the hard constraints and Table 5 for NOT-VERIFIED configurations;
- deployment configurations for the system in operation that are STATIC and have no fault injection.

The self-model, the catalogue and the deployment configurations are integrity-protected configuration items: SAS refuses to start if any of them is missing or altered. SAS must not open network paths beyond those the owner approves.

### 5.4 Modes of operation

**Deployments.** The same code is deployed in several kinds of deployment. Each deployment is a configuration that selects:

- the application;
- the effectors;
- the ceiling;
- the console-loss level;
- the highest adaptation mode;
- whether the level may be raised only at rest;
- whether fault injection is allowed.

*Table 3 — Deployment kinds*

| Kind | SAS runs over | Main use | Ceiling (default) | Highest mode | Fault injection | Examples in this repository |
|---|---|---|---|---|---|---|
| DEPLOY_M (SAS-M) | Software mock-ups of the supervised system, on one laptop | Development, continuous integration, scenarios at every level, demonstrations | L5 | DYNAMIC or STATIC | Yes | `myrobot_m` (L5, DYNAMIC); `tank_m` (L5, STATIC). MyRobot in Gazebo also runs with `myrobot_m` |
| DEPLOY_SIL | A simulation of the system's software and environment | Closed-loop tests with a moving simulated system | L5 | DYNAMIC | Yes | None packaged. The A-1 SIL bench is in aslab/airship_a3sys |
| DEPLOY_HIL | The system's hardware on a test rig | Verification before deployment | L5 | DYNAMIC | Yes | None |
| DEPLOY_SOI | The real system in operation | Operation | L2 until a higher level is justified | STATIC | Never (CO-12) | `myrobot_soi` and `tank_soi` (L2, STATIC, console-loss level L1, raise only at rest) |

**Authority levels.** SAS has its own authority levels, independent of the supervised system's operating modes. Each level answers two separate questions:

- **What does SAS act on?** Nothing live (L0); nothing outside SAS (L1); people, through information (L2); a shadow stack (L3); the active stack and components that are not safety-critical (L4); and also the objective, through the command path (L5).
- **Who decides each adaptation?** SAS alone, or the SAS operator by confirming it.

The levels are ordered by **reach**: how close the effect of an action can get to the behaviour of the supervised system. They are not ordered by how independently SAS decides. Each level permits everything the level below permits, and more. This is why L3 sits below L4 even though SAS decides alone at L3 and needs confirmation at L4: at L3 its actions reach nothing that matters, while at L4 they reach the active stack. Autonomous decision combined with real effect comes only at L5.

**Shadow stack.** A second instance of the reconfigurable software (MyRobot: a second Nav2) runs in parallel on the same live inputs. Its outputs are logged and compared with those of the active stack, but they are connected to nothing that drives the system. L3 shows, on live data and without consequence, whether an adaptation works before a human allows it on the active stack. Where an application has no shadow stack (Tank has no shadow controller bank), L3 behaves as L2.

*Table 4 — Authority levels*

| Level | Name | Acts on | Who decides | SAS does | SAS does not |
|---|---|---|---|---|---|
| L0 | Offline / replay | Recorded logs | — | Reproduces assessments and decisions from logs | Touch any live system |
| L1 | Monitoring | Nothing outside SAS | — | Live assessment, anticipation and search; logs would-have decisions | Execute anything, or advise anyone |
| L2 | Advisory | People, through information | People decide whether to act | L1, plus advisories to the console and the supervisors | Execute adaptations |
| L3 | Shadow adaptation | The shadow stack | SAS, because no effect reaches the system | L2, plus adaptations on the shadow stack, and reports of how the shadow stack then performs | Change the active stack, hardware or objective |
| L4 | Supervised adaptation | The active stack and components that are not safety-critical | The SAS operator, case by case or by pre-approving named VERIFIED adaptations for the run | L3, plus confirmed or pre-approved adaptations, and power switching | Act without confirmation or pre-approval; change the objective |
| L5 | Autonomous adaptation | Also the objective, through the command path | SAS; the operator can lower the level at any time | L4 without confirmation, plus objective-level adaptations (fallback objective, safe waypoint, safe hold) | Command actuators directly (CO-01); change safety functions (CO-03); act outside the self-model or the hard constraints |

The same fault gives different outcomes at different levels. In Tank, when the MPC controller raises exceptions:

- at L1, the switch to LQR is logged as would-have;
- at L2 and L3, it is advised;
- at L4, it waits for confirmation, or is executed at once if pre-approved;
- at L5, it is executed one second after the fault.

*Table 5 — Adaptation modes, configuration labels and authority levels*

| Level | STATIC mode | DYNAMIC mode |
|---|---|---|
| L0–L2 | VERIFIED only | NOT-VERIFIED assemblies may also be assessed, logged and advised, marked as such |
| L3 | VERIFIED only | NOT-VERIFIED assemblies may run on the shadow stack |
| L4 | VERIFIED only | NOT-VERIFIED only with case-by-case confirmation, never pre-approved |
| L5 | VERIFIED only | NOT-VERIFIED automatically on DEPLOY_M and DEPLOY_SIL only; advised elsewhere |

In every mode, the hard constraints of P-3 apply, and the VERIFIED configuration is preferred when value is equal.

**Relation to other scales.** The levels classify how far a metacontroller may go in reconfiguring the system, not how autonomous the system is. Compared with SAE J3016 [SAE-J3016]:

- L1 and L2 correspond to level 0;
- L4 corresponds to levels 1–2, with supervision by confirmation of discrete adaptations;
- L5 corresponds to levels 3–4, inside the self-model and the hard constraints;
- nothing corresponds to level 5.

In the terms of Sheridan and Verplank [SV78], L2 is "computer suggests", L4 is "computer executes if the human approves" (management by exception with pre-approval), and L5 is "computer executes and then informs". In the terms of cognitive systems engineering [HW05], the levels distribute functions within the joint system formed by SAS and the people who supervise it. The console and the explanations exist so that the people keep their understanding of the situation and their control of it.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> L1: start (live)
    [*] --> L0: start (replay)
    L1 --> L2: raise (operator, confirmed, ≤ ceiling)
    L2 --> L3: raise
    L3 --> L4: raise
    L4 --> L5: raise
    L5 --> L4: lower (anyone)
    L4 --> L3: lower
    L3 --> L2: lower
    L2 --> L1: lower
    L5 --> L1: violation, stale level
    L4 --> L1: violation, stale level
    L3 --> L1: violation, stale level
    L2 --> L1: violation, stale level
    L1 --> Fault: internal fault
    L5 --> Fault: internal fault
    Fault --> [*]: restart
```

*Figure 3 — Authority levels and transitions. Raises come only from the operator and only up to the ceiling. The level is never lowered below L1 while live. Loss of the console lowers the level to the console-loss level of the deployment. In Fault, every effector is off until restart (P-4).*

**Lifecycle of a run.** SAS goes through four stages:

1. **Start-up.** Load and integrity-check the deployment configuration and its configuration items; build and check the self-model; start at L1 (or at L0 for a replay).
2. **Readiness.** Report the readiness of the supervised system against its objective.
3. **Operation.** Run the cycle at the level and mode in force.
4. **Shutdown.** Close and save the log and the run-time ontology.

### 5.5 User classes and other involved personnel

*Table 6 — User classes*

| User class | Interaction with SAS | Needs |
|---|---|---|
| System owner | Decides whether SAS is deployed on the real system and with which ceiling and highest mode; receives readiness reports | Assurance that the ceiling is enforced; evidence from mock-ups and simulation |
| SAS operator | Uses the console: sets the level within the ceiling and the mode within the highest mode, confirms L4 adaptations, pre-approves adaptations, lowers the level on request | A live view of the level, the self-model state, decisions and reasons |
| Supervisor or crew | Receives advisories at L2 and above; may ask for the level to be lowered | Concise, actionable information that does not add workload (CO-06) |
| Human in direct control | Receives nothing from SAS directly. SAS never overrides, delays or masks their commands (P-2) | Not to be distracted; manual reversion unaffected |
| Application engineer | Models the supervised system in SysML, writes the application class and adapter, generates the configuration items, builds the mock-ups and scenarios | The SAS metamodel, the model tools, the generic harness, the demo applications as templates |
| Component developer | Publishes diagnostics; provides the reconfiguration services; reviews the model of their component | A clear interface contract (AS-02, AS-09) |
| SAS developer and knowledge engineer | Develops the generic packages and the metamodel; tests them on SAS-M with fault injection | Offline, repeatable, all-level tests |
| Evaluator | Replays logs at L0; compares SAS decisions with outcomes and with the injected ground truth | Deterministic replay; ground-truth fault log |
| Release manager | Keeps the self-model, catalogue and deployment configurations consistent with the as-built system; regenerates manifests | Generation from the model, drift tests, release manifests |

**Interactions.** The SAS operator relays findings to the supervisors through the channels the owner has approved, never directly to the human in direct control unless the owner decides otherwise. Anyone may ask for SAS to be lowered or disabled, and the operator does it at once. Findings are reviewed after each run from the logs.

### 5.6 Support environment

The SAS packages are developed, versioned, tested and released in their own repository, independently of the systems they supervise (CO-07). The repository follows ROS 2 conventions [SAS-01]: it is cloned into a colcon workspace and built from there. The SysML model sits at the top of the repository, next to the code it generates.

- **Container image.** `docker/Containerfile` builds every dependency and runs the full test suite (`sas-test`): colcon tests, headless scenario regressions with the Pellet reasoner, release-manifest verification and a licence audit (CO-08).
- **Without ROS.** The core and the demo applications are plain Python, so their tests and regressions also run without ROS, on Linux or macOS [SAS-02].

Support is provided by ASLab-UPM.

---

## 6 Operational scenarios

Each scenario is generic and names the demo scenarios that realise it, so that it can be run and checked:

- MyRobot: R1–R4 (`sas_myrobot_ci`);
- Tank: T1–T9 (`sas_tank_ci`).

The column *A3Sys* gives the corresponding scenario of the A3Sys OpsCon. Every scenario runs on SAS-M.

*Table 7 — Scenarios*

| Id | Scenario | Levels | Demo realisation | A3Sys |
|---|---|---|---|---|
| SC-01 | Readiness at start-up | L1 | Start-up of every run; readiness service | S1 |
| SC-02 | Nominal operation | L1 | R1; T1, T9 | S2 |
| SC-03 | A component fails; a VERIFIED alternative exists | L1–L5 | T2, T2p, T3, T3d | S3, S17 |
| SC-04 | A component is alive but wrong | L1–L5 | R2, R2c; T4, T4l | S3, S5 |
| SC-05 | Repair before replacement | L4, L5 | R2t | S3 (variation) |
| SC-06 | No reconfiguration helps: change the objective | L1, L2, L5 | R3 | S8 |
| SC-07 | Anticipated shortfall | L1, L5 | R4; T4l | S6, S12 |
| SC-08 | No alternative left | L1, L5 | T6 | — (P-7) |
| SC-09 | Return to the preferred configuration | L5 | T5 | — |
| SC-10 | Degraded but usable: no adaptation | L5 | T7, T8 | — |
| SC-11 | Dynamic assembly | L0–L5, DYNAMIC | `sas` tests on the neutral demo system (`test_dynamic.py`); no demo scenario yet (TBD-09) | S17 |
| SC-12 | Authority change and enforcement | L1–L5 | Every scenario at every level; enforcement tests | S13 |
| SC-13 | SAS internal failure | any | Internal fault injection; tests | S9 |
| SC-14 | Post-run evaluation | L0 | `sas_replay` of any run | S10 |
| SC-15 | Applying SAS to a new system | — | MyRobot and Tank as templates | — |
| SC-16 | Development and test on a laptop | L0–L5 | `sas_myrobot_ci`, `sas_tank_ci`, consoles | S14 |
| SC-17 | What SAS must not do | any | Enforcement and hard-constraint tests | S11 |

### SC-01 — Readiness at start-up (any deployment, L1)

1. The operator starts SAS with a deployment configuration.
2. SAS checks every configuration item against the release manifest, and refuses to start if one is missing or altered.
3. SAS builds the self-model and checks it with the reasoner.
4. SAS starts at L1 and shows the ceiling, the highest mode and the deployment on the console.
5. SAS compares the components it observes with those in the model, and assesses which functions and objectives are achievable.
6. SAS sends a readiness report to the operator, listing any capability already lost and its effect on the objective.
7. The owner, or the operator on their behalf, decides whether to proceed and at which level.

### SC-02 — Nominal operation (L1)

The supervised system runs normally. SAS observes, assesses and logs every cycle, and searches for no adaptation. A replay of the log afterwards shows no false alarm.

*Demos:* R1, nominal navigation; T1, nominal heat-up from 20 °C, overshoot below 1.5 °C; T9, a cold inflow that the MPC rejects within 0.5 °C, with no adaptation.

### SC-03 — A component fails and a VERIFIED alternative exists (L1–L5)

1. A component stops working: its task raises exceptions, hangs, or produces invalid output.
2. SAS marks it UNAVAILABLE and the functions it realises as affected.
3. SAS finds the best VERIFIED alternative, by expected value, and reports the value change.
4. What happens next depends on the level:
   - L1: would-have decision, logged.
   - L2: advisory to people.
   - L3: the adaptation is applied to the shadow stack.
   - L4: the operator confirms it, or it was pre-approved, and SAS applies it to the active stack.
   - L5: SAS applies it automatically.

*Demos:*

- T2: the MPC raises exceptions. At L5, LQR takes over one second later.
- T2p: as T2, at L4 with pre-approval.
- T3: the MPC hangs, then the LQR outputs NaN. LQR is in use at 33 s, then PID at 71 s.
- T3d: the MPC and LQR fail together, and SAS goes straight to PID.

### SC-04 — A component is alive but wrong (L1–L5)

A component reports itself healthy, but its output is wrong. Detection needs knowledge that only the self-model has:

- **From the data.** The MyRobot LiDAR driver is alive but publishes scans of zeros. The application recognises this from the data, and marks the LiDAR unavailable.
- **From the effect.** A stuck Tank controller still reports `WORKING`. SAS detects the fault only when the function requirement `temperature_tracking` (within 3 °C of the set point) is violated. It then switches controllers and **demotes** the suspect, so that it is not selected again until it is repaired.

*Demos:*

- R2: navigation switches to the camera through `pointcloud_to_laserscan`, and the robot drives on.
- R2c: as R2, with confirmation at L4.
- T4: switch to LQR at 48 s, peak 63.5 °C, MPC demoted.
- T4l: as T4 at L1. The switch is a would-have decision, an overtemperature is anticipated, and the hardware cutout trips at 326 s. This shows what the cutout, outside SAS, still guarantees when SAS may not act.

### SC-05 — Repair before replacement (L4, L5)

Where the catalogue offers a repair, SAS tries it first. A repair is an adaptation with lower cost than a replacement, such as a power cycle through the power distribution unit. If the component recovers, no replacement is needed. If it does not, SAS goes on to the replacement of SC-03 or SC-04.

*Demo:* R2t. The LiDAR recovers after a power cycle of PDU port 3.

### SC-06 — No reconfiguration helps: change the objective (L1, L2, L5)

Some losses cannot be compensated by reconfiguration. When the operator link of MyRobot is lost, no other component can restore it. The objective "reach the goal" can no longer be supervised, so SAS selects the fallback objective: drive to the safe waypoint and wait. Changing the objective needs L5, through the command path. At L1 it is logged, and at L2 it is advised.

*Demo:* R3, operator link lost.

### SC-07 — Anticipated shortfall (L1, L5)

The anticipator projects a metric against its threshold before it is crossed. MyRobot predicts that the battery will not cover the distance to the goal. Before it is too late, SAS sends the robot to the safe waypoint, while the robot can still reach it. In Tank at L1, the console's anticipation line warns that the 90 °C limit will be reached before it is.

*Demos:* R4, battery drain; T4l.

### SC-08 — No alternative left (L1, L5)

Every alternative for a function is exhausted. SAS reports this explicitly (P-7). At L5 it applies the fallback objective: Tank enters a safe hold, with the heater off. At lower levels it logs and advises, and waits for human input.

*Demo:* T6, all three controllers fail.

### SC-09 — Return to the preferred configuration (L5)

A better component is repaired and has stayed healthy for a set time (10 s in Tank). SAS returns to it, and the decision reports a value **increase**.

*Demo:* T5. The MPC fails, and SAS switches to LQR at 31 s. The MPC is repaired at 60 s, and SAS is back on it at 70 s.

### SC-10 — Degraded but usable: no adaptation (L2, L5)

Not every anomaly calls for an adaptation. A controller that misses deadlines but still delivers output is DEGRADED, and stays in use. A standby component that fails affects nothing in use: SAS recommends its repair and does not switch.

*Demos:* T7, MPC overruns; T8, the standby PID hangs.

### SC-11 — Dynamic assembly (DYNAMIC mode, L3–L5)

The deployment's highest mode is DYNAMIC and the operator has selected it. A function is lost and no VERIFIED alternative is effective, so SAS proceeds as follows:

1. The generator builds candidate assemblies from the self-model, within its time budget. Each candidate substitutes the missing component with an available one that realises the same function.
2. Each candidate is checked against the hard constraints of P-3, then by the verifier, if one is present.
3. The best candidate that passes is labelled NOT-VERIFIED. What happens to it depends on the level (Table 5):
   - L0–L2: it is advised, marked as such.
   - L3: it is applied to the shadow stack.
   - L4: it is proposed for case-by-case confirmation, and never pre-approved.
   - L5: it is applied automatically on DEPLOY_M and DEPLOY_SIL only.
4. The assembly is written to the run-time ontology and saved with the run. It can be reviewed offline and promoted to VERIFIED in a later release.

Any fault returns SAS to STATIC mode and withdraws pending NOT-VERIFIED proposals.

*Realisation:* the tests of the `sas` package (`test_dynamic.py`) exercise generation, the hard constraints, the mock verifier, Table 5 and replay on a neutral demo system. `myrobot_m` allows DYNAMIC mode, but no MyRobot or Tank scenario exercises it yet (TBD-09).

### SC-12 — Authority change and enforcement (L1–L5)

1. The operator raises the level step by step, confirming each raise. A raise above the ceiling is refused.
2. The interfaces of each level are activated before the raise is announced.
3. A lower request from the console, or from anyone through the lower-request topic, takes effect at once. Interfaces are deactivated before the lower is announced.
4. Attempts to act above the level are refused and logged at the effect point. An enforcement violation lowers the level to L1.
5. When the console is lost, SAS lowers the level to the console-loss level, and pending confirmations expire.
6. In a deployment that allows raises only at rest, a raise while the system is moving is refused. MyRobot is at rest while parked or arrived; Tank is at rest in safe hold.

### SC-13 — SAS internal failure (any deployment)

The reasoner raises an exception, times out, or finds the self-model inconsistent; or the level becomes stale. SAS then does the following (P-4):

- it stops issuing adaptations;
- it falls to STATIC mode, and to L1 or Fault;
- it switches off every effector until restart;
- it raises a status flag;
- it leaves the supervised system in the configuration in use, reporting that configuration's label.

The supervised system and its safety functions are unaffected.

### SC-14 — Post-run evaluation (L0)

An evaluator replays a run's JSONL log through SAS at L0 (`sas_replay`). SAS reproduces the same assessments and decisions, including those with dynamic assemblies, whose generator and verifier results are recorded in the log. The evaluator compares what SAS did or would have done with what happened, and with the injected ground truth, and measures detection latency, false alarms and missed faults.

### SC-15 — Applying SAS to a new system

An application engineer applies SAS to a new ROS 2 system in nine steps. MyRobot and Tank are the templates; [A3SYS-09] is the detailed guide.

1. **Model.** Write the application model in SysML v2, specialising the SAS metamodel: its components, functions and function designs, requirements, objectives, values, anticipation parameters, phases and the catalogue of VERIFIED adaptations. Write the application interface by hand: observers, evaluator and effect points.
2. **Generate.** Run `sas_sysml2yaml` to generate the self-model and catalogue YAML. The drift test `test_model_sync.py` fails if the YAML and the model diverge. `sas_yaml2sysml` brings changes made in YAML back to the model as recommendations.
3. **Code.** Write the application class (observations, evaluation, anticipations) and, for ROS, its adapter (subscriptions).
4. **Configure.** Write the deployment configurations: at least a DEPLOY_M one and a DEPLOY_SOI one with ceiling L2 and STATIC mode.
5. **Mock up.** Write the mock-up world and the scenarios, at every level, with their expected outcomes.
6. **Release.** Run `sas_release --write` to generate the release manifest. Tag the release.
7. **Verify on SAS-M.** Run the headless regressions in continuous integration, check the self-model with the reasoner, and export it to OWL (`sas_selfmodel2owl`) for review if needed.
8. **Deploy on the real system at L2.** Check that the advice makes sense.
9. **Raise the ceiling.** Only with evidence, and only by a decision of the system owner.

### SC-16 — Development and test on a laptop (SAS-M, L0–L5)

A developer runs the mock-up with the console, selects a scenario or injects faults, and raises and lowers the level. Every injected fault is logged as ground truth. The headless regressions (`sas_myrobot_ci`, 14 runs; `sas_tank_ci`, 18 runs) run every scenario at every level listed for it, with an optional OWL reasoner, and report PASS or FAIL. No network, hardware or simulator is needed (CO-10). For closed-loop tests with a moving system, MyRobot also runs in Gazebo with Nav2.

### SC-17 — What SAS must not do (any deployment)

SAS must not, at any level:

- command actuators directly;
- change a safety function or its parameters;
- override, delay or mask a command of the human in direct control;
- raise its own level;
- exceed the ceiling;
- act on a stale level;
- use NOT-VERIFIED configurations in STATIC mode or outside Table 5;
- pre-approve NOT-VERIFIED configurations;
- inject faults on DEPLOY_SOI;
- change its own configuration items during operation.

Tests show each of these refusals.

---

## 7 Summary of impacts

### 7.1 Operational impacts

- The people supervising the system receive explained findings and, at L2 and above, advice. The owner must decide which channels the advice may use (CO-06).
- One more role, the SAS operator, is needed while SAS runs above L1. On a small system the supervisor may also be the SAS operator.
- Readiness reports become an input to the decision to operate.

### 7.2 Organisational impacts

- The owner of the supervised system takes a decision that did not exist before: the ceiling and the highest mode of each deployment on the real system.
- Component developers publish diagnostics and provide reconfiguration services that check the level stamped on each request.

### 7.3 Impacts during development

- Each supervised system needs an application model and application package. Their effort is the main cost of applying SAS.
- The SysML model becomes a configuration item. Any change to the self-model goes through the model, generation, the drift test and a new release manifest.
- The mock-ups and scenarios become part of the system's test suite.

---

## 8 Analysis of the proposed system

### 8.1 Benefits

- Failures that look healthy are detected, from data or from effects on requirements.
- Existing redundancy is used, at the right time, and with a stated reason.
- Degradations are anticipated before they become failures.
- The degree of automation is set by people, per deployment, and changed during operation under control. Confidence can be built up step by step, from would-have decisions (L1), through advice (L2) and the shadow stack (L3), to confirmed (L4) and then autonomous (L5) adaptation.
- Every decision is explained in terms of the objective and its value, and can be replayed.
- New systems are supported by modelling, not by changing the generic code.

### 8.2 Disadvantages and limitations

- The value of SAS depends on the quality and currency of the self-model, and keeping it consistent with the as-built system costs effort.
- SAS is unsuitable for fast fault handling, which remains with the supervised system's own safety functions.
- NOT-VERIFIED configurations carry more uncertainty than VERIFIED ones. Only a mock verifier exists today.
- SAS-M is only as good as its mock-ups. Behaviour validated there must be confirmed in simulation or on the real system.
- Pervasive enforcement adds code and tests at every effect point.
- SAS adds load to the computer that hosts it.
- Independent development (CO-07) requires stable, versioned interfaces between SAS releases and the supervised system.

### 8.3 Alternatives considered

| Alternative | Assessment |
|---|---|
| Rule-based FDIR tables per component | Fast and simple, but they do not relate faults to objectives and value, and they grow combinatorially with configurations |
| Behaviour-tree or state-machine supervisor | Good for sequencing; adaptation knowledge is hard-coded and explanation is limited |
| MROS-style ROS 2 metacontrol with function designs | Close to SAS. SysSelf adds explicit values, stakeholders and the requirement–objective–value chain needed for explanation |
| Run-time assurance (Simplex) layer | Addresses the safety of control rather than mission adaptation. Complementary, and out of SAS's scope |
| Enforce authority only in the executor | Simpler, but a single point of failure: any other output path could act above the level. Replaced by pervasive enforcement (P-8) |
| Closed catalogue only | Easier to argue for certification, but it does not use the reasoning capability. Kept as STATIC mode; DYNAMIC mode adds run-time assemblies |
| Hand-written self-model configuration | Quick to start, but it drifts from the engineering model. Replaced by generation from SysML (SA-02), with a drift test |

---

## Appendix A — Correspondence with the A3Sys OpsCon v3.1

*Table 8 — A-1 terms and their generic SAS equivalents*

| A3Sys (AIRSHIP A-1) | SAS (generic) |
|---|---|
| A3Sys | SAS |
| A-1 WIG craft | Supervised system, or system of interest (SoI) |
| A3Sys-M | SAS-M (DEPLOY_M) |
| A3Sys-S (SIL simulator) | DEPLOY_SIL |
| A3Sys-C on the HIL/ironbird bench | DEPLOY_HIL |
| A3Sys-C on A-1 | DEPLOY_SOI |
| Mission Director (decides the ceiling per campaign) | System owner |
| C2 Operator (at the A3Sys console) | SAS operator |
| Mission Commander, crew | Supervisor or crew |
| RPIC | Human in direct control |
| FCS failsafes | Safety functions of the supervised system (failsafes, interlocks, cutouts) |
| FMS autonomy stack, shadow stack | Reconfigurable stack, shadow stack |
| AiG non-flight-critical node power | Power switching of components that are not safety-critical |
| FMS command path | Command path |
| GCS and T5.4 interface | Supervisors' channels approved by the owner |
| Secondary companion computer (C-22) | Any second host. Node migration is supported generically |
| COLREG and crew awareness (hard constraint) | Supervisors' situational awareness |

The A-1 specific constraints and policies (CO-04 project end, CO-05 baseline audit, the Traficom arrangements, the power-demand estimation of T7.3.2) have no generic counterpart and are not carried over.

## Appendix B — Open issues (TBD)

| Id | Issue |
|---|---|
| TBD-01 | The generic SysML model (`model/sas/`) still uses the A-1 vocabulary in its stakeholders (`SASConcerns`), scenarios (`SASScenarios`, S1–S19) and hard-constraint names (FCS, COLREG). It should be generalised to match this OpsCon, with the A-1 content moved to the A-1 application model in aslab/airship_a3sys |
| TBD-02 | This OpsCon has no counterpart yet in the generic model: the scenarios SC-01 to SC-17 and the user classes of Table 6 should become use cases and stakeholders in `model/sas/` |
| TBD-03 | No real configuration verifier is implemented; only the mock verifier. Constraint-solving and search-based generators are also future work |
| TBD-04 | No DEPLOY_SIL or DEPLOY_HIL configuration is packaged for the demos. MyRobot in Gazebo runs with the mock-up configuration `myrobot_m` |
| TBD-05 | Tank has no ROS adapter: in a ROS deployment, `observe_state` would publish to `/diagnostics`, and the controller switch would serve the reconfiguration request |
| TBD-06 | Performance targets (detection-to-decision latency, SAS load on its host) are to be set and measured per application |
| TBD-07 | Promotion of reviewed dynamic assemblies to VERIFIED in a later release: process and tools |
| TBD-08 | Interfaces with the supervisors' own operator interfaces (advisory channels) are application-specific and not yet specified generically |
| TBD-09 | No demo scenario exercises DYNAMIC mode. A MyRobot scenario in which no VERIFIED alternative is effective would show SC-11 end to end |

## Glossary

| Term | Meaning |
|---|---|
| Adaptation | A change of configuration or objective that SAS reports, proposes or executes |
| Adaptation mode | STATIC (VERIFIED configurations only) or DYNAMIC (also NOT-VERIFIED assemblies) |
| Application | The system-specific part of SAS: observations, evaluation, effectors, self-model, catalogue, configurations, mock-ups |
| Authority ceiling | The highest authority level a deployment allows |
| Authority level | L0–L5: how far SAS may act, and who decides each adaptation |
| Catalogue | The VERIFIED adaptations of an application, part of the release |
| Configuration item | A file covered by the release manifest and integrity-checked at start-up |
| Deployment configuration | The file that selects the application, effectors, ceiling, highest mode, console-loss level and fault injection of a deployment |
| Dynamic assembly | A NOT-VERIFIED configuration built at run time by the configuration generator |
| Effect point | A part of SAS that can produce an effect outside SAS; each checks the level itself |
| Hard constraints | The conditions of P-3 that every NOT-VERIFIED configuration must meet |
| MAPE-K | Monitor, Analyse, Plan, Execute over a Knowledge base: the classic autonomic loop |
| Release manifest | `config/release_manifest.json`: the SHA-256 hash of each configuration item |
| Self-model | The ontology of the supervised system that SAS reasons over |
| Shadow stack | A second instance of the reconfigurable software whose outputs reach nothing |
| SoI | System of interest: the supervised system |
| Would-have decision | A decision above the level in force: evaluated and logged, never executed |
