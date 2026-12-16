A3Sys SysML v2 model — version 3.0
==================================

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `model/README.md` - SysML v2 model, version 3.0 (2026-12-12)
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This directory holds a SysML v2 textual model of the AIRSHIP Awareness, Anticipation and Adaptation
System (A3Sys) and of the systems it is deployed over. Version 3.0 follows the
[A3Sys OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md) and uses its identifiers (SN, CO, P, AS, S1–S19).
In that model:

- A3Sys is delivered as a ROS 2 package that provides the A3 capability.
- It covers every A3 provision of the grant agreement (GA-01..GA-21).
- It provides authority levels L0–L5, with enforcement at every effect point.
- It has an independent control console.
- The same package is deployed as A3Sys-M (laptop with mockups), A3Sys-S (A3Sys SIL simulator,
  ArduPlane SITL; not the D5.3 digital twin) and
  A3Sys-C (HIL/ironbird bench and A-1). A3Sys-C is kept available but is not deployed within the
  project (CO-04); the full-scale evidence is the L0 replay of the A-1 logs.

Changes from version 2.0 (review [A3Sys 12](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_12_OpsCon_V2_Changes.md)):

- **Configuration labels and adaptation modes** (P-3, P-11, OpsCon Table 10): `ConfigurationLabelKind`
  VERIFIED / NOT_VERIFIED, `AdaptationModeKind` STATIC / DYNAMIC, `LabelAdmissible`,
  `PreApprovalAllowed`, `DynamicAssembly`, `RuntimeOntology`, the `AdaptationModeMachine`, the label
  check in `GuardedEffect` (AU-14), `maxMode` in each deployment configuration.
- **Configuration generator** (C-21, AD-16): the package `ConfigurationGeneration` with
  `ConfigurationGenerator`, the built-in `SelfModelConfigurationGenerator` (capability matching over
  the self-model, part of `A3SysCore`), two future-work generators (constraint solving, search) and
  a `MockConfigurationGenerator` on A3Sys-M with scripted assemblies.
- **Hard constraints and configuration verifier** (P-3, AD-13, AD-15): the constraint
  `HardConstraintsSatisfied` (level and ceiling, no FCS change, FCS operability, human authority,
  COLREG and crew awareness, complete dependencies) checked by `CheckHardConstraints` in the
  autonomic cycle, then the optional `VerifyConfiguration` step. The package
  `ConfigurationVerification` defines `ConfigurationVerifier` and three future-work verifiers
  (formal verification, model execution, digital-twin simulation); A3Sys-M has a
  `MockConfigurationVerifier` with scripted verdicts and craft-model projection.
- **FCS failsafes and internal sensors**: `FcsFailsafe`, `FcsInternalSensors`, failsafe parameters,
  internal-sensor and EKF telemetry, the `AnticipateFailsafe` service (SA-11, AN-10).
- **Secondary companion computer** (C-22): `CompanionComputer`, `HostObserver`, `HostStatusPort`,
  `MIGRATE_NODE` and `FMS_FAILOVER` adaptation kinds, a second host in A3Sys-M and A3Sys-S.
- **Console and fault injection** (C-23, CO-12): subsystem and configuration views, the mode on the
  banner, the `Testing::FaultInjector` (enabled on A3Sys-M and A3Sys-S, forbidden on A-1 by
  `noFaultInjectionOnSoi`), ground-truth records.
- **Scenarios** S17 (main sensor loss) and S18 (primary computer loss); S8, S12 and S17 flagged
  `detailedOnSil`; new verification cases for dynamic mode, failover, fault injection and A-1 log
  replay.
- New and rewritten requirements: SN-28..32, CO-12, P-11, SA-11/12, AN-10, AD-13/14, AU-13/14,
  CN-06..08, DP-08..10, IF-14..18, PF-06, VV-10..12, AD-15/16; SN-04 and P-3 renamed
  (`verifiedAndDynamicConfigurations`, `verifiedAndNonVerified`), AS-03 renamed
  (`modelsInferredFromDeliverables`).

Additions of 14 December 2026 (hybrid A3Sys-S, D7.2 Appendix B):

- **Hybrid form of A3Sys-S**: `A3SysSilHybridBench` (usage `a3sysSHybrid`), next to `A3SysSilBench`,
  the target form through ROS 2, MAVROS and the FCS bridge. ArduPlane SITL flies the JSBSim WIG model,
  and the A3Sys-M mockups stand in for the rest of the FMS, in one process without ROS 2. Its parts:
  `MavlinkFcsAdapter` with `BatteryCoupling`, `FmsCommandPathMockup`, `EmulatedGcs` and `SilScenarioRunner`.
