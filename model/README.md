SAS SysML v2 model — version 3.0
==================================

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** SAS - Self-Adapting System
- **File:** `model/README.md` - SysML v2 model, version 3.0 (2026-12-12)
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This directory holds a SysML v2 textual model of the AIRSHIP Awareness, Anticipation and Adaptation
System (SAS) and of the systems it is deployed over. Version 3.0 follows the
[A3Sys OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md) and uses its identifiers (SN, CO, P, AS, S1–S19).
In that model:

- SAS is delivered as a ROS 2 package that provides the A3 capability.
- It covers every A3 provision of the grant agreement (GA-01..GA-21).
- It provides authority levels L0–L5, with enforcement at every effect point.
- It has an independent control console.
- The same package is deployed as SAS-M (laptop with mockups), SAS-S (SAS SIL simulator,
  ArduPlane SITL; not the D5.3 digital twin) and
  SAS-C (HIL/ironbird bench and A-1). SAS-C is kept available but is not deployed within the
  project (CO-04); the full-scale evidence is the L0 replay of the A-1 logs.

Changes from version 2.0 (review [A3Sys 12](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_12_OpsCon_V2_Changes.md)):

- **Configuration labels and adaptation modes** (P-3, P-11, OpsCon Table 10): `ConfigurationLabelKind`
  VERIFIED / NOT_VERIFIED, `AdaptationModeKind` STATIC / DYNAMIC, `LabelAdmissible`,
  `PreApprovalAllowed`, `DynamicAssembly`, `RuntimeOntology`, the `AdaptationModeMachine`, the label
  check in `GuardedEffect` (AU-14), `maxMode` in each deployment configuration.
- **Configuration generator** (C-21, AD-16): the package `ConfigurationGeneration` with
  `ConfigurationGenerator`, the built-in `SelfModelConfigurationGenerator` (capability matching over
  the self-model, part of `SASCore`), two future-work generators (constraint solving, search) and
  a `MockConfigurationGenerator` on SAS-M with scripted assemblies.
- **Hard constraints and configuration verifier** (P-3, AD-13, AD-15): the constraint
  `HardConstraintsSatisfied` (level and ceiling, no FCS change, FCS operability, human authority,
  COLREG and crew awareness, complete dependencies) checked by `CheckHardConstraints` in the
  autonomic cycle, then the optional `VerifyConfiguration` step. The package
  `ConfigurationVerification` defines `ConfigurationVerifier` and three future-work verifiers
  (formal verification, model execution, digital-twin simulation); SAS-M has a
  `MockConfigurationVerifier` with scripted verdicts and craft-model projection.
- **FCS failsafes and internal sensors**: `FcsFailsafe`, `FcsInternalSensors`, failsafe parameters,
  internal-sensor and EKF telemetry, the `AnticipateFailsafe` service (SA-11, AN-10).
- **Secondary companion computer** (C-22): `CompanionComputer`, `HostObserver`, `HostStatusPort`,
  `MIGRATE_NODE` and `FMS_FAILOVER` adaptation kinds, a second host in SAS-M and SAS-S.
- **Console and fault injection** (C-23, CO-12): subsystem and configuration views, the mode on the
  banner, the `Testing::FaultInjector` (enabled on SAS-M and SAS-S, forbidden on A-1 by
  `noFaultInjectionOnSoi`), ground-truth records.
- **Scenarios** S17 (main sensor loss) and S18 (primary computer loss); S8, S12 and S17 flagged
  `detailedOnSil`; new verification cases for dynamic mode, failover, fault injection and A-1 log
  replay.
- New and rewritten requirements: SN-28..32, CO-12, P-11, SA-11/12, AN-10, AD-13/14, AU-13/14,
  CN-06..08, DP-08..10, IF-14..18, PF-06, VV-10..12, AD-15/16; SN-04 and P-3 renamed
  (`verifiedAndDynamicConfigurations`, `verifiedAndNonVerified`), AS-03 renamed
  (`modelsInferredFromDeliverables`).

Additions of 14 December 2026 (hybrid SAS-S, D7.2 Appendix B):

