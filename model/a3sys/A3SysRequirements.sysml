/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysRequirements.sysml - package A3SysRequirements
 * Baseline: A3Sys OpsCon v3.0, sections 4.5, 5.2, Appendices A and D
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysRequirements {
    doc
    /*
     * Requirements of A3Sys (model v3.0, OpsCon v3.0).
     *
     * Sources and identifiers:
     *   GA-xx  grant agreement provisions (DoA as amended by amendment 7; OpsCon Appendix D)
     *   SN-xx  candidate stakeholder needs (OpsCon Appendix A, same identifiers and text)
     *   CO-xx  constraints (OpsCon 4.5, same identifiers)
     *   P-x    operational policies (OpsCon 5.2, same identifiers)
     *   AS-xx  assumptions to be validated (OpsCon 4.5, same identifiers)
     * Derived system requirements (candidate SyRS content, model identifiers):
     *   SA self-awareness  AN anticipation  AD adaptation  AU authority  CN console
     *   DP deployment      IF interfaces    PF performance VV verification
     * Derivation connections link GA -> SN and SN -> system requirements.
     */

    private import ScalarValues::*;
    private import ISQ::DurationValue;
    private import A3SysConcerns::*;
    private import A3SysMetamodel::AuthorityLevel;
    private import A3SysMetamodel::LevelRank;

    /* ======================================================================================== */
    /* Requirement definitions                                                                  */
    /* ======================================================================================== */

    requirement def A3SysRequirement {
        doc /* Base definition of all A3Sys requirements. */
        subject system;
    }
    requirement def GrantProvision :> A3SysRequirement { doc /* Provision of the AIRSHIP grant agreement (DoA). */ }
    requirement def StakeholderNeed :> A3SysRequirement;
    requirement def DesignConstraint :> A3SysRequirement;
    requirement def OperationalPolicy :> A3SysRequirement;
    requirement def Assumption :> A3SysRequirement { doc /* Assumption the concept relies on; to be validated during development. */ }
    requirement def FunctionalRequirement :> A3SysRequirement;
    requirement def InterfaceRequirement :> A3SysRequirement;
    requirement def PerformanceRequirement :> A3SysRequirement;
    requirement def VerificationRequirement :> A3SysRequirement;

    /* ======================================================================================== */
    package GrantAgreement {
        doc /* A3 provisions of the AIRSHIP grant agreement (OpsCon Appendix D, Table 14). */

        requirement <'GA-01'> conceptSelfAwareness : GrantProvision {
            doc /* Concept: know the state of all hardware and software components and how well they fulfil their functions, and reason over them. */
            frame selfAwareness; frame grantCoverage;
        }
        requirement <'GA-02'> conceptFailureManagement : GrantProvision {
            doc /* Concept: failure detection, isolation, diagnosis and management. */
            frame selfAwareness; frame adaptation; frame grantCoverage;
        }
        requirement <'GA-03'> conceptReconfiguration : GrantProvision {
            doc /* Concept: autonomous reconfiguration of hardware and software. */
            frame adaptation; frame grantCoverage;
        }
        requirement <'GA-04'> conceptTaskReconfiguration : GrantProvision {
            doc /* Concept: task reconfiguration and redefinition of strategies; optimisation or reorganisation of internal processes. */
            frame adaptation; frame missionAchievement; frame grantCoverage;
        }
        requirement <'GA-05'> conceptMetaController : GrantProvision {
            doc /* Concept: meta-controller closing the autonomy loop with system requirements as reference; adaptation bounded by the meta-model. */
            frame adaptation; frame modelTraceability; frame grantCoverage;
        }
        requirement <'GA-06'> t72EngineeringModels : GrantProvision {
            doc /* T7.2 item 1: structural/functional system representations based on the engineering models (MBSE). */
            frame modelTraceability; frame grantCoverage;
        }
        requirement <'GA-07'> t72Observers : GrantProvision {
            doc /* T7.2 item 2: observers and instrumentation software that monitor the system state and update the representations. */
            frame selfAwareness; frame grantCoverage;
        }
        requirement <'GA-08'> t72Reasoning : GrantProvision {
            doc /* T7.2 item 3: use of reasoning engines for state inferences and adaptation actions to the observed environmental situation. */
            frame selfAwareness; frame adaptation; frame grantCoverage;
        }
        requirement <'GA-09'> t73Anticipation : GrantProvision {
            doc /* T7.3: anticipation engines projecting future states of craft and environment; derive adaptations; use the T7.2 reasoners. */
            frame anticipation; frame grantCoverage;
        }
        requirement <'GA-10'> t731SenseAndAvoid : GrantProvision {
            doc /* T7.3.1 Sense and avoid (lead INESC TEC): avoidance methods using T6.4 awareness and re-planning. */
            frame safety; frame adaptation; frame grantCoverage;
        }
        requirement <'GA-11'> t732PowerDemands : GrantProvision {
            doc /* T7.3.2 Power demands: power needed in WIG user scenarios, estimated by simulation, fed to T4.1/T4.2. */
            frame powerDemand; frame anticipation; frame grantCoverage;
        }
        requirement <'GA-12'> t733FailureAvoidance : GrantProvision {
            doc /* T7.3.3 Failure avoidance: strategies based on system and environment awareness and deep model-based reasoners. */
            frame adaptation; frame safety; frame grantCoverage;
        }
        requirement <'GA-13'> t71TrajectoryValidation : GrantProvision {
            doc /* T7.1 (c): validation of trajectories against self and situation status. */
            frame anticipation; frame interoperability; frame grantCoverage;
        }
        requirement <'GA-14'> t64SituationalAwareness : GrantProvision {
            doc /* T6.4: WIG-centred situational awareness model as input to WP7. */
            frame interoperability; frame grantCoverage;
        }
        requirement <'GA-15'> t53SilHil : GrantProvision {
            doc /* T5.3: testing in simple simulation, digital twins and hardware. */
            frame testability; frame grantCoverage;
        }
        requirement <'GA-16'> t54SupervisoryInterfaces : GrantProvision {
            doc /* T5.4 (lead Trisolaris): mission monitoring, energy status, fault detection and handling, emergency returns. */
            frame interoperability; frame explainability; frame grantCoverage;
        }
        requirement <'GA-17'> t83LaboratoryTesting : GrantProvision {
            doc /* T8.3: laboratory tests of the full-size model, including mission management and operation monitoring. Coverage partial: A3Sys-C available and L0 replay of A-1 logs; residual gap to be confirmed by the coordinator (CO-04). */
            frame testability; frame grantCoverage;
        }
        requirement <'GA-18'> t84FieldDemo : GrantProvision {
            doc /* T8.4 / Milestone 7: real-life demonstration of the drone's capabilities. Coverage partial: A3Sys-C available for deployment; A3Sys not part of the field demonstration; residual gap to be confirmed by the coordinator (CO-04). */
            frame testability; frame grantCoverage;
        }
        requirement <'GA-19'> d72Report : GrantProvision {
            doc /* D7.2 (M48): strategies on meta-control of the WIG vehicle and results on the simulation of its behaviour. */
            frame testability; frame grantCoverage;
        }
        requirement <'GA-20'> risk5Simulation : GrantProvision {
            doc /* Risk 5: simulations too computationally expensive; mitigation by simplified models. */
            frame computationalFeasibility; frame grantCoverage;
        }
        requirement <'GA-21'> risk6Integration : GrantProvision {
            doc /* Risk 6: hardware/software integration issues; mitigation by interface compliance and incremental integration. */
            frame interoperability; frame independentDevelopment; frame grantCoverage;
        }
    }

    /* ======================================================================================== */
    package StakeholderNeeds {
        doc /* Candidate stakeholder needs, OpsCon Appendix A (identifiers and text unchanged). */

        requirement <'SN-01'> runtimeModel : StakeholderNeed {
            doc /* The A3Sys shall maintain a run-time model of the craft's components, capabilities, goals and stakeholder values, derived from the engineering models. */
            frame selfAwareness; frame modelTraceability;
        }
        requirement <'SN-02'> detectProblems : StakeholderNeed {
            doc /* The A3Sys shall detect unavailable components and underperforming capabilities from autonomy-stack diagnostics, AiG, battery and FCS telemetry. */
            frame selfAwareness;
        }
        requirement <'SN-03'> identifyImpact : StakeholderNeed {
            doc /* The A3Sys shall identify, for each detected problem, the affected capabilities, goals and stakeholder values. */
            frame selfAwareness; frame explainability;
        }
        requirement <'SN-04'> verifiedAndDynamicConfigurations : StakeholderNeed {
            doc /* The A3Sys shall select only VERIFIED configurations in STATIC mode, and VERIFIED or NOT-VERIFIED configurations within the hard constraints in DYNAMIC mode. */
            frame adaptation; frame safety;
        }
        requirement <'SN-05'> reportNoAlternative : StakeholderNeed {
            doc /* The A3Sys shall report explicitly when no alternative is found. */
            frame explainability;
        }
        requirement <'SN-06'> projectStates : StakeholderNeed {
            doc /* The A3Sys shall project the states of the craft and the environment and predict mission-level degradations from metric and environment trends. */
            frame anticipation;
        }
        requirement <'SN-07'> levelsAndCeiling : StakeholderNeed {
            doc /* The A3Sys shall provide the authority levels L0-L5 in each deployment variant and shall act only at the current level, never above the ceiling of the deployment configuration. */
            frame authorityControl;
        }
        requirement <'SN-08'> noActuatorPath : StakeholderNeed {
            doc /* The A3Sys shall have no direct path to actuators and shall not change FCS software or parameters. */
            frame safety; frame humanAuthority;
        }
        requirement <'SN-09'> failureIsolation : StakeholderNeed {
            doc /* A failure of the A3Sys shall not affect the autonomy stack, the FCS or the RPIC. */
            frame safety;
        }
        requirement <'SN-10'> logging : StakeholderNeed {
            doc /* The A3Sys shall log all assessments, decisions, value changes and authority-level changes, stamped with the level in force and with time-stamps synchronised to craft logs. */
            frame explainability; frame testability;
        }
        requirement <'SN-11'> deterministicReplay : StakeholderNeed {
            doc /* The A3Sys shall reproduce its decisions deterministically from logs. */
            frame testability;
        }
        requirement <'SN-12'> ros2OnFms : StakeholderNeed {
            doc /* The A3Sys shall run on ROS 2 Humble on the FMS within an agreed compute budget. */
            frame computationalFeasibility; frame interoperability;
        }
        requirement <'SN-13'> independentRelease : StakeholderNeed {
            doc /* The A3Sys package shall be developed, versioned, tested and released independently of the other AIRSHIP elements, and interact with them only through defined interfaces. */
            frame independentDevelopment;
        }
        requirement <'SN-14'> setAndLowerLevel : StakeholderNeed {
            doc /* The A3Sys operator shall be able to set the authority level within the ceiling, and anyone in the crew chain shall be able to have A3Sys lowered or disabled at any time. */
            frame authorityControl; frame humanAuthority;
        }
        requirement <'SN-15'> rosPackageCoverage : StakeholderNeed {
            doc /* The A3Sys shall be delivered as a ROS 2 package covering every A3 provision of the grant agreement. */
            frame grantCoverage; frame deployability;
        }
        requirement <'SN-16'> pervasiveEnforcement : StakeholderNeed {
            doc /* Every part of the A3Sys that can produce an effect outside it shall check the current authority level before acting; the A3Sys shall fall to a lower level on a stale or inconsistent level, an enforcement violation or an internal fault. */
            frame authorityControl; frame safety;
        }
        requirement <'SN-17'> neverSelfRaise : StakeholderNeed {
            doc /* The A3Sys shall never raise its own authority level. */
            frame authorityControl; frame humanAuthority;
        }
        requirement <'SN-18'> threeDeployments : StakeholderNeed {
            doc /* The A3Sys shall be deployable as A3Sys-M, A3Sys-S and A3Sys-C from the same code, with all L0-L5 capabilities in each. */
            frame deployability;
        }
        requirement <'SN-19'> laptopMockup : StakeholderNeed {
            doc /* A3Sys-M shall run on a single Linux laptop with no external elements and with no AIRSHIP software other than interface definitions and the self-model content. */
            frame testability; frame independentDevelopment;
        }
        requirement <'SN-20'> openSourceOnly : StakeholderNeed {
            doc /* The A3Sys and A3Sys-M shall use only open-source third-party software. */
            frame openness;
        }
        requirement <'SN-21'> pythonNewCode : StakeholderNeed {
            doc /* New A3Sys code shall be written in Python unless another language is required; existing open-source tools in any language may be reused. */
            frame openness;
        }
        requirement <'SN-22'> controlConsole : StakeholderNeed {
            doc /* The A3Sys shall provide an independent graphical control console in which the current authority level, the ceiling and the adaptation mode are permanently and conspicuously shown, with views of the status of all subsystems and configurations. */
            frame authorityControl; frame explainability;
        }
        requirement <'SN-23'> integrationInterfaces : StakeholderNeed {
            doc /* The A3Sys shall provide interfaces for its integration with the FMS, the FCS and the GCS (and the T5.4 supervisory interface). */
            frame interoperability;
        }
        requirement <'SN-24'> trajectoryValidation : StakeholderNeed {
            doc /* The A3Sys shall validate trajectories and missions requested by guidance against the self-model and the anticipations. */
            frame anticipation; frame interoperability;
        }
        requirement <'SN-25'> powerDemandEstimation : StakeholderNeed {
            doc /* The A3Sys shall estimate the power demand of WIG mission phases, on line for anticipation and off line for scenario studies. */
            frame powerDemand; frame anticipation;
        }
        requirement <'SN-26'> senseAndAvoidSupport : StakeholderNeed {
            doc /* The A3Sys shall support sense and avoid by monitoring obstacle-detection and avoidance capability against speed and situation and adapting the detection configuration. */
            frame safety; frame adaptation;
        }
        requirement <'SN-27'> failureAvoidance : StakeholderNeed {
            doc /* The A3Sys shall implement failure-avoidance strategies based on system and environment awareness and model-based reasoning. */
            frame adaptation; frame safety;
        }
        requirement <'SN-28'> adaptationModes : StakeholderNeed {
            doc /* The A3Sys shall label every configuration VERIFIED or NOT-VERIFIED, shall provide STATIC and DYNAMIC adaptation modes within the highest mode of the deployment configuration, shall keep dynamic assemblies in a run-time ontology separate from the release ontology, and shall fall to STATIC on any fault. */
            frame adaptation; frame safety; frame authorityControl;
        }
        requirement <'SN-29'> faultInjection : StakeholderNeed {
            doc /* The A3Sys shall provide fault injection on A3Sys-M and A3Sys-S, interactively and from scenario files, logged as ground truth, and shall not provide it in the A-1 deployment configuration. */
            frame testability; frame safety;
        }
        requirement <'SN-30'> companionComputers : StakeholderNeed {
            doc /* The A3Sys shall model the companion computers and the allocation of nodes to them, and shall support FMS failover and node migration as adaptations. */
            frame adaptation; frame selfAwareness;
        }
        requirement <'SN-31'> fcsFailsafes : StakeholderNeed {
            doc /* The A3Sys shall model the FCS failsafes, anticipate when they will fire, and never conflict with them. */
            frame humanAuthority; frame anticipation; frame safety;
        }
        requirement <'SN-32'> a1LogReplay : StakeholderNeed {
            doc /* The A3Sys shall replay the A-1 monitoring-mode logs at L0. */
            frame testability; frame grantCoverage;
        }
    }

    /* ======================================================================================== */
    package Constraints {
        doc /* Constraints, OpsCon 4.5 (identifiers unchanged). */

        requirement <'CO-01'> noDirectActuation : DesignConstraint {
            doc /* No direct path to actuators; vehicle motion affected only at L5, through the FMS command path, where it exists and the ceiling permits (disconnected on A-1 under the current arrangement). */
            frame safety; frame humanAuthority;
        }
        requirement <'CO-02'> ros2Interfaces : DesignConstraint {
            doc /* ROS 2 Humble; interaction with AIRSHIP software only through defined ROS 2 interfaces and logs. */
            frame interoperability;
        }
        requirement <'CO-03'> noFcsChange : DesignConstraint {
            doc /* A3Sys shall not modify FCS software or parameters. */
            frame safety;
        }
        requirement <'CO-04'> projectEnd : DesignConstraint {
            doc /* Results available by the end of the project (31 December 2026), reported in D7.2 (M48). A3Sys is not tested or deployed on A-1: work in simulation (A3Sys-M, A3Sys-S) plus L0 replay of A-1 logs; A3Sys-C shall be available for deployment if required. */
            frame grantCoverage;
        }
        requirement <'CO-05'> integrationStages : DesignConstraint {
            doc /* If A3Sys-C is deployed: releases for a craft pass the applicable D3.3 integration stages and are recorded (tag and deployment configuration) in the audited baseline before installation on A-1. */
            frame safety; frame testability;
        }
        requirement <'CO-06'> noSituationalDegradation : DesignConstraint {
            doc /* A3Sys information shown to the crew must not degrade situational awareness or COLREG compliance. */
            frame operatorWorkload;
        }
        requirement <'CO-07'> independentLifecycle : DesignConstraint {
            doc /* Own repository, versioning, releases, tests and schedule; no AIRSHIP element depends on A3Sys; A3Sys depends on them only through published interfaces. */
            frame independentDevelopment;
        }
        requirement <'CO-08'> openSource : DesignConstraint {
            doc /* Only open-source third-party software for the A3Sys package and A3Sys-M; systems A3Sys-S/C run over (e.g. X-Plane 12) are not A3Sys dependencies. */
            frame openness;
        }
        requirement <'CO-09'> pythonWhenPossible : DesignConstraint {
            doc /* New code in Python, for uniformity with the AIRSHIP software, when nothing else requires another language (e.g. interface definitions, bridges, reasoner rules, shell scripts for setup, launch and containers); existing open-source tools (e.g. Java OWL reasoners, ASP solvers) reused when they help. */
            frame openness;
        }
        requirement <'CO-10'> laptopOffline : DesignConstraint {
            doc /* A3Sys-M on a single Linux laptop: no network, no external hardware, no AIRSHIP software other than interface definitions and self-model content, no simulator. */
            frame testability; frame independentDevelopment;
        }
        requirement <'CO-11'> independentConsole : DesignConstraint {
            doc /* The console is independent of the GCS and the T5.4 interface; A3Sys keeps operating (within fail-low rules) if the console is closed or lost; scenarios and fault injection are also available without the console. */
            frame authorityControl; frame interoperability;
        }
        requirement <'CO-12'> noFaultInjectionOnA1 : DesignConstraint {
            doc /* Fault injection shall not be available in the A-1 deployment configuration; on the HIL/ironbird bench only if a deployment of A3Sys-C is requested. */
            frame safety; frame testability;
        }
    }

    /* ======================================================================================== */
    package Policies {
        doc /* Operational policies, OpsCon 5.2 (identifiers unchanged). */

        requirement <'P-1'> authorityFollowsConfiguration : OperationalPolicy {
            doc /* Ceiling set by the deployment configuration; within it the operator sets the level; A3Sys never raises its own level nor exceeds the ceiling; if A3Sys-C is deployed on A-1, the MD decides the ceiling per campaign. */
            frame authorityControl;
            attribute currentLevel : AuthorityLevel;
            attribute ceiling : AuthorityLevel;
            require constraint { LevelRank(currentLevel) <= LevelRank(ceiling) }
        }
        requirement <'P-2'> humanAuthorityNeverReduced : OperationalPolicy {
            doc /* A3Sys never overrides or delays an RPIC command, an Abort call or an FCS failsafe. */
            frame humanAuthority;
        }
        requirement <'P-3'> verifiedAndNonVerified : OperationalPolicy {
            doc /* VERIFIED configurations (catalogue of the release) and, in DYNAMIC mode only, NOT-VERIFIED dynamic assemblies; every configuration labelled; NOT-VERIFIED ones must satisfy the hard constraints (level and ceiling, CO-01, CO-03, FCS operability, P-2, CO-06, complete dependency check); VERIFIED preferred at equal value. */
            frame safety; frame adaptation;
        }
        requirement <'P-4'> failSilent : OperationalPolicy {
            doc /* On failure, hang or inconsistency: stop adaptations, fall to STATIC mode, raise a status flag, leave the configuration in use and report whether it is VERIFIED or NOT-VERIFIED. */
            frame safety;
        }
        requirement <'P-5'> everythingLogged : OperationalPolicy {
            doc /* Every assessment, decision, reason, value change, configuration label, level change and mode change logged with the level and mode in force and synchronised time-stamps; every injected fault logged as ground truth; the run-time ontology saved with the run. */
            frame explainability; frame testability;
        }
        requirement <'P-6'> configurationFreeze : OperationalPolicy {
            doc /* No change to code, release ontology, catalogue or deployment configuration during live testing; the run-time ontology is a run product, not a configuration change; if A3Sys-C is installed on A-1, the level is raised only on the ground or between runs. */
            frame safety;
        }
        requirement <'P-7'> noUnsolvableSilence : OperationalPolicy {
            doc /* When no alternative is found, A3Sys reports it explicitly and waits for human input. */
            frame explainability;
        }
        requirement <'P-8'> pervasiveEnforcement : OperationalPolicy {
            doc /* The level is enforced at every effect point; interfaces above the level are inactive; unknown, stale or inconsistent level -> L1. The same rules apply to the adaptation mode and to fault injection. */
            frame authorityControl; frame safety;
        }
        requirement <'P-9'> raiseByHumanLowerByAnyone : OperationalPolicy {
            doc /* Raise only by an explicit, confirmed operator action at the console; lower by console, GCS, FMS or crew via C2O, and automatically on fault, console loss or enforcement violation. */
            frame authorityControl; frame humanAuthority;
        }
        requirement <'P-10'> levelAlwaysVisible : OperationalPolicy {
            doc /* Level, ceiling and adaptation mode permanently shown on the console, included in every GCS summary and published on the status topic. */
            frame authorityControl; frame explainability;
        }
        requirement <'P-11'> adaptationMode : OperationalPolicy {
            doc /* STATIC (VERIFIED only) or DYNAMIC (also NOT-VERIFIED within P-3 and Table 10); highest mode set by the deployment configuration; operator selects within it; fall to STATIC on any fault; dynamic assemblies in a run-time ontology importing the read-only release ontology, promotable to VERIFIED in a later release. */
            frame adaptation; frame safety; frame authorityControl;
            attribute currentMode : A3SysMetamodel::AdaptationModeKind;
            attribute maxMode : A3SysMetamodel::AdaptationModeKind;
            require constraint { currentMode == A3SysMetamodel::AdaptationModeKind::STATIC or maxMode == A3SysMetamodel::AdaptationModeKind::DYNAMIC }
        }
    }

    /* ======================================================================================== */
    package Assumptions {
        doc /* Assumptions, OpsCon 4.5 (identifiers unchanged). */

        requirement <'AS-01'> fmsComputeAvailable : Assumption { doc /* The FMS (Jetson Orin) has spare compute for A3Sys alongside the autonomy functions, including the heavy T6.4 situational awareness; kept because a separate A3Sys computer would be more limiting; to be measured if A3Sys-C is deployed; the secondary companion computer, where it exists, is the fallback host. */ frame computationalFeasibility; }
        requirement <'AS-02'> commonDiagnostics : Assumption { doc /* Autonomy-stack nodes publish diagnostics in a common format; where they do not, A3Sys adapters derive them. */ frame interoperability; }
        requirement <'AS-03'> modelsInferredFromDeliverables : Assumption { doc /* The A3Sys team infers components, capabilities and alternatives from the deliverables and defines the closest equivalent ROS 2 and MAVLink interfaces (assumed interfaces), with lifecycle management for every reconfigurable node; partner review optional (OpsCon Appendix E). */ frame independentDevelopment; frame modelTraceability; }
        requirement <'AS-04'> logsAvailable : Assumption { doc /* Logs of the A-1 monitoring-mode runs are available to UPM for L0 replay (confirmed; kept for traceability). */ frame testability; }
        requirement <'AS-05'> alternativesExist : Assumption { doc /* Alternative configurations exist for the main capabilities, including the FCS internal IMU, barometer and magnetometer data read through MAVLink. */ frame adaptation; }
        requirement <'AS-06'> singleSelfModel : Assumption { doc /* One self-model can combine the AIRSHIP metamodel and the SysSelf value layer. */ frame modelTraceability; }
        requirement <'AS-07'> anyLanguageThirdParty : Assumption { doc /* Third-party open-source software may be written in any language and contain compiled code. */ frame openness; }
        requirement <'AS-08'> commodityLaptop : Assumption { doc /* A commodity Linux laptop (indicatively 4 cores, 16 GB RAM, no GPU) suffices for A3Sys-M. */ frame testability; }
    }

    /* ======================================================================================== */
    package SelfAwarenessRequirements {
        requirement <'SA-01'> selfModel : FunctionalRequirement {
            doc /* A3Sys shall maintain a run-time self-model combining the SysSelf value layer, the AIRSHIP metamodel, the authority levels, the catalogue and the application model of the deployment. */
            frame selfAwareness; frame modelTraceability;
        }
        requirement <'SA-02'> derivedFromEngineeringModel : FunctionalRequirement {
            doc /* The application models shall be derived from the SysML v2 engineering model of the craft and its autonomy stack. */
            frame modelTraceability;
        }
        requirement <'SA-03'> startupChecks : FunctionalRequirement {
            doc /* At start-up A3Sys shall check model consistency and compare the components present with those in the model (S1). */
            frame selfAwareness; frame safety;
        }
        requirement <'SA-04'> diagnosticsObserver : FunctionalRequirement {
            doc /* Observers shall turn autonomy-stack diagnostics into component statuses and metric values. */
            frame selfAwareness;
        }
        requirement <'SA-05'> powerObserver : FunctionalRequirement {
            doc /* Observers shall track AiG node power, current and fuse status, and battery state of charge. */
            frame selfAwareness;
        }
        requirement <'SA-06'> fcsTelemetryObserver : FunctionalRequirement {
            doc /* Observers shall track FCS flight mode, failsafe events and parameters, link status and RSSI, round-trip time, battery, internal sensors and EKF status, read only. */
            frame selfAwareness; frame safety;
        }
        requirement <'SA-07'> environmentObserver : FunctionalRequirement {
            doc /* A3Sys shall take in the T6.4 situational-awareness model, the sea-surface model, swell data and tracked targets. */
            frame selfAwareness; frame anticipation;
        }
        requirement <'SA-08'> statusInference : FunctionalRequirement {
            doc /* A3Sys shall periodically reason over the self-model to infer the statuses of components, functions, objectives, requirements and system. */
            frame selfAwareness;
        }
        requirement <'SA-09'> impactPropagation : FunctionalRequirement {
            doc /* A3Sys shall propagate effects TPM -> MOP -> MOE -> Value and list the affected functions, objectives and values. */
            frame explainability;
        }
        requirement <'SA-10'> readinessReport : FunctionalRequirement {
            doc /* A3Sys shall produce a readiness report: available capabilities, achievable objectives, energy margin, ceiling (S1). */
            frame safety; frame explainability;
        }
        requirement <'SA-11'> fcsFailsafeModel : FunctionalRequirement {
            doc /* The self-model shall describe each FCS failsafe as a known behaviour (trigger, timeout, action), loaded from the application model and checked against the FCS parameters. */
            frame selfAwareness; frame humanAuthority;
        }
        requirement <'SA-12'> hostObserver : FunctionalRequirement {
            doc /* Observers shall track the status of the companion computers and the allocation of nodes to them (C-22). */
            frame selfAwareness;
        }
    }

    /* ======================================================================================== */
    package AnticipationRequirements {
        requirement <'AN-01'> stateProjection : FunctionalRequirement {
            doc /* A3Sys shall project the states of the craft and the environment and feed predicted statuses to the metacontroller. */
            frame anticipation;
        }
        requirement <'AN-02'> energyAtDestination : FunctionalRequirement {
            doc /* A3Sys shall predict the energy at destination against the reserve (S12). */
            frame anticipation; frame safety;
        }
        requirement <'AN-03'> seaStateEnvelope : FunctionalRequirement {
            doc /* A3Sys shall predict sea state along the route and at the destination against the IGE flight and landing limits (S6). */
            frame anticipation; frame safety;
        }
        requirement <'AN-04'> detectionVsStopping : FunctionalRequirement {
            doc /* A3Sys shall compare obstacle-detection range with the stopping distance at current speed (S5). */
            frame anticipation; frame safety;
        }
        requirement <'AN-05'> gnssIntegrity : FunctionalRequirement {
            doc /* A3Sys shall assess GNSS quality and estimate dead-reckoning drift over the remaining leg (S4). */
            frame anticipation;
        }
        requirement <'AN-06'> linkRequirements : FunctionalRequirement {
            doc /* A3Sys shall monitor R1 latency <= 200 ms, R2 RSSI >= 20 % and R3 time without connection <= 10 s (S8). */
            frame anticipation; frame safety;
            attribute r1Latency : DurationValue;
            attribute r3Timeout : DurationValue;
            attribute r2RssiPercent : Real = 20.0;
        }
        requirement <'AN-07'> takeOffFeasibility : FunctionalRequirement {
            doc /* A3Sys shall assess available thrust against the thrust needed for take-off at the current mass, including payload, and the take-off mass against the cleared take-off mass (S7, S19). */
            frame anticipation; frame safety;
        }
        requirement <'AN-08'> powerDemandEstimator : FunctionalRequirement {
            doc /* A3Sys shall estimate the power demand of mission phases (take-off, landing, sudden avoidance, strong winds), on line and off line (S16, T7.3.2). */
            frame powerDemand; frame anticipation;
        }
        requirement <'AN-09'> trajectoryValidationService : FunctionalRequirement {
            doc /* A3Sys shall offer guidance a trajectory and mission validation service, available from L1 and informative only (S15, T7.1 c). */
            frame anticipation; frame interoperability;
        }
        requirement <'AN-10'> fcsFailsafeAnticipation : FunctionalRequirement {
            doc /* A3Sys shall estimate the time left before an FCS failsafe fires and plan its fallback to take effect before it; if the failsafe fires first, A3Sys records it, stops its own objective change and reports (S8, S12, P-2). */
            frame anticipation; frame humanAuthority;
        }
    }

    /* ======================================================================================== */
    package AdaptationRequirements {
        requirement <'AD-01'> alternativeSearch : FunctionalRequirement {
            doc /* A3Sys shall search function designs whose hard dependencies are all available: VERIFIED catalogue configurations and, in DYNAMIC mode, dynamic assemblies. */
            frame adaptation;
        }
        requirement <'AD-02'> valueBasedSelection : FunctionalRequirement {
            doc /* A3Sys shall select the alternative that preserves most value and compute the value change. */
            frame adaptation; frame explainability;
        }
        requirement <'AD-03'> noAlternativeReport : FunctionalRequirement {
            doc /* When no alternative exists, A3Sys shall issue a NO_ALTERNATIVE report with the affected objectives and values and wait for human input. */
            frame explainability;
        }
        requirement <'AD-04'> heightEstimatorSubstitution : FunctionalRequirement {
            doc /* On loss of the laser altimeter, A3Sys shall substitute LiDAR-derived or GNSS/barometer height estimation, including the barometers inside the flight controller read through MAVLink (S3, S17); a second FCS exists only in A3Sys-M/S. */
            frame adaptation; frame safety;
        }
        requirement <'AD-05'> detectionReweighting : FunctionalRequirement {
            doc /* On degraded perception, A3Sys shall re-weight detection fusion towards RADAR and thermal camera (S5). */
            frame adaptation; frame safety;
        }
        requirement <'AD-06'> conservativeParameters : FunctionalRequirement {
            doc /* On a degraded link, A3Sys shall apply more conservative flight parameters at L5 (S8). */
            frame adaptation; frame safety;
        }
        requirement <'AD-07'> fallbackObjectives : FunctionalRequirement {
            doc /* On link loss beyond R3, A3Sys shall select land in place or return to the last connected waypoint, whichever preserves more value, and report why (S8). */
            frame adaptation; frame safety;
        }
        requirement <'AD-08'> energyFallback : FunctionalRequirement {
            doc /* On insufficient energy, A3Sys shall change the objective to RTL if feasible, otherwise to land at a nearby safe location (S12). */
            frame adaptation; frame safety;
        }
        requirement <'AD-09'> hardwareReconfiguration : FunctionalRequirement {
            doc /* A3Sys shall power-cycle or switch non-flight-critical sensor and compute nodes through the AiG network, never propulsion, actuator or FCS power (C-18, TBD-17). */
            frame adaptation; frame safety;
        }
        requirement <'AD-10'> wouldHaveDecisions : FunctionalRequirement {
            doc /* Adaptations above the current level shall be logged (L1) or advised (L2) as would-have decisions with reasons and value change. */
            frame explainability; frame authorityControl;
        }
        requirement <'AD-11'> failureAvoidanceStrategies : FunctionalRequirement {
            doc /* A3Sys shall implement failure-avoidance strategies combining awareness, anticipation and the catalogue (T7.3.3). */
            frame adaptation; frame safety;
        }
        requirement <'AD-12'> replanRequests : FunctionalRequirement {
            doc /* A3Sys shall request speed or route changes from guidance (L5) or recommend them (L2) when detection does not cover the stopping distance (S5, T7.3.1). */
            frame adaptation; frame safety;
        }
        requirement <'AD-13'> dynamicAssembly : FunctionalRequirement {
            doc /* In DYNAMIC mode, when no VERIFIED alternative exists, A3Sys shall assemble a configuration from the self-model, label it NOT-VERIFIED, check the hard constraints of P-3 (HardConstraintsSatisfied) and store it in the run-time ontology (S17, C-21). */
            frame adaptation; frame safety;
        }
        requirement <'AD-15'> configurationVerification : FunctionalRequirement {
            doc /* A3Sys shall be able to submit a dynamic assembly that satisfies the hard constraints to a run-time configuration verifier (formal verification, model execution or digital-twin simulation) within a time budget; it shall discard FAILED assemblies, report INCONCLUSIVE ones and log the verdict and evidence; a verdict shall never change the label to VERIFIED. A mockup verifier is provided on A3Sys-M; real verifiers are future work (C-24, TBD-24). */
            frame adaptation; frame safety; frame testability;
        }
        requirement <'AD-16'> configurationGeneration : FunctionalRequirement {
            doc /* A3Sys shall build dynamic assemblies with a configuration generator: a built-in generator based on capability matching over the self-model in every deployment, and further generators (e.g. constraint solving, search) through a generator interface; within a time budget and a maximum number of candidates; every candidate NOT-VERIFIED, within the knowledge of the self-model and recorded with how it was derived. A mockup generator is provided on A3Sys-M (C-21, TBD-24). */
            frame adaptation; frame explainability;
        }
        requirement <'AD-14'> fmsFailover : FunctionalRequirement {
            doc /* On loss of the primary companion computer, A3Sys shall start the essential nodes on the secondary one and report the degraded capabilities; it may migrate nodes between computers to balance load (S18, C-22). */
            frame adaptation; frame safety;
        }
    }

    /* ======================================================================================== */
    package AuthorityRequirements {
        requirement <'AU-01'> allLevelsProvided : FunctionalRequirement {
            doc /* A3Sys shall provide L0-L5 with the semantics of OpsCon Table 7 in every deployment. */
            frame authorityControl; frame deployability;
        }
        requirement <'AU-02'> ceilingInConfiguration : FunctionalRequirement {
            doc /* The ceiling shall be fixed in the deployment configuration, integrity-checked at start-up and read-only at run time; A3Sys shall refuse to start if it is missing or altered. */
            frame authorityControl;
        }
        requirement <'AU-03'> singleAuthoritativeLevel : FunctionalRequirement {
            doc /* The authority manager shall hold the only current level and publish it with a heartbeat; no other part may change it. */
            frame authorityControl;
        }
        requirement <'AU-04'> admissiblePlanning : FunctionalRequirement {
            doc /* The metacontroller shall queue for execution only adaptations admissible at the current level. */
            frame authorityControl;
        }
        requirement <'AU-05'> guardAtEveryEffectPoint : FunctionalRequirement {
            doc /* Every effector shall check the current level against the level its action requires immediately before acting, and refuse and log if not permitted or stale. */
            frame authorityControl; frame safety;
        }
        requirement <'AU-06'> interfacesFollowLevel : FunctionalRequirement {
            doc /* Interfaces of levels above the current one shall be inactive; activated before a raise is announced, deactivated before a lower is announced. */
            frame authorityControl;
        }
        requirement <'AU-07'> levelStamping : FunctionalRequirement {
            doc /* Every output and log record shall carry the level in force; boundary adapters shall drop messages stamped above the current level. */
            frame authorityControl; frame explainability;
        }
        requirement <'AU-08'> failLow : FunctionalRequirement {
            doc /* Stale or inconsistent level, or an enforcement violation -> L1; internal fault -> Fault (P-4). */
            frame authorityControl; frame safety;
        }
        requirement <'AU-09'> raiseRules : FunctionalRequirement {
            doc /* Raise only by the operator at the console, confirmed, one level at a time, never above the ceiling; on A3Sys-C only on the ground or between runs. */
            frame authorityControl; frame humanAuthority;
        }
        requirement <'AU-10'> lowerRules : FunctionalRequirement {
            doc /* Lower to any lower level at any time on request from console, GCS, FMS or crew via C2O; on console loss lower to the configured console-loss level. */
            frame authorityControl; frame humanAuthority;
        }
        requirement <'AU-11'> preApproval : FunctionalRequirement {
            doc /* At L4 the operator may pre-approve, for a run, a named subset of pre-approvable VERIFIED adaptations; NOT-VERIFIED ones are never pre-approved. */
            frame authorityControl;
        }
        requirement <'AU-12'> shadowStackIsolation : FunctionalRequirement {
            doc /* Outputs of the shadow autonomy stack shall be connected to nothing that controls the craft: never sent to the FCS, never used by the active stack, never shown as commands. */
            frame safety; frame authorityControl;
        }
        requirement <'AU-13'> modeManagement : FunctionalRequirement {
            doc /* The highest adaptation mode shall be fixed in the deployment configuration; DYNAMIC selected only by the operator at the console within it; STATIC requested by anyone and entered automatically on any fault (P-11). */
            frame authorityControl; frame safety;
        }
        requirement <'AU-14'> labelCheck : FunctionalRequirement {
            doc /* Every effect point shall check the label of the configuration it applies against the adaptation mode, the level and the deployment (OpsCon Table 10, LabelAdmissible), and refuse and log if not admissible. */
            frame authorityControl; frame safety;
        }
    }

    /* ======================================================================================== */
    package ConsoleRequirements {
        requirement <'CN-01'> independentApplication : FunctionalRequirement {
            doc /* The A3Sys Control Console shall be a graphical application of its own, connected through ROS 2, runnable on the A3Sys-M laptop, a SIL computer or a ground-station computer. */
            frame authorityControl; frame interoperability;
        }
        requirement <'CN-02'> authorityBanner : FunctionalRequirement {
            doc /* A permanent banner, visible in every view, shall show level (number and name), ceiling, adaptation mode and deployment, colour-coded, with distinct Fault and stale-link indications and a conspicuous indicator when fault injection is enabled; level and mode changes announced and acknowledged. */
            frame authorityControl; frame operatorWorkload;
        }
        requirement <'CN-03'> situationView : FunctionalRequirement {
            doc /* The console shall show anticipations and their horizon, and energy and power-demand estimates. */
            frame explainability;
        }
        requirement <'CN-04'> decisionsView : FunctionalRequirement {
            doc /* The console shall show pending, executed and would-have adaptations with reasons and value changes, and L4 adaptations awaiting confirmation. */
            frame explainability; frame authorityControl;
        }
        requirement <'CN-05'> controls : FunctionalRequirement {
            doc /* Controls: raise within ceiling (confirmed); lower or disable in one action; select the adaptation mode within the highest mode; confirm or reject L4 adaptations; pre-approve (VERIFIED only); start L0 replay (incl. A-1 logs). */
            frame authorityControl; frame humanAuthority;
        }
        requirement <'CN-06'> subsystemsView : FunctionalRequirement {
            doc /* The console shall show the status of all subsystems as A3Sys believes it (sensors and nodes, AiG and power, companion computers with hosted nodes, FCS mode and failsafe state with time to failsafe, radio links, battery), with drill-down to functions, objectives and values. */
            frame explainability; frame selfAwareness;
        }
        requirement <'CN-07'> configurationsView : FunctionalRequirement {
            doc /* The console shall show the configuration in use per function, feasible alternatives with label and value, shadow vs active configuration and the history of changes in the run. */
            frame explainability; frame adaptation;
        }
        requirement <'CN-08'> faultInjectionPanel : FunctionalRequirement {
            doc /* Where the deployment configuration enables it (A3Sys-M, A3Sys-S), the console shall select scenarios and inject external, environmental and internal faults, interactively or from a scenario file. */
            frame testability;
        }
    }

    /* ======================================================================================== */
    package DeploymentRequirements {
        requirement <'DP-01'> sameCodeThreeVariants : FunctionalRequirement {
            doc /* The same code shall deploy as A3Sys-M, A3Sys-S and A3Sys-C, selected by a deployment configuration at launch. */
            frame deployability;
        }
        requirement <'DP-02'> rosPackageRelease : FunctionalRequirement {
            doc /* A3Sys shall be released as ROS 2 package(s) (core, interfaces, console, mockups) from its own repository with tagged releases. */
            frame deployability; frame independentDevelopment;
        }
        requirement <'DP-03'> mockupSuite : FunctionalRequirement {
            doc /* A3Sys-M shall replace every AIRSHIP system A3Sys interacts with by a mockup with the same (assumed) interfaces, a kinematic and energy craft model, scripted scenarios S1-S19, FCS failsafe behaviour, two FMS hosts and fault injection. */
            frame testability; frame independentDevelopment;
        }
        requirement <'DP-04'> headlessCi : FunctionalRequirement {
            doc /* A3Sys-M scenarios shall run headless in continuous integration, repeatable from a seed. */
            frame testability;
        }
        requirement <'DP-05'> silDeployment : FunctionalRequirement {
            doc /* A3Sys-S shall run over the A3Sys SIL simulator (ArduPlane SITL with a WIG model in Gazebo or JSBSim, FMS autonomy software or mockups) with all L0-L5; S8, S12 and S17 are developed there in detail. The D5.3 digital twin is not used: T7.2/T7.3 concern the internal dynamics of the control system, not faithful flight dynamics; SITL runs the ArduPilot failsafes and simulates the redundant flight-controller sensors. Tests use the craft mass measured in D8.3 (91.1 kg) and estimated values for the rest of the A-1 data, to be completed with the data of the final A-1 tests. */
            frame deployability; frame testability;
        }
        requirement <'DP-06'> a1Deployment : FunctionalRequirement {
            doc /* A3Sys-C shall be available to run on the A-1 FMS with the console at the ground station, integrated against the interfaces exercised in A3Sys-S; it is deployed only if required, after verification on the HIL/ironbird bench (CO-04). */
            frame deployability; frame safety;
        }
        requirement <'DP-07'> shadowStackProvision : FunctionalRequirement {
            doc /* Each deployment shall provide a shadow autonomy stack for L3: mocked in A3Sys-M, a second instance in A3Sys-S; on A-1 the monitoring-mode stack; hosted on the secondary companion computer where available. */
            frame deployability; frame authorityControl;
        }
        requirement <'DP-08'> faultInjectionDeployments : FunctionalRequirement {
            doc /* Fault injection shall be provided on A3Sys-M (into mockups and A3Sys internals) and A3Sys-S (into nodes, topics, simulator settings and ArduPilot SITL parameters), enabled by the deployment configuration. */
            frame testability;
        }
        requirement <'DP-09'> adapters : FunctionalRequirement {
            doc /* A3Sys shall provide adapters (including lifecycle wrappers) that connect it to the real AIRSHIP nodes where they differ from the assumed interfaces, used in A3Sys-S, A3Sys-C and the L0 replay of A-1 logs. */
            frame interoperability; frame independentDevelopment;
        }
        requirement <'DP-10'> secondaryHost : FunctionalRequirement {
            doc /* A3Sys-M and A3Sys-S shall provide a secondary FMS host (mocked host; second SIL machine or container) for FMS failover and node migration. */
            frame deployability; frame testability;
        }
    }

    /* ======================================================================================== */
    package InterfaceRequirements {
        requirement <'IF-01'> diagnosticsIn : InterfaceRequirement { doc /* Diagnostics (status, metrics) from autonomy-stack nodes. */ frame interoperability; }
        requirement <'IF-02'> powerIn : InterfaceRequirement { doc /* AiG condition monitoring and BMS data. */ frame interoperability; }
        requirement <'IF-03'> fcsTelemetryIn : InterfaceRequirement { doc /* FCS telemetry through the ArduPilot ROS 2 interface and MAVROS (/ap/rc, /mavros/timesync_status, mode, failsafes and their parameters, battery, internal IMU, barometer and magnetometer data, EKF status). */ frame interoperability; }
        requirement <'IF-04'> environmentIn : InterfaceRequirement { doc /* WP6/WP7 environment products and T6.4 situational-awareness model. */ frame interoperability; }
        requirement <'IF-05'> missionIn : InterfaceRequirement { doc /* Mission definition from the global planner / GCS. */ frame interoperability; }
        requirement <'IF-06'> trajectoryValidation : InterfaceRequirement { doc /* Trajectory and mission validation service offered to guidance. */ frame interoperability; }
        requirement <'IF-07'> lifecycleOut : InterfaceRequirement { doc /* Lifecycle/configuration requests to the shadow (L3) and active (L4-L5) stacks. */ frame interoperability; frame authorityControl; }
        requirement <'IF-08'> loadSwitchOut : InterfaceRequirement { doc /* AiG load switching of non-flight-critical nodes (L4-L5). */ frame interoperability; frame authorityControl; }
        requirement <'IF-09'> commandPathOut : InterfaceRequirement { doc /* Objective, parameter, mission and mode requests through the FMS command path (L5). */ frame interoperability; frame authorityControl; }
        requirement <'IF-10'> consoleLink : InterfaceRequirement { doc /* Console link: authority state (level, ceiling, mode), subsystems, configurations, situation, decisions, ground truth out; level and mode changes, confirmations, replay, fault injection (M, S) in. */ frame interoperability; frame authorityControl; }
        requirement <'IF-11'> gcsSummaries : InterfaceRequirement { doc /* Summaries, advisories and current level to the GCS and the T5.4 interface (channel TBD-16). */ frame interoperability; frame explainability; }
        requirement <'IF-12'> logsAndStatus : InterfaceRequirement { doc /* Logs and status topic, every record stamped with the level. */ frame explainability; frame testability; }
        requirement <'IF-13'> versionedInterfaces : InterfaceRequirement { doc /* Interfaces (assumed interfaces, AS-03) specified and versioned; each release checked against the AIRSHIP release it runs with. */ frame independentDevelopment; }
        requirement <'IF-14'> faultInjectionInterface : InterfaceRequirement { doc /* Faults into mockups, SIL nodes and topics, simulator settings, ArduPilot SITL parameters and A3Sys internals; ground-truth log. M and S only. */ frame testability; }
        requirement <'IF-15'> recordedLogsIn : InterfaceRequirement { doc /* Recorded logs, including the A-1 monitoring-mode logs, replayed through the A3Sys adapters (L0). */ frame testability; }
        requirement <'IF-16'> hostStatusIn : InterfaceRequirement { doc /* Companion-computer status and node allocation, from AiG condition monitoring and node heartbeats. */ frame interoperability; }
        requirement <'IF-18'> configurationGeneratorLink : InterfaceRequirement { doc /* Generation requests (function, self-model snapshot, maximum candidates, time budget) out; candidate assemblies with their method in; the same interface for the mockup and for future generators. */ frame interoperability; frame independentDevelopment; }
        requirement <'IF-17'> configurationVerifierLink : InterfaceRequirement { doc /* Verification requests (assembly, self-model snapshot, time budget) out; verdicts with evidence in; the same interface for the mockup and for future verifiers. */ frame interoperability; frame independentDevelopment; }
    }

    /* ======================================================================================== */
    package PerformanceRequirements {
        requirement <'PF-01'> decisionLatency : PerformanceRequirement {
            doc /* Detection-to-decision latency compatible with mission timescale (order of 1 s; value set in the SyRS). */
            frame computationalFeasibility;
            attribute latency : DurationValue;
            attribute budget : DurationValue;
            require constraint { latency <= budget }
        }
        requirement <'PF-02'> fastLowering : PerformanceRequirement {
            doc /* Lowering the authority level shall take effect in well under the decision latency. */
            frame authorityControl; frame safety;
            attribute loweringTime : DurationValue;
            attribute decisionLatency : DurationValue;
            require constraint { loweringTime < decisionLatency }
        }
        requirement <'PF-03'> noTimingImpact : PerformanceRequirement {
            doc /* No measurable impact on the timing of the autonomy stack. */
            frame computationalFeasibility;
        }
        requirement <'PF-04'> fmsBudget : PerformanceRequirement {
            doc /* CPU and memory on the Jetson Orin within an agreed budget, measured on representative FMS hardware if available, otherwise estimated on A3Sys-S (TBD). */
            frame computationalFeasibility;
        }
        requirement <'PF-05'> deterministicReplay : PerformanceRequirement {
            doc /* Replay of logs reproduces the same decisions; A3Sys-M scenarios repeatable from a seed. */
            frame testability;
        }
        requirement <'PF-06'> detectionMetrics : PerformanceRequirement {
            doc /* Detection latency, false alarms and missed faults measured against the injected ground truth on A3Sys-M and A3Sys-S. */
            frame testability;
        }
    }

    /* ======================================================================================== */
    package VerificationRequirements {
        requirement <'VV-01'> mockupRegression : VerificationRequirement { doc /* Every scenario S1-S19 at every applicable level on A3Sys-M, in CI. */ frame testability; }
        requirement <'VV-02'> enforcementTests : VerificationRequirement { doc /* Tests per effect point showing no effect above the current level, plus level transitions and attempted out-of-level actions (S13). */ frame testability; frame authorityControl; }
        requirement <'VV-03'> silScenarios : VerificationRequirement { doc /* Closed-loop scenarios on A3Sys-S with fault injection; S8, S12 and S17 in detail, with results for D7.2. */ frame testability; }
        requirement <'VV-04'> hilTimingLoad : VerificationRequirement { doc /* Timing, load and interfaces of A3Sys-C on the HIL/ironbird bench (T8.3); only if a deployment of A3Sys-C is requested. */ frame testability; frame computationalFeasibility; }
        requirement <'VV-05'> a1MonitoringRuns : VerificationRequirement { doc /* A3Sys-C runs on A-1 at the authorised ceiling, with debrief comparison (T8.4); only if A3Sys-C is deployed. */ frame testability; }
        requirement <'VV-06'> replay : VerificationRequirement { doc /* L0 replay of recorded runs reproduces decisions (S10). */ frame testability; }
        requirement <'VV-10'> a1LogReplay : VerificationRequirement { doc /* L0 replay of the A-1 monitoring-mode logs through the A3Sys adapters; A3Sys assessments and would-have decisions compared with crew and FCS actions (S10, AS-04): the full-scale evidence of the project. */ frame testability; frame grantCoverage; }
        requirement <'VV-11'> dynamicModeTests : VerificationRequirement { doc /* STATIC/DYNAMIC mode transitions, label checks per level and deployment (Table 10), hard-constraint checks of dynamic assemblies, fall to STATIC on fault (S17). */ frame testability; frame safety; }
        requirement <'VV-12'> failoverTests : VerificationRequirement { doc /* Loss of the primary companion computer and node migration on A3Sys-M and A3Sys-S (S18). */ frame testability; }
        requirement <'VV-07'> offlineLaptopCheck : VerificationRequirement { doc /* A3Sys-M runs on a laptop with networking disabled. */ frame testability; }
        requirement <'VV-08'> licenceAudit : VerificationRequirement { doc /* Every dependency of each release is open source. */ frame openness; }
        requirement <'VV-09'> grantCoverageReview : VerificationRequirement { doc /* Every GA provision is traced to verified requirements before D7.2. */ frame grantCoverage; }
    }

    /* ======================================================================================== */
    /* Derivations                                                                              */
    /* ======================================================================================== */

    package Derivations {
        doc /* Grant agreement provisions -> stakeholder needs -> system requirements. */
        private import RequirementDerivation::*;
        private import DerivationConnections::*;
        private import GrantAgreement::*;
        private import StakeholderNeeds::*;

        /* GA -> SN ------------------------------------------------------------------------- */
        #derivation connection { end #original ::> 'GA-01'; end #derive ::> 'SN-01'; end #derive ::> 'SN-02'; }
        #derivation connection { end #original ::> 'GA-02'; end #derive ::> 'SN-02'; end #derive ::> 'SN-03'; end #derive ::> 'SN-09'; }
        #derivation connection { end #original ::> 'GA-03'; end #derive ::> 'SN-04'; end #derive ::> 'SN-07'; }
        #derivation connection { end #original ::> 'GA-04'; end #derive ::> 'SN-04'; end #derive ::> 'SN-27'; }
        #derivation connection { end #original ::> 'GA-05'; end #derive ::> 'SN-01'; end #derive ::> 'SN-04'; end #derive ::> 'SN-05'; }
        #derivation connection { end #original ::> 'GA-06'; end #derive ::> 'SN-01'; }
        #derivation connection { end #original ::> 'GA-07'; end #derive ::> 'SN-02'; }
        #derivation connection { end #original ::> 'GA-08'; end #derive ::> 'SN-03'; end #derive ::> 'SN-04'; }
        #derivation connection { end #original ::> 'GA-09'; end #derive ::> 'SN-06'; }
        #derivation connection { end #original ::> 'GA-10'; end #derive ::> 'SN-26'; }
        #derivation connection { end #original ::> 'GA-11'; end #derive ::> 'SN-25'; }
        #derivation connection { end #original ::> 'GA-12'; end #derive ::> 'SN-27'; }
        #derivation connection { end #original ::> 'GA-13'; end #derive ::> 'SN-24'; }
        #derivation connection { end #original ::> 'GA-14'; end #derive ::> 'SN-02'; end #derive ::> 'SN-06'; }
        #derivation connection { end #original ::> 'GA-15'; end #derive ::> 'SN-18'; end #derive ::> 'SN-19'; }
        #derivation connection { end #original ::> 'GA-16'; end #derive ::> 'SN-23'; }
        #derivation connection { end #original ::> 'GA-17'; end #derive ::> 'SN-12'; end #derive ::> 'SN-18'; }
        #derivation connection { end #original ::> 'GA-18'; end #derive ::> 'SN-18'; end #derive ::> 'SN-07'; }
        #derivation connection { end #original ::> 'GA-19'; end #derive ::> 'SN-15'; end #derive ::> 'SN-10'; }
        #derivation connection { end #original ::> 'GA-20'; end #derive ::> 'SN-19'; }
        #derivation connection { end #original ::> 'GA-21'; end #derive ::> 'SN-13'; }
        #derivation connection { end #original ::> 'GA-05'; end #derive ::> 'SN-28'; }
        #derivation connection { end #original ::> 'GA-03'; end #derive ::> 'SN-30'; }
        #derivation connection { end #original ::> 'GA-02'; end #derive ::> 'SN-31'; }
        #derivation connection { end #original ::> 'GA-15'; end #derive ::> 'SN-29'; }
        #derivation connection { end #original ::> 'GA-17'; end #derive ::> 'SN-32'; }
        #derivation connection { end #original ::> 'GA-19'; end #derive ::> 'SN-32'; }

        /* SN -> system requirements ---------------------------------------------------------- */
        #derivation connection { end #original ::> 'SN-01';
            end #derive ::> SelfAwarenessRequirements::'SA-01'; end #derive ::> SelfAwarenessRequirements::'SA-02'; }
        #derivation connection { end #original ::> 'SN-02';
            end #derive ::> SelfAwarenessRequirements::'SA-03'; end #derive ::> SelfAwarenessRequirements::'SA-04';
            end #derive ::> SelfAwarenessRequirements::'SA-05'; end #derive ::> SelfAwarenessRequirements::'SA-06';
            end #derive ::> SelfAwarenessRequirements::'SA-07'; end #derive ::> SelfAwarenessRequirements::'SA-08'; }
        #derivation connection { end #original ::> 'SN-03';
            end #derive ::> SelfAwarenessRequirements::'SA-09'; end #derive ::> SelfAwarenessRequirements::'SA-10'; }
        #derivation connection { end #original ::> 'SN-04';
            end #derive ::> AdaptationRequirements::'AD-01'; end #derive ::> AdaptationRequirements::'AD-02'; }
        #derivation connection { end #original ::> 'SN-05'; end #derive ::> AdaptationRequirements::'AD-03'; }
        #derivation connection { end #original ::> 'SN-06';
            end #derive ::> AnticipationRequirements::'AN-01'; end #derive ::> AnticipationRequirements::'AN-02';
            end #derive ::> AnticipationRequirements::'AN-03'; end #derive ::> AnticipationRequirements::'AN-05';
            end #derive ::> AnticipationRequirements::'AN-06'; end #derive ::> AnticipationRequirements::'AN-07'; }
        #derivation connection { end #original ::> 'SN-07';
            end #derive ::> AuthorityRequirements::'AU-01'; end #derive ::> AuthorityRequirements::'AU-02';
            end #derive ::> AuthorityRequirements::'AU-04'; end #derive ::> AdaptationRequirements::'AD-10'; }
        #derivation connection { end #original ::> 'SN-08';
            end #derive ::> InterfaceRequirements::'IF-09'; end #derive ::> AdaptationRequirements::'AD-09'; }
        #derivation connection { end #original ::> 'SN-09'; end #derive ::> AuthorityRequirements::'AU-08'; }
        #derivation connection { end #original ::> 'SN-10';
            end #derive ::> AuthorityRequirements::'AU-07'; end #derive ::> InterfaceRequirements::'IF-12'; }
        #derivation connection { end #original ::> 'SN-11';
            end #derive ::> PerformanceRequirements::'PF-05'; end #derive ::> VerificationRequirements::'VV-06'; }
        #derivation connection { end #original ::> 'SN-12';
            end #derive ::> PerformanceRequirements::'PF-01'; end #derive ::> PerformanceRequirements::'PF-03';
            end #derive ::> PerformanceRequirements::'PF-04'; }
        #derivation connection { end #original ::> 'SN-13';
            end #derive ::> DeploymentRequirements::'DP-02'; end #derive ::> InterfaceRequirements::'IF-13'; }
        #derivation connection { end #original ::> 'SN-14';
            end #derive ::> AuthorityRequirements::'AU-09'; end #derive ::> AuthorityRequirements::'AU-10';
            end #derive ::> AuthorityRequirements::'AU-11'; end #derive ::> PerformanceRequirements::'PF-02'; }
        #derivation connection { end #original ::> 'SN-15';
            end #derive ::> DeploymentRequirements::'DP-02'; end #derive ::> VerificationRequirements::'VV-09'; }
        #derivation connection { end #original ::> 'SN-16';
            end #derive ::> AuthorityRequirements::'AU-03'; end #derive ::> AuthorityRequirements::'AU-05';
            end #derive ::> AuthorityRequirements::'AU-06'; end #derive ::> AuthorityRequirements::'AU-08';
            end #derive ::> VerificationRequirements::'VV-02'; }
        #derivation connection { end #original ::> 'SN-17'; end #derive ::> AuthorityRequirements::'AU-09'; }
        #derivation connection { end #original ::> 'SN-18';
            end #derive ::> DeploymentRequirements::'DP-01'; end #derive ::> DeploymentRequirements::'DP-05';
            end #derive ::> DeploymentRequirements::'DP-06'; end #derive ::> DeploymentRequirements::'DP-07';
            end #derive ::> AuthorityRequirements::'AU-12'; }
        #derivation connection { end #original ::> 'SN-19';
            end #derive ::> DeploymentRequirements::'DP-03'; end #derive ::> DeploymentRequirements::'DP-04';
            end #derive ::> VerificationRequirements::'VV-07'; }
        #derivation connection { end #original ::> 'SN-20'; end #derive ::> VerificationRequirements::'VV-08'; }
        #derivation connection { end #original ::> 'SN-22';
            end #derive ::> ConsoleRequirements::'CN-01'; end #derive ::> ConsoleRequirements::'CN-02';
            end #derive ::> ConsoleRequirements::'CN-03'; end #derive ::> ConsoleRequirements::'CN-04';
            end #derive ::> ConsoleRequirements::'CN-05'; }
        #derivation connection { end #original ::> 'SN-23';
            end #derive ::> InterfaceRequirements::'IF-01'; end #derive ::> InterfaceRequirements::'IF-02';
            end #derive ::> InterfaceRequirements::'IF-03'; end #derive ::> InterfaceRequirements::'IF-04';
            end #derive ::> InterfaceRequirements::'IF-05'; end #derive ::> InterfaceRequirements::'IF-07';
            end #derive ::> InterfaceRequirements::'IF-08'; end #derive ::> InterfaceRequirements::'IF-10';
            end #derive ::> InterfaceRequirements::'IF-11'; }
        #derivation connection { end #original ::> 'SN-24';
            end #derive ::> AnticipationRequirements::'AN-09'; end #derive ::> InterfaceRequirements::'IF-06'; }
        #derivation connection { end #original ::> 'SN-25'; end #derive ::> AnticipationRequirements::'AN-08'; }
        #derivation connection { end #original ::> 'SN-26';
            end #derive ::> AnticipationRequirements::'AN-04'; end #derive ::> AdaptationRequirements::'AD-05';
            end #derive ::> AdaptationRequirements::'AD-12'; }
        #derivation connection { end #original ::> 'SN-27';
            end #derive ::> AdaptationRequirements::'AD-04'; end #derive ::> AdaptationRequirements::'AD-06';
            end #derive ::> AdaptationRequirements::'AD-07'; end #derive ::> AdaptationRequirements::'AD-08';
            end #derive ::> AdaptationRequirements::'AD-11'; }
        #derivation connection { end #original ::> 'SN-28';
            end #derive ::> AdaptationRequirements::'AD-13'; end #derive ::> AdaptationRequirements::'AD-15';
            end #derive ::> AdaptationRequirements::'AD-16'; end #derive ::> InterfaceRequirements::'IF-18';
            end #derive ::> InterfaceRequirements::'IF-17'; end #derive ::> AuthorityRequirements::'AU-13';
            end #derive ::> AuthorityRequirements::'AU-14'; end #derive ::> ConsoleRequirements::'CN-07';
            end #derive ::> VerificationRequirements::'VV-11'; }
        #derivation connection { end #original ::> 'SN-29';
            end #derive ::> ConsoleRequirements::'CN-08'; end #derive ::> DeploymentRequirements::'DP-08';
            end #derive ::> InterfaceRequirements::'IF-14'; end #derive ::> PerformanceRequirements::'PF-06'; }
        #derivation connection { end #original ::> 'SN-30';
            end #derive ::> SelfAwarenessRequirements::'SA-12'; end #derive ::> AdaptationRequirements::'AD-14';
            end #derive ::> DeploymentRequirements::'DP-10'; end #derive ::> InterfaceRequirements::'IF-16';
            end #derive ::> VerificationRequirements::'VV-12'; }
        #derivation connection { end #original ::> 'SN-31';
            end #derive ::> SelfAwarenessRequirements::'SA-11'; end #derive ::> AnticipationRequirements::'AN-10'; }
        #derivation connection { end #original ::> 'SN-32';
            end #derive ::> DeploymentRequirements::'DP-09'; end #derive ::> InterfaceRequirements::'IF-15';
            end #derive ::> VerificationRequirements::'VV-10'; }
        #derivation connection { end #original ::> 'SN-22';
            end #derive ::> ConsoleRequirements::'CN-06'; end #derive ::> ConsoleRequirements::'CN-07'; }
    }
}