- **Interfaces**: `MavlinkCompanionPort` and `MavlinkGcsPort` on `ArduPilotSitl`, `MavlinkCompanionLink`,
  `EmulatedGcsLink` (range-based GCS link), and the messages `FcsSensorHealth` (SYS_STATUS, also on
  `FcsTelemetryPort`), `GcsHeartbeat` and `BatteryReset`.
- **Verification**: `SilHybridScenarioTest` in `silCampaign`, with the run matrix S8, S12, S17, S17f and S17b
  (10 runs). The variations S17f and S17b are in the S17 use case. DP-05 and DP-08 are also satisfied by
  `a3sysSHybrid`. View D25 shows the bench, and T04 lists it. No new requirement: DP-05 already allows
  mockups for the FMS.
- **Open point from the runs**: on a WIG, `reduce_cruise_speed` lowers the craft in ground effect (0.18 m in
  S8 at L5). Its precondition should include a height margin. Not yet changed in the A-1 catalogue.

The generic A3Sys model is in [`a3sys/`](a3sys/). It holds no application content. Each application of A3Sys has its own folder: the MyRobot example in [`myrobot/`](myrobot/) and the tank example in [`tank/`](tank/). The AIRSHIP A-1 application model stays in [aslab/airship_a3sys](https://github.com/aslab/airship_a3sys).

| File | Package | Contents |
|------|---------|----------|
| `a3sys/A3Sys.sysml` | `A3Sys` | Root of the generic A3Sys model: imports the A3Sys packages; no application-specific content |
| `a3sys/A3SysConcerns.sysml` | `A3SysConcerns` | Stakeholders (OpsCon user classes), concern definitions and usages (ISO 42010) |
| `a3sys/A3SysRequirements.sysml` | `A3SysRequirements` | See the identifier table below |
| `a3sys/A3SysMetamodel.sysml` | `A3SysMetamodel` | Status enums, `AuthorityLevel` L0–L5 with `LevelRank` / `Permits`, the SysSelf value layer, the AIRSHIP metamodel, adaptations and catalogue: the generic vocabulary of the self-model |
| `myrobot/A3SysMyRobot.sysml`, `myrobot/A3SysMyRobotApplication.sysml` | `A3SysMyRobot`, `A3SysMyRobotApplication` | The MyRobot example (A3Sys 09), after the SysSelf article: self-model content (source of `lyrical_pkg/applications/myrobot/a3sys_myrobot/config/models/my_robot_*.yaml`) and application interface. Single-file export with the System and Views packages: `myrobot/export/A3SysMyRobot_v3.sysml` |
| `myrobot/A3SysMyRobotSystem.sysml` | `A3SysMyRobotSystem` | MyRobot in full: items, ports and parts of the robot (LiDAR on PDU port 3, RGB-D camera, `pointcloud_to_laserscan`, AMCL, active and shadow Nav2, base, PDU, battery, mission manager, operator link); the application with its LiDAR scan and battery observers, range evaluator and ROS adapter; MyRobot supervised by A3Sys; the A3Sys-M laptop with the RobotWorld mockup; state machines of the robot phases, navigation design and goal; observation, range evaluation and adaptation cycle. Hand-written; not read by the YAML tools |
| `myrobot/A3SysMyRobotViews.sysml`, `myrobot/views/` | `A3SysMyRobotViews` | Views MR01–MR11 of the MyRobot example, with PlantUML renders (`.puml`, `.svg`, `.png`) drawn after them. See [`myrobot/views/README.md`](myrobot/views/README.md) |
| `tank/A3SysTank.sysml`, `tank/A3SysTankApplication.sysml` | `A3SysTank`, `A3SysTankApplication` | The tank example: temperature control with three redundant controllers (MPC, LQR, PID). Self-model content (source of `lyrical_pkg/applications/tank/a3sys_tank/config/models/tank_*.yaml`) and application interface. Single-file export with the System and Views packages: `tank/export/A3SysTank_v3.sysml` |
| `tank/A3SysTankSystem.sysml` | `A3SysTankSystem` | The tank system itself: items, ports, parts (tank, sensor, heater with safety cutout, MPC/LQR/PID controllers, switch, coordinator, console), the supervision context that wires it to `A3SysCore`, and the behaviour (control period, controller computation, `observe_state()`, state machines, adaptation cycle). Hand-written; not read by the YAML tools |
| `tank/A3SysTankViews.sysml`, `tank/views/` | `A3SysTankViews` | Views TK01–TK13 of the tank example, with PlantUML renders (`.puml`, `.svg`, `.png`) drawn after them. See [`tank/views/README.md`](tank/views/README.md) |
| `a3sys/A3SysArchitecture.sysml` | `A3SysArchitecture` | Messages (level-stamped outputs), ports, interfaces, A3Sys core (observers, metacontroller, anticipator, authority manager, effect points) and the application interface (`Application`), console, release package and deployment configuration, AIRSHIP systems, mockups, deployments `a3sysM`, `a3sysS`, `a3sysCHil`, `a3sysC` |
| `a3sys/A3SysBehavior.sysml` | `A3SysBehavior` | Guarded MAPE-K cycle (with dynamic assembly in DYNAMIC mode), enforcement guard with label check, authority-level and adaptation-mode state machines, A3Sys lifecycle, status machines, services (readiness, trajectory validation, power demand, replay, failsafe anticipation, fault injection) |
| `a3sys/A3SysScenarios.sysml` | `A3SysScenarios` | Use cases, scenarios S1–S19, sequences for S3 (OpsCon Fig. 7) and S13 |
| `a3sys/A3SysVerification.sysml` | `A3SysVerification` | Verification cases per deployment and campaigns (mockup CI incl. dynamic mode, failover, fault injection and A-1 log replay; SIL; HIL and A-1 if deployed; release audits) |
| `a3sys/A3SysTraceability.sysml` | `A3SysTraceability` | `satisfy` relationships from requirements to deployment elements and campaigns |
| `a3sys/A3SysViews.sysml` | `A3SysViews` | Viewpoints, view definitions, diagrams D01–D25 and tables T01–T05. Renders in [`a3sys/views/`](a3sys/views/README.md): PlantUML diagrams and Markdown tables, partly generated from the model by `generate.py` |

The requirement identifiers in `A3SysRequirements.sysml` are:

| Identifier | Meaning |
|---|---|
| GA | Grant agreement provisions |
| SN | Stakeholder needs |
| CO | Constraints |
| P | Policies |
| AS | Assumptions |
| SA, AN, AD | Self-awareness, anticipation and adaptation requirements |
| AU | Authority requirements |
| CN | Console requirements |
| DP | Deployment requirements |
| IF | Interface requirements |
| PF | Performance requirements |
| VV | Verification requirements |

The file also holds the derivations GA → SN → system requirements.

Sources: [OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md) (governing), [A3Sys 12](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_12_OpsCon_V2_Changes.md), the AIRSHIP DoA (`work.md`), the
D7.2 draft (`doc/D7.2/`), [`doc/A3Sys_07_Ontology_Analysis.md`](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_07_Ontology_Analysis.md) and
`ros_pkg/config/airship.rdf`. Editable draw.io versions of every view render are in the `views/` folders (`*.drawio`, converted by `tools/puml2drawio.py`); other editable draw.io diagrams are in [`../figures/`](../figures/) and the OpsCon
figures are in [`../doc/OpsCon/fig/`](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/fig/).

Views and their renders
-----------------------

Every image in the `views/` folders draws one view of the SysML model, declared in a views file:
[`a3sys/A3SysViews.sysml`](a3sys/A3SysViews.sysml),
[`myrobot/A3SysMyRobotViews.sysml`](myrobot/A3SysMyRobotViews.sysml) and [`tank/A3SysTankViews.sysml`](tank/A3SysTankViews.sysml).
The view usage is typed by a view definition of `A3SysViews` (or a standard one) and exposes the model
elements it shows. No SysML v2 renderer is installed, so each PNG and SVG is a PlantUML drawing
(`.puml`) made after its view, and each `.drawio` file is converted from the SVG by
[`tools/puml2drawio.py`](../tools/puml2drawio.py). The tables T01–T04 are Markdown, generated from the model by
[`a3sys/views/generate.py`](a3sys/views/generate.py). Views without a render are shown by the model only.

| Image | SysML view | View definition | Other files |
|---|---|---|---|
| [D01_stakeholders.png](a3sys/views/D01_stakeholders.png) | `A3SysViews::Diagrams::'D01 Stakeholders and Concerns'` | `StakeholderConcernView` | [svg](a3sys/views/D01_stakeholders.svg), [drawio](a3sys/views/D01_stakeholders.drawio), [puml](a3sys/views/D01_stakeholders.puml) |
| [D02_requirements.png](a3sys/views/D02_requirements.png) | `A3SysViews::Diagrams::'D02 Requirements Tree'` | `RequirementsView` | [svg](a3sys/views/D02_requirements.svg), [drawio](a3sys/views/D02_requirements.drawio), [puml](a3sys/views/D02_requirements.puml) |
| [D03_context.png](a3sys/views/D03_context.png) | `A3SysViews::Diagrams::'D03 Operational Context (A3Sys-C on A-1, OpsCon Figure 1)'` | `OperationalContextView` | [svg](a3sys/views/D03_context.svg), [drawio](a3sys/views/D03_context.drawio), [puml](a3sys/views/D03_context.puml) |
| [D04_deployments.png](a3sys/views/D04_deployments.png) | `A3SysViews::Diagrams::'D04 Deployments (OpsCon Figure 4)'` | `DeploymentView` | [svg](a3sys/views/D04_deployments.svg), [drawio](a3sys/views/D04_deployments.drawio), [puml](a3sys/views/D04_deployments.puml) |
| [D05_laptop.png](a3sys/views/D05_laptop.png) | `A3SysViews::Diagrams::'D05 A3Sys-M Laptop'` | `DeploymentView` | [svg](a3sys/views/D05_laptop.svg), [drawio](a3sys/views/D05_laptop.drawio), [puml](a3sys/views/D05_laptop.puml) |
| [D06_sil.png](a3sys/views/D06_sil.png) | `A3SysViews::Diagrams::'D06 A3Sys-S SIL Bench'` | `DeploymentView` | [svg](a3sys/views/D06_sil.svg), [drawio](a3sys/views/D06_sil.drawio), [puml](a3sys/views/D06_sil.puml) |
| [D25_sil_hybrid.png](a3sys/views/D25_sil_hybrid.png) | `A3SysViews::Diagrams::'D25 A3Sys-S Hybrid SIL Bench (ArduPlane SITL and mockups)'` | `DeploymentView` | [svg](a3sys/views/D25_sil_hybrid.svg), [drawio](a3sys/views/D25_sil_hybrid.drawio), [puml](a3sys/views/D25_sil_hybrid.puml) |
| [D07_hil.png](a3sys/views/D07_hil.png) | `A3SysViews::Diagrams::'D07 A3Sys-C HIL / Ironbird Bench'` | `DeploymentView` | [svg](a3sys/views/D07_hil.svg), [drawio](a3sys/views/D07_hil.drawio), [puml](a3sys/views/D07_hil.puml) |
| [D08_core_decomposition.png](a3sys/views/D08_core_decomposition.png) | `A3SysViews::Diagrams::'D08 A3Sys Core Decomposition'` | `PartDecompositionView` | [svg](a3sys/views/D08_core_decomposition.svg), [drawio](a3sys/views/D08_core_decomposition.drawio), [puml](a3sys/views/D08_core_decomposition.puml) |
| [D09_core_interconnection.png](a3sys/views/D09_core_interconnection.png) | `A3SysViews::Diagrams::'D09 A3Sys Core Interconnection and Authority Bus (OpsCon Figure 6)'` | `PartInterconnectionView` | [svg](a3sys/views/D09_core_interconnection.svg), [drawio](a3sys/views/D09_core_interconnection.drawio), [puml](a3sys/views/D09_core_interconnection.puml) |
| [D10_console.png](a3sys/views/D10_console.png) | `A3SysViews::Diagrams::'D10 Control Console'` | `PartDecompositionView` | [svg](a3sys/views/D10_console.svg), [drawio](a3sys/views/D10_console.drawio), [puml](a3sys/views/D10_console.puml) |
| [D11_fms.png](a3sys/views/D11_fms.png) | `A3SysViews::Diagrams::'D11 FMS and A-1 Interconnection'` | `PartInterconnectionView` | [svg](a3sys/views/D11_fms.svg), [drawio](a3sys/views/D11_fms.drawio), [puml](a3sys/views/D11_fms.puml) |
| [D12_interfaces.png](a3sys/views/D12_interfaces.png) | `A3SysViews::Diagrams::'D12 Ports, Interfaces and Messages'` | `InterfaceDefinitionView` | [svg](a3sys/views/D12_interfaces.svg), [drawio](a3sys/views/D12_interfaces.drawio), [puml](a3sys/views/D12_interfaces.puml) |
| [D13_metamodel.png](a3sys/views/D13_metamodel.png) | `A3SysViews::Diagrams::'D13 Metamodel and Authority Levels'` | `MetamodelView` | [svg](a3sys/views/D13_metamodel.svg), [drawio](a3sys/views/D13_metamodel.drawio), [puml](a3sys/views/D13_metamodel.puml) |
| [D14_enforcement.png](a3sys/views/D14_enforcement.png) | `A3SysViews::Diagrams::'D14 Authority Enforcement (effect points and levels)'` | `AuthorityView` | [svg](a3sys/views/D14_enforcement.svg), [drawio](a3sys/views/D14_enforcement.drawio), [puml](a3sys/views/D14_enforcement.puml) |
| [D15_authority_states.png](a3sys/views/D15_authority_states.png) | `A3SysViews::Diagrams::'D15 Authority Level State Machine (OpsCon Figure 5)'` | `AuthorityStateView` | [svg](a3sys/views/D15_authority_states.svg), [drawio](a3sys/views/D15_authority_states.drawio), [puml](a3sys/views/D15_authority_states.puml) |
| [D16_autonomic_cycle.png](a3sys/views/D16_autonomic_cycle.png) | `A3SysViews::Diagrams::'D16 Guarded Autonomic Cycle (OpsCon Figure 3)'` | `BehaviorActionFlowView` | [svg](a3sys/views/D16_autonomic_cycle.svg), [drawio](a3sys/views/D16_autonomic_cycle.drawio), [puml](a3sys/views/D16_autonomic_cycle.puml) |
| [D17_guard.png](a3sys/views/D17_guard.png) | `A3SysViews::Diagrams::'D17 Enforcement Guard'` | `BehaviorActionFlowView` | [svg](a3sys/views/D17_guard.svg), [drawio](a3sys/views/D17_guard.drawio), [puml](a3sys/views/D17_guard.puml) |
| [D18_lifecycle_status.png](a3sys/views/D18_lifecycle_status.png) | `A3SysViews::Diagrams::'D18 A3Sys Lifecycle and Status Machines'` | `BehaviorStateView` | [svg](a3sys/views/D18_lifecycle_status.svg), [drawio](a3sys/views/D18_lifecycle_status.drawio), [puml](a3sys/views/D18_lifecycle_status.puml) |
| [D19_use_cases.png](a3sys/views/D19_use_cases.png) | `A3SysViews::Diagrams::'D19 Use Cases'` | `UseCaseView` | [svg](a3sys/views/D19_use_cases.svg), [drawio](a3sys/views/D19_use_cases.drawio), [puml](a3sys/views/D19_use_cases.puml) |
| [D20_scenarios.png](a3sys/views/D20_scenarios.png) | `A3SysViews::Diagrams::'D20 Scenarios S1-S19'` | `ScenarioFlowView` | [svg](a3sys/views/D20_scenarios.svg), [drawio](a3sys/views/D20_scenarios.drawio), [puml](a3sys/views/D20_scenarios.puml) |
| [D21_sequences.png](a3sys/views/D21_sequences.png) | `A3SysViews::Diagrams::'D21 Sequences S3 (OpsCon Figure 7) and S13'` | `InteractionSequenceView` | [svg](a3sys/views/D21_sequences.svg), [drawio](a3sys/views/D21_sequences.drawio), [puml](a3sys/views/D21_sequences.puml) |
| [D22_modes_labels.png](a3sys/views/D22_modes_labels.png) | `A3SysViews::Diagrams::'D22 Adaptation Modes and Configuration Labels (OpsCon Table 10)'` | `AuthorityView` | [svg](a3sys/views/D22_modes_labels.svg), [drawio](a3sys/views/D22_modes_labels.drawio), [puml](a3sys/views/D22_modes_labels.puml) |
| [D24_generation_verification.png](a3sys/views/D24_generation_verification.png) | `A3SysViews::Diagrams::'D24 Configuration Generator and Verifier (built-in, mockups and future work)'` | `PartDecompositionView` | [svg](a3sys/views/D24_generation_verification.svg), [drawio](a3sys/views/D24_generation_verification.drawio), [puml](a3sys/views/D24_generation_verification.puml) |
| [D23_fault_injection.png](a3sys/views/D23_fault_injection.png) | `A3SysViews::Diagrams::'D23 Fault Injection (A3Sys-M and A3Sys-S)'` | `PartDecompositionView` | [svg](a3sys/views/D23_fault_injection.svg), [drawio](a3sys/views/D23_fault_injection.drawio), [puml](a3sys/views/D23_fault_injection.puml) |
| [T01_requirements.md](a3sys/views/T01_requirements.md) (table) | `A3SysViews::Diagrams::'T01 Requirements Table'` | `RequirementsTableView` | generated by [`generate.py`](a3sys/views/generate.py) |
| [T02_traceability.md](a3sys/views/T02_traceability.md) (table) | `A3SysViews::Diagrams::'T02 Requirement Satisfaction and Verification'` | `TraceabilityView` | generated by [`generate.py`](a3sys/views/generate.py) |
| [T03_grant_coverage.md](a3sys/views/T03_grant_coverage.md) (table) | `A3SysViews::Diagrams::'T03 Grant Agreement Coverage (OpsCon Appendix D)'` | `GrantCoverageView` | generated by [`generate.py`](a3sys/views/generate.py) |
| [T04_deployments.md](a3sys/views/T04_deployments.md) (table) | `A3SysViews::Diagrams::'T04 Deployment Ceilings, Modes and Fault Injection (OpsCon Table 9)'` | `DeploymentTableView` | generated by [`generate.py`](a3sys/views/generate.py) |
| (no render) | `A3SysViews::Diagrams::'T05 Complete Model (textual)'` | `(none)` | |
| [MR01_context.png](myrobot/views/MR01_context.png) | `A3SysMyRobotViews::Diagrams::'MR01 MyRobot Supervision Context'` | `OperationalContextView` | [svg](myrobot/views/MR01_context.svg), [drawio](myrobot/views/MR01_context.drawio), [puml](myrobot/views/MR01_context.puml) |
| [MR02_navigation.png](myrobot/views/MR02_navigation.png) | `A3SysMyRobotViews::Diagrams::'MR02 Robot Navigation Pipelines'` | `PartInterconnectionView` | [svg](myrobot/views/MR02_navigation.svg), [drawio](myrobot/views/MR02_navigation.drawio), [puml](myrobot/views/MR02_navigation.puml) |
| [MR03_application.png](myrobot/views/MR03_application.png) | `A3SysMyRobotViews::Diagrams::'MR03 MyRobot Application Decomposition'` | `PartDecompositionView` | [svg](myrobot/views/MR03_application.svg), [drawio](myrobot/views/MR03_application.drawio), [puml](myrobot/views/MR03_application.puml) |
| [MR04_laptop.png](myrobot/views/MR04_laptop.png) | `A3SysMyRobotViews::Diagrams::'MR04 A3Sys-M of MyRobot'` | `PartInterconnectionView` | [svg](myrobot/views/MR04_laptop.svg), [drawio](myrobot/views/MR04_laptop.drawio), [puml](myrobot/views/MR04_laptop.puml) |
| [MR05_selfmodel.png](myrobot/views/MR05_selfmodel.png) | `A3SysMyRobotViews::Diagrams::'MR05 MyRobot Self-Model'` | `MetamodelView` | [svg](myrobot/views/MR05_selfmodel.svg), [drawio](myrobot/views/MR05_selfmodel.drawio), [puml](myrobot/views/MR05_selfmodel.puml) |
| [MR06_catalogue.png](myrobot/views/MR06_catalogue.png) | `A3SysMyRobotViews::Diagrams::'MR06 MyRobot Catalogue of Adaptations'` | `MetamodelView` | [svg](myrobot/views/MR06_catalogue.svg), [drawio](myrobot/views/MR06_catalogue.drawio), [puml](myrobot/views/MR06_catalogue.puml) |
| [MR07_phases.png](myrobot/views/MR07_phases.png) | `A3SysMyRobotViews::Diagrams::'MR07 Robot Phases'` | `BehaviorStateView` | [svg](myrobot/views/MR07_phases.svg), [drawio](myrobot/views/MR07_phases.drawio), [puml](myrobot/views/MR07_phases.puml) |
| [MR08_navigation_design.png](myrobot/views/MR08_navigation_design.png) | `A3SysMyRobotViews::Diagrams::'MR08 Navigation Design (R2, R2t)'` | `BehaviorStateView` | [svg](myrobot/views/MR08_navigation_design.svg), [drawio](myrobot/views/MR08_navigation_design.drawio), [puml](myrobot/views/MR08_navigation_design.puml) |
| [MR09_goal.png](myrobot/views/MR09_goal.png) | `A3SysMyRobotViews::Diagrams::'MR09 Goal and Safe Waypoint (R3, R4)'` | `BehaviorStateView` | [svg](myrobot/views/MR09_goal.svg), [drawio](myrobot/views/MR09_goal.drawio), [puml](myrobot/views/MR09_goal.puml) |
| [MR10_observe_evaluate.png](myrobot/views/MR10_observe_evaluate.png) | `A3SysMyRobotViews::Diagrams::'MR10 Observation and Range Evaluation'` | `BehaviorActionFlowView` | [svg](myrobot/views/MR10_observe_evaluate.svg), [drawio](myrobot/views/MR10_observe_evaluate.drawio), [puml](myrobot/views/MR10_observe_evaluate.puml) |
| [MR11_adaptation_cycle.png](myrobot/views/MR11_adaptation_cycle.png) | `A3SysMyRobotViews::Diagrams::'MR11 MyRobot Adaptation Cycle'` | `BehaviorActionFlowView` | [svg](myrobot/views/MR11_adaptation_cycle.svg), [drawio](myrobot/views/MR11_adaptation_cycle.drawio), [puml](myrobot/views/MR11_adaptation_cycle.puml) |
| [TK01_context.png](tank/views/TK01_context.png) | `A3SysTankViews::Diagrams::'TK01 Tank Supervision Context'` | `OperationalContextView` | [svg](tank/views/TK01_context.svg), [drawio](tank/views/TK01_context.drawio), [puml](tank/views/TK01_context.puml) |
| [TK02_decomposition.png](tank/views/TK02_decomposition.png) | `A3SysTankViews::Diagrams::'TK02 Tank System Decomposition'` | `PartDecompositionView` | [svg](tank/views/TK02_decomposition.svg), [drawio](tank/views/TK02_decomposition.drawio), [puml](tank/views/TK02_decomposition.puml) |
| [TK03_control_loop.png](tank/views/TK03_control_loop.png) | `A3SysTankViews::Diagrams::'TK03 Control Loop Interconnection'` | `PartInterconnectionView` | [svg](tank/views/TK03_control_loop.svg), [drawio](tank/views/TK03_control_loop.drawio), [puml](tank/views/TK03_control_loop.puml) |
| (no render) | `A3SysTankViews::Diagrams::'TK04 Items and Ports'` | `InterfaceDefinitionView` | |
| [TK05_selfmodel.png](tank/views/TK05_selfmodel.png) | `A3SysTankViews::Diagrams::'TK05 Self-Model'` | `MetamodelView` | [svg](tank/views/TK05_selfmodel.svg), [drawio](tank/views/TK05_selfmodel.drawio), [puml](tank/views/TK05_selfmodel.puml) |
| (no render) | `A3SysTankViews::Diagrams::'TK06 Application Interface'` | `PartDecompositionView` | |
| [TK07_control_period.png](tank/views/TK07_control_period.png) | `A3SysTankViews::Diagrams::'TK07 Control Period'` | `BehaviorActionFlowView` | [svg](tank/views/TK07_control_period.svg), [drawio](tank/views/TK07_control_period.drawio), [puml](tank/views/TK07_control_period.puml) |
| [TK08_controller_computation.png](tank/views/TK08_controller_computation.png) | `A3SysTankViews::Diagrams::'TK08 Controller Computation and Faults'` | `BehaviorActionFlowView` | [svg](tank/views/TK08_controller_computation.svg), [drawio](tank/views/TK08_controller_computation.drawio), [puml](tank/views/TK08_controller_computation.puml) |
| [TK09_component_states.png](tank/views/TK09_component_states.png) | `A3SysTankViews::Diagrams::'TK09 observe_state'` | `BehaviorStateView` | [svg](tank/views/TK09_component_states.svg), [drawio](tank/views/TK09_component_states.drawio), [puml](tank/views/TK09_component_states.puml) |
| [TK09_observe_state.png](tank/views/TK09_observe_state.png) | `A3SysTankViews::Diagrams::'TK09 observe_state'` | `BehaviorStateView` | [svg](tank/views/TK09_observe_state.svg), [drawio](tank/views/TK09_observe_state.drawio), [puml](tank/views/TK09_observe_state.puml) |
| [TK10_availability.png](tank/views/TK10_availability.png) | `A3SysTankViews::Diagrams::'TK10 Controller Availability and Demotion'` | `BehaviorStateView` | [svg](tank/views/TK10_availability.svg), [drawio](tank/views/TK10_availability.drawio), [puml](tank/views/TK10_availability.puml) |
| [TK11_control_configuration.png](tank/views/TK11_control_configuration.png) | `A3SysTankViews::Diagrams::'TK11 Temperature Control Configuration'` | `BehaviorStateView` | [svg](tank/views/TK11_control_configuration.svg), [drawio](tank/views/TK11_control_configuration.drawio), [puml](tank/views/TK11_control_configuration.puml) |
| [TK12_phases_cutout.png](tank/views/TK12_phases_cutout.png) | `A3SysTankViews::Diagrams::'TK12 Process Phases and Heater Cutout'` | `BehaviorStateView` | [svg](tank/views/TK12_phases_cutout.svg), [drawio](tank/views/TK12_phases_cutout.drawio), [puml](tank/views/TK12_phases_cutout.puml) |
| [TK13_adaptation_cycle.png](tank/views/TK13_adaptation_cycle.png) | `A3SysTankViews::Diagrams::'TK13 Tank Adaptation Cycle'` | `BehaviorActionFlowView` | [svg](tank/views/TK13_adaptation_cycle.svg), [drawio](tank/views/TK13_adaptation_cycle.drawio), [puml](tank/views/TK13_adaptation_cycle.puml) |

The exports
-----------
[`a3sys/export/`](a3sys/export/) holds the following files:

- **`A3Sys_v3.sysml`**: the single-file export of the generic A3Sys model, for tools that import a
  single file (e.g. CATIA Magic). The frozen models v1 and v2 (`AirShip_A3Sys_v1/v2.sysml`) stay in
  aslab/airship_a3sys.

Each application also has a self-contained single-file export, with the generic A3Sys packages and
all four packages of the application (self-model, application interface, System and Views):

| Export | Root package | Application packages |
|--------|--------------|----------------------|
| [`myrobot/export/A3SysMyRobot_v3.sysml`](myrobot/export/) | `A3SysMyRobot_v3` | `A3SysMyRobot`, `A3SysMyRobotApplication`, `A3SysMyRobotSystem`, `A3SysMyRobotViews` |
| [`tank/export/A3SysTank_v3.sysml`](tank/export/) | `A3SysTank_v3` | `A3SysTank`, `A3SysTankApplication`, `A3SysTankSystem`, `A3SysTankViews` |

Regenerate the exports after every change (all three by default, or name the targets `a3sys`,
`myrobot`, `tank`):

```sh
python3 model/a3sys/export/build_single_file.py
python3 model/a3sys/export/build_single_file.py tank      # one export only
```

Load either the split files or one export in such tools, not both, and not two exports together.

Validation
----------
```sh
syside check --warnings-as-errors model/
```

`syside` is Sensmetry's Syside: proprietary, with a licence required. It is used only at design time to check the model, which is outside the scope of CO-08. The open-source OMG SysML v2 Pilot Implementation can also check the textual notation.

Self-model generation (SA-02)
-----------------------------
Each application model is the **source** of its A3Sys self-model. For MyRobot (the default of the tools), `A3SysMyRobot::MyRobotApplicationModel` (`model/myrobot/A3SysMyRobot.sysml`) generates the configuration items `lyrical_pkg/applications/myrobot/a3sys_myrobot/config/models/my_robot_application_model.yaml` and `my_robot_catalogue.yaml`; Tank is `A3SysTank::TankApplicationModel` (pass `--model`, `--definition` and `--output-dir`). Edit the SysML, never the YAML:

```sh
python3 lyrical_pkg/tools/sysml2yaml.py            # regenerate both YAML files
python3 lyrical_pkg/tools/sysml2yaml.py --check    # exit 1 if a committed file differs in content
cd lyrical_pkg && ros2 run a3sys a3sys_release applications/myrobot/a3sys_myrobot/config --write   # refresh the release manifest
python3 model/a3sys/export/build_single_file.py         # refresh the single-file exports
```

The generator uses a built-in, open-source parser of the restricted SysML subset that application models are written in:

- `doc` comments;
- `attribute NAME : TYPE = VALUE`;
- `attribute :>> NAME = VALUE` and `ref item :>> NAME = VALUE`;
- `item NAME : TYPE { ... }`.

Anything else is rejected with its line number. The generator also checks references, design–function consistency, and each adaptation's `requiredLevel` against its target.

The Syside Automator Python library could replace the built-in parser if application models outgrow the subset. It is not used because it is proprietary, and the generator and its drift test (`lyrical_pkg/applications/myrobot/a3sys_myrobot/test/test_model_sync.py`) must run with open-source software only. See A3Sys 08 §5.6.

The reverse direction is covered by `lyrical_pkg/tools/yaml2sysml.py`. When the content was changed in YAML first, it compares the YAML with what the SysML generates and recommends the SysML changes, element by element, without writing anything. `--proposal FILE` writes the proposed file for review. `--apply` writes the SysML only if the application model (e.g. `A3SysMyRobot.sysml`) is in the tool's canonical layout (`--check-canonical`), so that no hand-written text can be lost. `--new` renders the first SysML file of a new system. Both tools are documented in `doc/A3Sys_09_Applying_A3Sys.md`.

Notes
-----
- Mission phases are generic in `A3SysMetamodel` (`MissionPhaseKind`, without values). Each
  application package specialises it; MyRobot declares `RobotPhaseKind :> MissionPhaseKind` and
  maps PARKED and ARRIVED to the generic roles IDLE and COMPLETED of `PhaseRoleKind`
  (`phaseRoles`); unmapped phases are OPERATING. `DeploymentKind` is application-independent too: DEPLOY_M (mock-ups), DEPLOY_SIL,
  DEPLOY_HIL and DEPLOY_SOI (the system of interest).
- Plan and Execute, anticipation, adaptation, the authority manager and the console are specified
  here. The v1 ROS package does not implement them yet.

Open points
-----------
- **No `satisfy` relation:** CO-04 (project end), CO-05 (integration stages) and the assumptions
  AS-01..AS-08. CO-04 and CO-05 are still verified, through `GrantCoverageReview` and
  `A1MonitoringRun` respectively.
- **Lowest live level:** while A3Sys is running, the level cannot go below L1 (`LowerAdmissible`).
  "Disable" on the console therefore means either lowering to L1 or shutting A3Sys down. The
  OpsCon text should say which.
- **No `verify` of their own:** the stakeholder needs (SN) are covered only through their derived
  system requirements. The assumptions (AS) are not verified in the model.
- **Hard constraints 4 and 5** (human authority P-2, COLREG and crew awareness CO-06) are inputs
  of `HardConstraintsSatisfied`, not computed from the self-model: they come from the anticipator
  and, where present, the configuration verifier. Promotion of dynamic assemblies to VERIFIED in a
  later release (TBD-20) is stated in docs only.
- **Configuration generator and verifier** (OpsCon v3.0 §5.3 b, C-21, C-24, TBD-24): the built-in
  generator, the interfaces, the verdict handling and the mockups are in scope; the constraint-solving
  and search generators and the formal, model-execution and digital-twin verifiers are future work.
  None of them is implemented in `lyrical_pkg` yet.
- **OpsCon diagrams**: Figures 1–4 and 6 are revised for v3 (`doc/OpsCon/fig/A3Sys_v3_*`, TBD-23 closed);
  Figures 5 and 7 are the v2 figures. The model views D22–D24 are new.