- **Hybrid form of SAS-S**: `SASSilHybridBench` (usage `sasSHybrid`), next to `SASSilBench`,
  the target form through ROS 2, MAVROS and the FCS bridge. ArduPlane SITL flies the JSBSim WIG model,
  and the SAS-M mockups stand in for the rest of the FMS, in one process without ROS 2. Its parts:
  `MavlinkFcsAdapter` with `BatteryCoupling`, `FmsCommandPathMockup`, `EmulatedGcs` and `SilScenarioRunner`.
- **Interfaces**: `MavlinkCompanionPort` and `MavlinkGcsPort` on `ArduPilotSitl`, `MavlinkCompanionLink`,
  `EmulatedGcsLink` (range-based GCS link), and the messages `FcsSensorHealth` (SYS_STATUS, also on
  `FcsTelemetryPort`), `GcsHeartbeat` and `BatteryReset`.
- **Verification**: `SilHybridScenarioTest` in `silCampaign`, with the run matrix S8, S12, S17, S17f and S17b
  (10 runs). The variations S17f and S17b are in the S17 use case. DP-05 and DP-08 are also satisfied by
  `sasSHybrid`. View D25 shows the bench, and T04 lists it. No new requirement: DP-05 already allows
  mockups for the FMS.
- **Open point from the runs**: on a WIG, `reduce_cruise_speed` lowers the craft in ground effect (0.18 m in
  S8 at L5). Its precondition should include a height margin. Not yet changed in the A-1 catalogue.

The generic SAS model is in [`sas/`](sas/). It holds no application content. Each application of SAS has its own folder: the MyRobot example in [`myrobot/`](myrobot/) and the tank example in [`tank/`](tank/). The AIRSHIP A-1 application model stays in [aslab/airship_a3sys](https://github.com/aslab/airship_a3sys).

| File | Package | Contents |
|------|---------|----------|
| `sas/SAS.sysml` | `SAS` | Root of the generic SAS model: imports the SAS packages; no application-specific content |
| `sas/SASConcerns.sysml` | `SASConcerns` | Stakeholders (OpsCon user classes), concern definitions and usages (ISO 42010) |
| `sas/SASRequirements.sysml` | `SASRequirements` | See the identifier table below |
| `sas/SASMetamodel.sysml` | `SASMetamodel` | Status enums, `AuthorityLevel` L0–L5 with `LevelRank` / `Permits`, the SysSelf value layer, the AIRSHIP metamodel, adaptations and catalogue: the generic vocabulary of the self-model |
| `myrobot/SASMyRobot.sysml`, `myrobot/SASMyRobotApplication.sysml` | `SASMyRobot`, `SASMyRobotApplication` | The MyRobot example (A3Sys 09), after the SysSelf article: self-model content (source of `demos/myrobot/sas_myrobot/config/models/my_robot_*.yaml`) and application interface. Single-file export with the System and Views packages: `myrobot/export/SASMyRobot_v3.sysml` |
| `myrobot/SASMyRobotSystem.sysml` | `SASMyRobotSystem` | MyRobot in full: items, ports and parts of the robot (LiDAR on PDU port 3, RGB-D camera, `pointcloud_to_laserscan`, AMCL, active and shadow Nav2, base, PDU, battery, mission manager, operator link); the application with its LiDAR scan and battery observers, range evaluator and ROS adapter; MyRobot supervised by SAS; the SAS-M laptop with the RobotWorld mockup; state machines of the robot phases, navigation design and goal; observation, range evaluation and adaptation cycle. Hand-written; not read by the YAML tools |
| `myrobot/SASMyRobotViews.sysml`, `myrobot/views/` | `SASMyRobotViews` | Views MR01–MR11 of the MyRobot example, with PlantUML renders (`.puml`, `.svg`, `.png`) drawn after them. See [`myrobot/views/README.md`](myrobot/views/README.md) |
| `tank/SASTank.sysml`, `tank/SASTankApplication.sysml` | `SASTank`, `SASTankApplication` | The tank example: temperature control with three redundant controllers (MPC, LQR, PID). Self-model content (source of `demos/tank/sas_tank/config/models/tank_*.yaml`) and application interface. Single-file export with the System and Views packages: `tank/export/SASTank_v3.sysml` |
| `tank/SASTankSystem.sysml` | `SASTankSystem` | The tank system itself: items, ports, parts (tank, sensor, heater with safety cutout, MPC/LQR/PID controllers, switch, coordinator, console), the supervision context that wires it to `SASCore`, and the behaviour (control period, controller computation, `observe_state()`, state machines, adaptation cycle). Hand-written; not read by the YAML tools |
| `tank/SASTankViews.sysml`, `tank/views/` | `SASTankViews` | Views TK01–TK13 of the tank example, with PlantUML renders (`.puml`, `.svg`, `.png`) drawn after them. See [`tank/views/README.md`](tank/views/README.md) |
| `sas/SASArchitecture.sysml` | `SASArchitecture` | Messages (level-stamped outputs), ports, interfaces, SAS core (observers, metacontroller, anticipator, authority manager, effect points) and the application interface (`Application`), console, release package and deployment configuration, AIRSHIP systems, mockups, deployments `sasM`, `sasS`, `sasCHil`, `sasC` |
| `sas/SASBehavior.sysml` | `SASBehavior` | Guarded MAPE-K cycle (with dynamic assembly in DYNAMIC mode), enforcement guard with label check, authority-level and adaptation-mode state machines, SAS lifecycle, status machines, services (readiness, trajectory validation, power demand, replay, failsafe anticipation, fault injection) |
| `sas/SASScenarios.sysml` | `SASScenarios` | Use cases, scenarios S1–S19, sequences for S3 (OpsCon Fig. 7) and S13 |
| `sas/SASVerification.sysml` | `SASVerification` | Verification cases per deployment and campaigns (mockup CI incl. dynamic mode, failover, fault injection and A-1 log replay; SIL; HIL and A-1 if deployed; release audits) |
| `sas/SASTraceability.sysml` | `SASTraceability` | `satisfy` relationships from requirements to deployment elements and campaigns |
| `sas/SASViews.sysml` | `SASViews` | Viewpoints, view definitions, diagrams D01–D25 and tables T01–T05. Renders in [`sas/views/`](sas/views/README.md): PlantUML diagrams and Markdown tables, partly generated from the model by `generate.py` |

The requirement identifiers in `SASRequirements.sysml` are:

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
[`sas/SASViews.sysml`](sas/SASViews.sysml),
[`myrobot/SASMyRobotViews.sysml`](myrobot/SASMyRobotViews.sysml) and [`tank/SASTankViews.sysml`](tank/SASTankViews.sysml).
The view usage is typed by a view definition of `SASViews` (or a standard one) and exposes the model
elements it shows. No SysML v2 renderer is installed, so each PNG and SVG is a PlantUML drawing
(`.puml`) made after its view, and each `.drawio` file is converted from the SVG by
[`tools/puml2drawio.py`](../tools/puml2drawio.py). The tables T01–T04 are Markdown, generated from the model by
[`sas/views/generate.py`](sas/views/generate.py). Views without a render are shown by the model only.

| Image | SysML view | View definition | Other files |
|---|---|---|---|
| [D01_stakeholders.png](sas/views/D01_stakeholders.png) | `SASViews::Diagrams::'D01 Stakeholders and Concerns'` | `StakeholderConcernView` | [svg](sas/views/D01_stakeholders.svg), [drawio](sas/views/D01_stakeholders.drawio), [puml](sas/views/D01_stakeholders.puml) |
| [D02_requirements.png](sas/views/D02_requirements.png) | `SASViews::Diagrams::'D02 Requirements Tree'` | `RequirementsView` | [svg](sas/views/D02_requirements.svg), [drawio](sas/views/D02_requirements.drawio), [puml](sas/views/D02_requirements.puml) |
| [D03_context.png](sas/views/D03_context.png) | `SASViews::Diagrams::'D03 Operational Context (SAS-C on A-1, OpsCon Figure 1)'` | `OperationalContextView` | [svg](sas/views/D03_context.svg), [drawio](sas/views/D03_context.drawio), [puml](sas/views/D03_context.puml) |
| [D04_deployments.png](sas/views/D04_deployments.png) | `SASViews::Diagrams::'D04 Deployments (OpsCon Figure 4)'` | `DeploymentView` | [svg](sas/views/D04_deployments.svg), [drawio](sas/views/D04_deployments.drawio), [puml](sas/views/D04_deployments.puml) |
| [D05_laptop.png](sas/views/D05_laptop.png) | `SASViews::Diagrams::'D05 SAS-M Laptop'` | `DeploymentView` | [svg](sas/views/D05_laptop.svg), [drawio](sas/views/D05_laptop.drawio), [puml](sas/views/D05_laptop.puml) |
| [D06_sil.png](sas/views/D06_sil.png) | `SASViews::Diagrams::'D06 SAS-S SIL Bench'` | `DeploymentView` | [svg](sas/views/D06_sil.svg), [drawio](sas/views/D06_sil.drawio), [puml](sas/views/D06_sil.puml) |
| [D25_sil_hybrid.png](sas/views/D25_sil_hybrid.png) | `SASViews::Diagrams::'D25 SAS-S Hybrid SIL Bench (ArduPlane SITL and mockups)'` | `DeploymentView` | [svg](sas/views/D25_sil_hybrid.svg), [drawio](sas/views/D25_sil_hybrid.drawio), [puml](sas/views/D25_sil_hybrid.puml) |
| [D07_hil.png](sas/views/D07_hil.png) | `SASViews::Diagrams::'D07 SAS-C HIL / Ironbird Bench'` | `DeploymentView` | [svg](sas/views/D07_hil.svg), [drawio](sas/views/D07_hil.drawio), [puml](sas/views/D07_hil.puml) |
| [D08_core_decomposition.png](sas/views/D08_core_decomposition.png) | `SASViews::Diagrams::'D08 SAS Core Decomposition'` | `PartDecompositionView` | [svg](sas/views/D08_core_decomposition.svg), [drawio](sas/views/D08_core_decomposition.drawio), [puml](sas/views/D08_core_decomposition.puml) |
| [D09_core_interconnection.png](sas/views/D09_core_interconnection.png) | `SASViews::Diagrams::'D09 SAS Core Interconnection and Authority Bus (OpsCon Figure 6)'` | `PartInterconnectionView` | [svg](sas/views/D09_core_interconnection.svg), [drawio](sas/views/D09_core_interconnection.drawio), [puml](sas/views/D09_core_interconnection.puml) |
| [D10_console.png](sas/views/D10_console.png) | `SASViews::Diagrams::'D10 Control Console'` | `PartDecompositionView` | [svg](sas/views/D10_console.svg), [drawio](sas/views/D10_console.drawio), [puml](sas/views/D10_console.puml) |
| [D11_fms.png](sas/views/D11_fms.png) | `SASViews::Diagrams::'D11 FMS and A-1 Interconnection'` | `PartInterconnectionView` | [svg](sas/views/D11_fms.svg), [drawio](sas/views/D11_fms.drawio), [puml](sas/views/D11_fms.puml) |
| [D12_interfaces.png](sas/views/D12_interfaces.png) | `SASViews::Diagrams::'D12 Ports, Interfaces and Messages'` | `InterfaceDefinitionView` | [svg](sas/views/D12_interfaces.svg), [drawio](sas/views/D12_interfaces.drawio), [puml](sas/views/D12_interfaces.puml) |
| [D13_metamodel.png](sas/views/D13_metamodel.png) | `SASViews::Diagrams::'D13 Metamodel and Authority Levels'` | `MetamodelView` | [svg](sas/views/D13_metamodel.svg), [drawio](sas/views/D13_metamodel.drawio), [puml](sas/views/D13_metamodel.puml) |
| [D14_enforcement.png](sas/views/D14_enforcement.png) | `SASViews::Diagrams::'D14 Authority Enforcement (effect points and levels)'` | `AuthorityView` | [svg](sas/views/D14_enforcement.svg), [drawio](sas/views/D14_enforcement.drawio), [puml](sas/views/D14_enforcement.puml) |
| [D15_authority_states.png](sas/views/D15_authority_states.png) | `SASViews::Diagrams::'D15 Authority Level State Machine (OpsCon Figure 5)'` | `AuthorityStateView` | [svg](sas/views/D15_authority_states.svg), [drawio](sas/views/D15_authority_states.drawio), [puml](sas/views/D15_authority_states.puml) |
| [D16_autonomic_cycle.png](sas/views/D16_autonomic_cycle.png) | `SASViews::Diagrams::'D16 Guarded Autonomic Cycle (OpsCon Figure 3)'` | `BehaviorActionFlowView` | [svg](sas/views/D16_autonomic_cycle.svg), [drawio](sas/views/D16_autonomic_cycle.drawio), [puml](sas/views/D16_autonomic_cycle.puml) |
| [D17_guard.png](sas/views/D17_guard.png) | `SASViews::Diagrams::'D17 Enforcement Guard'` | `BehaviorActionFlowView` | [svg](sas/views/D17_guard.svg), [drawio](sas/views/D17_guard.drawio), [puml](sas/views/D17_guard.puml) |
| [D18_lifecycle_status.png](sas/views/D18_lifecycle_status.png) | `SASViews::Diagrams::'D18 SAS Lifecycle and Status Machines'` | `BehaviorStateView` | [svg](sas/views/D18_lifecycle_status.svg), [drawio](sas/views/D18_lifecycle_status.drawio), [puml](sas/views/D18_lifecycle_status.puml) |
| [D19_use_cases.png](sas/views/D19_use_cases.png) | `SASViews::Diagrams::'D19 Use Cases'` | `UseCaseView` | [svg](sas/views/D19_use_cases.svg), [drawio](sas/views/D19_use_cases.drawio), [puml](sas/views/D19_use_cases.puml) |
| [D20_scenarios.png](sas/views/D20_scenarios.png) | `SASViews::Diagrams::'D20 Scenarios S1-S19'` | `ScenarioFlowView` | [svg](sas/views/D20_scenarios.svg), [drawio](sas/views/D20_scenarios.drawio), [puml](sas/views/D20_scenarios.puml) |
| [D21_sequences.png](sas/views/D21_sequences.png) | `SASViews::Diagrams::'D21 Sequences S3 (OpsCon Figure 7) and S13'` | `InteractionSequenceView` | [svg](sas/views/D21_sequences.svg), [drawio](sas/views/D21_sequences.drawio), [puml](sas/views/D21_sequences.puml) |
| [D22_modes_labels.png](sas/views/D22_modes_labels.png) | `SASViews::Diagrams::'D22 Adaptation Modes and Configuration Labels (OpsCon Table 10)'` | `AuthorityView` | [svg](sas/views/D22_modes_labels.svg), [drawio](sas/views/D22_modes_labels.drawio), [puml](sas/views/D22_modes_labels.puml) |
| [D24_generation_verification.png](sas/views/D24_generation_verification.png) | `SASViews::Diagrams::'D24 Configuration Generator and Verifier (built-in, mockups and future work)'` | `PartDecompositionView` | [svg](sas/views/D24_generation_verification.svg), [drawio](sas/views/D24_generation_verification.drawio), [puml](sas/views/D24_generation_verification.puml) |
| [D23_fault_injection.png](sas/views/D23_fault_injection.png) | `SASViews::Diagrams::'D23 Fault Injection (SAS-M and SAS-S)'` | `PartDecompositionView` | [svg](sas/views/D23_fault_injection.svg), [drawio](sas/views/D23_fault_injection.drawio), [puml](sas/views/D23_fault_injection.puml) |
| [T01_requirements.md](sas/views/T01_requirements.md) (table) | `SASViews::Diagrams::'T01 Requirements Table'` | `RequirementsTableView` | generated by [`generate.py`](sas/views/generate.py) |
| [T02_traceability.md](sas/views/T02_traceability.md) (table) | `SASViews::Diagrams::'T02 Requirement Satisfaction and Verification'` | `TraceabilityView` | generated by [`generate.py`](sas/views/generate.py) |
| [T03_grant_coverage.md](sas/views/T03_grant_coverage.md) (table) | `SASViews::Diagrams::'T03 Grant Agreement Coverage (OpsCon Appendix D)'` | `GrantCoverageView` | generated by [`generate.py`](sas/views/generate.py) |
| [T04_deployments.md](sas/views/T04_deployments.md) (table) | `SASViews::Diagrams::'T04 Deployment Ceilings, Modes and Fault Injection (OpsCon Table 9)'` | `DeploymentTableView` | generated by [`generate.py`](sas/views/generate.py) |
| (no render) | `SASViews::Diagrams::'T05 Complete Model (textual)'` | `(none)` | |
| [MR01_context.png](myrobot/views/MR01_context.png) | `SASMyRobotViews::Diagrams::'MR01 MyRobot Supervision Context'` | `OperationalContextView` | [svg](myrobot/views/MR01_context.svg), [drawio](myrobot/views/MR01_context.drawio), [puml](myrobot/views/MR01_context.puml) |
| [MR02_navigation.png](myrobot/views/MR02_navigation.png) | `SASMyRobotViews::Diagrams::'MR02 Robot Navigation Pipelines'` | `PartInterconnectionView` | [svg](myrobot/views/MR02_navigation.svg), [drawio](myrobot/views/MR02_navigation.drawio), [puml](myrobot/views/MR02_navigation.puml) |
| [MR03_application.png](myrobot/views/MR03_application.png) | `SASMyRobotViews::Diagrams::'MR03 MyRobot Application Decomposition'` | `PartDecompositionView` | [svg](myrobot/views/MR03_application.svg), [drawio](myrobot/views/MR03_application.drawio), [puml](myrobot/views/MR03_application.puml) |
| [MR04_laptop.png](myrobot/views/MR04_laptop.png) | `SASMyRobotViews::Diagrams::'MR04 SAS-M of MyRobot'` | `PartInterconnectionView` | [svg](myrobot/views/MR04_laptop.svg), [drawio](myrobot/views/MR04_laptop.drawio), [puml](myrobot/views/MR04_laptop.puml) |
| [MR05_selfmodel.png](myrobot/views/MR05_selfmodel.png) | `SASMyRobotViews::Diagrams::'MR05 MyRobot Self-Model'` | `MetamodelView` | [svg](myrobot/views/MR05_selfmodel.svg), [drawio](myrobot/views/MR05_selfmodel.drawio), [puml](myrobot/views/MR05_selfmodel.puml) |
| [MR06_catalogue.png](myrobot/views/MR06_catalogue.png) | `SASMyRobotViews::Diagrams::'MR06 MyRobot Catalogue of Adaptations'` | `MetamodelView` | [svg](myrobot/views/MR06_catalogue.svg), [drawio](myrobot/views/MR06_catalogue.drawio), [puml](myrobot/views/MR06_catalogue.puml) |
| [MR07_phases.png](myrobot/views/MR07_phases.png) | `SASMyRobotViews::Diagrams::'MR07 Robot Phases'` | `BehaviorStateView` | [svg](myrobot/views/MR07_phases.svg), [drawio](myrobot/views/MR07_phases.drawio), [puml](myrobot/views/MR07_phases.puml) |
| [MR08_navigation_design.png](myrobot/views/MR08_navigation_design.png) | `SASMyRobotViews::Diagrams::'MR08 Navigation Design (R2, R2t)'` | `BehaviorStateView` | [svg](myrobot/views/MR08_navigation_design.svg), [drawio](myrobot/views/MR08_navigation_design.drawio), [puml](myrobot/views/MR08_navigation_design.puml) |
| [MR09_goal.png](myrobot/views/MR09_goal.png) | `SASMyRobotViews::Diagrams::'MR09 Goal and Safe Waypoint (R3, R4)'` | `BehaviorStateView` | [svg](myrobot/views/MR09_goal.svg), [drawio](myrobot/views/MR09_goal.drawio), [puml](myrobot/views/MR09_goal.puml) |
| [MR10_observe_evaluate.png](myrobot/views/MR10_observe_evaluate.png) | `SASMyRobotViews::Diagrams::'MR10 Observation and Range Evaluation'` | `BehaviorActionFlowView` | [svg](myrobot/views/MR10_observe_evaluate.svg), [drawio](myrobot/views/MR10_observe_evaluate.drawio), [puml](myrobot/views/MR10_observe_evaluate.puml) |
| [MR11_adaptation_cycle.png](myrobot/views/MR11_adaptation_cycle.png) | `SASMyRobotViews::Diagrams::'MR11 MyRobot Adaptation Cycle'` | `BehaviorActionFlowView` | [svg](myrobot/views/MR11_adaptation_cycle.svg), [drawio](myrobot/views/MR11_adaptation_cycle.drawio), [puml](myrobot/views/MR11_adaptation_cycle.puml) |
| [TK01_context.png](tank/views/TK01_context.png) | `SASTankViews::Diagrams::'TK01 Tank Supervision Context'` | `OperationalContextView` | [svg](tank/views/TK01_context.svg), [drawio](tank/views/TK01_context.drawio), [puml](tank/views/TK01_context.puml) |
| [TK02_decomposition.png](tank/views/TK02_decomposition.png) | `SASTankViews::Diagrams::'TK02 Tank System Decomposition'` | `PartDecompositionView` | [svg](tank/views/TK02_decomposition.svg), [drawio](tank/views/TK02_decomposition.drawio), [puml](tank/views/TK02_decomposition.puml) |
| [TK03_control_loop.png](tank/views/TK03_control_loop.png) | `SASTankViews::Diagrams::'TK03 Control Loop Interconnection'` | `PartInterconnectionView` | [svg](tank/views/TK03_control_loop.svg), [drawio](tank/views/TK03_control_loop.drawio), [puml](tank/views/TK03_control_loop.puml) |
| (no render) | `SASTankViews::Diagrams::'TK04 Items and Ports'` | `InterfaceDefinitionView` | |
| [TK05_selfmodel.png](tank/views/TK05_selfmodel.png) | `SASTankViews::Diagrams::'TK05 Self-Model'` | `MetamodelView` | [svg](tank/views/TK05_selfmodel.svg), [drawio](tank/views/TK05_selfmodel.drawio), [puml](tank/views/TK05_selfmodel.puml) |
| (no render) | `SASTankViews::Diagrams::'TK06 Application Interface'` | `PartDecompositionView` | |
| [TK07_control_period.png](tank/views/TK07_control_period.png) | `SASTankViews::Diagrams::'TK07 Control Period'` | `BehaviorActionFlowView` | [svg](tank/views/TK07_control_period.svg), [drawio](tank/views/TK07_control_period.drawio), [puml](tank/views/TK07_control_period.puml) |
| [TK08_controller_computation.png](tank/views/TK08_controller_computation.png) | `SASTankViews::Diagrams::'TK08 Controller Computation and Faults'` | `BehaviorActionFlowView` | [svg](tank/views/TK08_controller_computation.svg), [drawio](tank/views/TK08_controller_computation.drawio), [puml](tank/views/TK08_controller_computation.puml) |
| [TK09_component_states.png](tank/views/TK09_component_states.png) | `SASTankViews::Diagrams::'TK09 observe_state'` | `BehaviorStateView` | [svg](tank/views/TK09_component_states.svg), [drawio](tank/views/TK09_component_states.drawio), [puml](tank/views/TK09_component_states.puml) |
| [TK09_observe_state.png](tank/views/TK09_observe_state.png) | `SASTankViews::Diagrams::'TK09 observe_state'` | `BehaviorStateView` | [svg](tank/views/TK09_observe_state.svg), [drawio](tank/views/TK09_observe_state.drawio), [puml](tank/views/TK09_observe_state.puml) |
| [TK10_availability.png](tank/views/TK10_availability.png) | `SASTankViews::Diagrams::'TK10 Controller Availability and Demotion'` | `BehaviorStateView` | [svg](tank/views/TK10_availability.svg), [drawio](tank/views/TK10_availability.drawio), [puml](tank/views/TK10_availability.puml) |
| [TK11_control_configuration.png](tank/views/TK11_control_configuration.png) | `SASTankViews::Diagrams::'TK11 Temperature Control Configuration'` | `BehaviorStateView` | [svg](tank/views/TK11_control_configuration.svg), [drawio](tank/views/TK11_control_configuration.drawio), [puml](tank/views/TK11_control_configuration.puml) |
| [TK12_phases_cutout.png](tank/views/TK12_phases_cutout.png) | `SASTankViews::Diagrams::'TK12 Process Phases and Heater Cutout'` | `BehaviorStateView` | [svg](tank/views/TK12_phases_cutout.svg), [drawio](tank/views/TK12_phases_cutout.drawio), [puml](tank/views/TK12_phases_cutout.puml) |
| [TK13_adaptation_cycle.png](tank/views/TK13_adaptation_cycle.png) | `SASTankViews::Diagrams::'TK13 Tank Adaptation Cycle'` | `BehaviorActionFlowView` | [svg](tank/views/TK13_adaptation_cycle.svg), [drawio](tank/views/TK13_adaptation_cycle.drawio), [puml](tank/views/TK13_adaptation_cycle.puml) |

The exports
-----------
[`sas/export/`](sas/export/) holds the following files:

- **`SAS_v3.sysml`**: the single-file export of the generic SAS model, for tools that import a
  single file (e.g. CATIA Magic). The frozen models v1 and v2 (`AirShip_A3Sys_v1/v2.sysml`) stay in
  aslab/airship_a3sys.

Each application also has a self-contained single-file export, with the generic SAS packages and
all four packages of the application (self-model, application interface, System and Views):

| Export | Root package | Application packages |
|--------|--------------|----------------------|
| [`myrobot/export/SASMyRobot_v3.sysml`](myrobot/export/) | `SASMyRobot_v3` | `SASMyRobot`, `SASMyRobotApplication`, `SASMyRobotSystem`, `SASMyRobotViews` |
| [`tank/export/SASTank_v3.sysml`](tank/export/) | `SASTank_v3` | `SASTank`, `SASTankApplication`, `SASTankSystem`, `SASTankViews` |

Regenerate the exports after every change (all three by default, or name the targets `sas`,
`myrobot`, `tank`):

```sh
python3 model/sas/export/build_single_file.py
python3 model/sas/export/build_single_file.py tank      # one export only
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
Each application model is the **source** of its SAS self-model. For MyRobot (the default of the tools), `SASMyRobot::MyRobotApplicationModel` (`model/myrobot/SASMyRobot.sysml`) generates the configuration items `demos/myrobot/sas_myrobot/config/models/my_robot_application_model.yaml` and `my_robot_catalogue.yaml`; Tank is `SASTank::TankApplicationModel` (pass `--model`, `--definition` and `--output-dir`). Edit the SysML, never the YAML. From the repository root (after a colcon build, `ros2 run sas_model_tools sas_sysml2yaml` runs the same tool):

```sh
python3 sas_model_tools/sas_model_tools/sysml2yaml.py            # regenerate both YAML files
python3 sas_model_tools/sas_model_tools/sysml2yaml.py --check    # exit 1 if a committed file differs in content
ros2 run sas sas_release demos/myrobot/sas_myrobot/config --write   # refresh the release manifest
python3 model/sas/export/build_single_file.py         # refresh the single-file exports
```

The generator uses a built-in, open-source parser of the restricted SysML subset that application models are written in:

- `doc` comments;
- `attribute NAME : TYPE = VALUE`;
- `attribute :>> NAME = VALUE` and `ref item :>> NAME = VALUE`;
- `item NAME : TYPE { ... }`.

Anything else is rejected with its line number. The generator also checks references, design–function consistency, and each adaptation's `requiredLevel` against its target.

The Syside Automator Python library could replace the built-in parser if application models outgrow the subset. It is not used because it is proprietary, and the generator and its drift test (`demos/myrobot/sas_myrobot/test/test_model_sync.py`) must run with open-source software only. See A3Sys 08 §5.6.

The reverse direction is covered by `sas_model_tools.yaml2sysml`. When the content was changed in YAML first, it compares the YAML with what the SysML generates and recommends the SysML changes, element by element, without writing anything. `--proposal FILE` writes the proposed file for review. `--apply` writes the SysML only if the application model (e.g. `SASMyRobot.sysml`) is in the tool's canonical layout (`--check-canonical`), so that no hand-written text can be lost. `--new` renders the first SysML file of a new system. Both tools are documented in `doc/A3Sys_09_Applying_A3Sys.md` of aslab/airship_a3sys.

Notes
-----
- Mission phases are generic in `SASMetamodel` (`MissionPhaseKind`, without values). Each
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
- **Lowest live level:** while SAS is running, the level cannot go below L1 (`LowerAdmissible`).
  "Disable" on the console therefore means either lowering to L1 or shutting SAS down. The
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
  None of them is implemented in the SAS packages yet.
- **OpsCon diagrams**: Figures 1–4 and 6 are revised for v3 (`doc/OpsCon/fig/A3Sys_v3_*`, TBD-23 closed);
  Figures 5 and 7 are the v2 figures. The model views D22–D24 are new.
