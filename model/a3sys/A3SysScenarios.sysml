/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysScenarios.sysml - package A3SysScenarios
 * Baseline: A3Sys OpsCon v3.0, section 6 (scenarios S1-S19, Table 13, Figure 7)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysScenarios {
    doc
    /*
     * Operational scenarios of A3Sys (OpsCon v3.0 section 6). The subject of every use case is
     * the A3Sys core; every scenario is modelled and run on A3Sys-M (DP-03, VV-01); S8, S12
     * and S17 are developed in detail on A3Sys-S (detailedOnSil). A3Sys-C is not deployed
     * within the project: where a scenario names A-1, it describes operation if deployed.
     * The deployment and levels of each scenario are recorded as attributes (Table 13).
     *
     *   UseCases     top-level use cases of A3Sys
     *   Scenarios    S1-S19 as use case definitions with steps and variations
     *   Sequences    interaction sequences of S3 (Figure 7) and S13
     */

    private import ScalarValues::*;
    private import A3SysMetamodel::AuthorityLevel;
    private import A3SysArchitecture::Messages::*;
    private import A3SysArchitecture::Core::A3SysCore;
    private import A3SysArchitecture::Console::A3SysControlConsole;
    private import A3SysArchitecture::AirshipSystems::*;
    private import A3SysArchitecture::Mockups::MockupSuite;
    private import A3SysConcerns::Stakeholders::*;

    /* ======================================================================================== */
    abstract use case def A3SysScenario {
        doc /* Common properties of an OpsCon scenario (Table 13). */
        subject a3sys : A3SysCore;
        attribute scenarioId : String;
        attribute detailedOnSil : Boolean default = false;
        attribute deployments : DeploymentKind[1..*];
        attribute levels : AuthorityLevel[0..*];
        attribute craftModes : String;
    }

    /* ======================================================================================== */
    package UseCases {
        use case def AssessSelf {
            doc /* Keep the self-model consistent with the craft: components, functions, objectives, values (T7.2). */
            subject a3sys : A3SysCore;
            actor stack : AutonomyStack;
            actor fcs : FlightControlSystem;
            actor aig : AigNetwork;
            objective { doc /* The self-model reflects the actual state of the craft at every reasoning period. */ }
        }
        use case def AnticipateThreats {
            doc /* Project future states and flag objectives at risk (T7.3). */
            subject a3sys : A3SysCore;
            actor mc : MissionCommander;
            objective { doc /* Threats to objectives and values are reported before they materialise. */ }
        }
        use case def AdaptWithinAuthority {
            doc /* Search, select and apply (or report) adaptations within the level in force (T7.3.3). */
            subject a3sys : A3SysCore;
            actor operator : C2Operator;
            actor stack : AutonomyStack;
            objective { doc /* Stakeholder values are preserved by adaptations, each applied only where the level permits it. */ }
        }
        use case def ControlAuthority {
            doc /* Set, raise and lower the authority level; observe it at all times (OpsCon 5.2). */
            subject a3sys : A3SysCore;
            actor console : A3SysControlConsole;
            actor md : MissionDirector;
            actor c2o : C2Operator;
            actor gcs : GroundControlStation;
            objective { doc /* The level in force is always known, never above the ceiling, raised only by a human, lowered by anyone. */ }
        }
        use case def ValidateForGuidance {
            doc /* Trajectory and mission validation service (T7.1 c). */
            subject a3sys : A3SysCore;
            actor stack : AutonomyStack;
        }
        use case def EstimatePowerDemand {
            doc /* Power-demand estimation of WIG mission phases (T7.3.2). */
            subject a3sys : A3SysCore;
            actor designer : PowerSystemDesigner;
        }
        use case def DevelopOnLaptop {
            doc /* Develop and test A3Sys and its integration offline on A3Sys-M, and in simulation on A3Sys-S, with fault injection (DP-03, DP-08). */
            subject a3sys : A3SysCore;
            actor developer : A3SysDeveloper;
            actor mockups : MockupSuite;
        }
        use case def EvaluateRun {
            doc /* Post-run evaluation by L0 replay, including the A-1 monitoring-mode logs (VV-10). */
            subject a3sys : A3SysCore;
            actor evaluator : Evaluator;
        }
        use case def TestWithFaultInjection {
            doc /* Inject faults on A3Sys-M or A3Sys-S and measure detection and decisions against the ground truth (C-23, PF-06). */
            subject a3sys : A3SysCore;
            actor developer : A3SysDeveloper;
            actor evaluator : Evaluator;
        }

        use case def OperateA3Sys {
            doc /* Top-level use case: A3Sys in operation over any deployment. */
            subject a3sys : A3SysCore;
            include use case assess : AssessSelf;
            include use case anticipate : AnticipateThreats;
            include use case adapt : AdaptWithinAuthority;
            include use case authority : ControlAuthority;
            include use case validate : ValidateForGuidance;
        }

        use case operateA3Sys : OperateA3Sys;
    }

    /* ======================================================================================== */
    package Scenarios {

        use case def S1_PreMissionReadiness :> A3SysScenario {
            subject :>> a3sys;
            doc /* S1 - Pre-mission readiness (all deployments, L1). */
            actor md : MissionDirector;
            actor c2o : C2Operator;
            attribute :>> scenarioId = "S1";
            attribute :>> levels = AuthorityLevel::L1;
            attribute :>> craftModes = "Ground, pre-flight";
            attribute sensorMissing : Boolean;

            first start;
            then action startWithConfiguration { doc /* Start with the deployment configuration, check its integrity, show the ceiling. */ }
            then action checkConsistency { doc /* Model consistency; components on the network vs model. */ }
            then action assessFeasibility { doc /* Availability, achievable capabilities and goals; feasibility with sea state, route and power demand. */ }
            then decide;
                if sensorMissing then reportAffectedCapability;
                else produceReport;
            action reportAffectedCapability { doc /* Variation: affected capability, remaining sensors, safety decreased. */ }
            then produceReport;
            action produceReport { doc /* Readiness report incl. energy margin and ceiling. */ }
            then action mdDecides { doc /* MD go/no-go and confirmation of the ceiling for the run. */ }
            then done;
        }

        use case def S2_NominalRun :> A3SysScenario {
            subject :>> a3sys;
            doc /* S2 - Nominal IGE run (A3Sys-C on A-1 if deployed, L1; within the project, L0 replay of A-1 logs of nominal runs). */
            actor rpic : RemotePilotInCommand;
            actor evaluator : Evaluator;
            attribute :>> scenarioId = "S2";
            attribute :>> deployments = DeploymentKind::DEPLOY_SOI;
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L0);
            attribute :>> craftModes = "Taxi to landing";
            first start;
            then action rpicFlies { doc /* Taxi, hump, take-off, IGE cruise, landing. */ }
            then action observe { doc /* Observers publish status and metrics; all nominal. */ }
            then action logAssessment { doc /* Periodic assessment logged; no adaptation searched. */ }
            then action replayAtDebrief { doc /* L0 replay confirms no false alarms. */ }
            then done;
        }

        use case def S3_AltimeterLoss :> A3SysScenario {
            subject :>> a3sys;
            doc /* S3 - Loss of the laser altimeter (cf. D7.2 scenario 3). A3Sys-M/S at L4; A3Sys-C on A-1 at L1 or L2. */
            actor c2o : C2Operator;
            actor stack : AutonomyStack;
            actor aig : AigNetwork;
            attribute :>> scenarioId = "S3";
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L3, AuthorityLevel::L4);
            attribute :>> craftModes = "IGE cruise";
            attribute level : AuthorityLevel;
            attribute powerCycleRecovers : Boolean;

            first start;
            then action altimeterStops { doc /* Altimeter stops publishing or reads out of range. */ }
            then action markUnavailable { doc /* Component UNAVAILABLE; height-above-surface estimation and IGE altitude hold affected. */ }
            then decide;
                if level == AuthorityLevel::L4 or level == AuthorityLevel::L5 then powerCycle;
                else searchAlternative;
            action powerCycle { doc /* Variation (C-18, L4+): power-cycle the altimeter node through the AiG network. */ }
            then decide;
                if powerCycleRecovers then done;
                else searchAlternative;
            action searchAlternative { doc /* LiDAR-derived height, GNSS/baro fusion using the barometers inside the flight controller (all deployments), or the second FCS (M/S only). */ }
            then action selectAndValue { doc /* Best performance; value change: safety decreased. */ }
            then decide;
                if level == AuthorityLevel::L4 then confirmAndActivate;
                if level == AuthorityLevel::L3 then reconfigureShadow;
                if level == AuthorityLevel::L2 then adviseC2o;
                else logWouldHave;
            action confirmAndActivate { doc /* L4: confirmation (or pre-approval), then activate the alternative estimator in the active stack. */ }
            then fcsUnaffected;
            action reconfigureShadow { doc /* L3: same reconfiguration on the shadow stack only. */ }
            then fcsUnaffected;
            action adviseC2o { doc /* L2: would-have decision logged and sent to the C2O as an advisory. */ }
            then fcsUnaffected;
            action logWouldHave { doc /* L1: would-have decision logged. */ }
            then fcsUnaffected;
            action fcsUnaffected { doc /* The FCS and the RPIC are unaffected in all cases. */ }
            then done;
        }

        use case def S4_GnssDegradation :> A3SysScenario {
            subject :>> a3sys;
            doc /* S4 - GNSS degradation (all deployments; L4-L5 on A3Sys-M/S). */
            actor c2o : C2Operator;
            actor mc : MissionCommander;
            attribute :>> scenarioId = "S4";
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L4, AuthorityLevel::L5);
            first start;
            then action gnssBelowTpm { doc /* Satellites, HDOP, RTK, EKF innovation below threshold. */ }
            then action anticipateDrift { doc /* Global localisation underperforming; drift over the remaining leg. */ }
            then action searchAlternatives { doc /* Magnetometer / dual-antenna heading, FCS internal IMUs and magnetometer, map-relative localisation; VERIFIED and, in DYNAMIC mode, dynamic assemblies. */ }
            then action recommendOrChangeObjective { doc /* Goal at risk; recommend return (L2) or change objective (L5). */ }
            then done;
        }

        use case def S5_PerceptionAtSpeed :> A3SysScenario {
            subject :>> a3sys;
            doc /* S5 - Perception underperformance at speed (T7.3.1). */
            actor developer : AutonomyDeveloper;
            attribute :>> scenarioId = "S5";
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L4, AuthorityLevel::L5);
            first start;
            then action detectionRangeDrops { doc /* MOP obstacle detection range below stopping distance at current speed. */ }
            then action reweightFusion { doc /* Alternatives within obstacle detection: re-weight towards RADAR and IR. */ }
            then action recommendOrRequestSpeed { doc /* Speed reduction or more sea room: advise (L2) or request from guidance (L5). */ }
            then action monitorSenseAndAvoid { doc /* Avoidance itself belongs to INESC TEC sense and avoid; A3Sys monitors it. */ }
            then done;
        }

        use case def S6_RisingSeaState :> A3SysScenario {
            subject :>> a3sys;
            doc /* S6 - Rising sea state (anticipation). */
            actor mc : MissionCommander;
            attribute :>> scenarioId = "S6";
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L5);
            first start;
            then action waveHeightRising { doc /* Sea-surface model and swell data show increasing wave height. */ }
            then action predictLimitExceeded { doc /* Sea state at destination will exceed IGE and landing limits. */ }
            then action markPredictedUnachievable { doc /* Transit A-B predicted unachievable; alternatives: sheltered route, return, land early. */ }
            then action selectOrInform { doc /* L5 (M/S): request the alternative from guidance. A-1: inform (L1 log, L2 advisory). */ }
            then done;
        }

        use case def S7_TakeOffShortfall :> A3SysScenario {
            subject :>> a3sys;
            doc /* S7 - Take-off thrust shortfall (A3Sys-M with the shortfall injected; A3Sys-C on A-1 if deployed, L1). */
            actor evaluator : Evaluator;
            attribute :>> scenarioId = "S7";
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SOI);
            attribute :>> levels = AuthorityLevel::L1;
            first start;
            then action thrustBelowNeed { doc /* Acceleration and motor currents: thrust below take-off need; power-demand estimate. */ }
            then action noAlternative { doc /* Take-off underachieved; no alternative in the catalogue: report (P-7). */ }
            then action wouldHaveAbort { doc /* Would-have recommendation to abort take-off. */ }
            then action debriefCompare { doc /* Timing compared with the RPIC decision. */ }
            then done;
        }

        use case def S8_GcsLinkLoss :> A3SysScenario {
            subject :>> a3sys;
            doc /* S8 - Loss of communication with the GCS due to environmental causes (D7.2 scenario 1; detailed on A3Sys-S). A3Sys-M/S at L5; A-1 (if deployed) at L1. */
            actor gcs : GroundControlStation;
            actor fcs : FlightControlSystem;
            attribute :>> scenarioId = "S8";
            attribute :>> detailedOnSil = true;
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L5);
            attribute level : AuthorityLevel;
            attribute returnPreservesMoreValue : Boolean;

            first start;
            then action monitorLink { doc /* R1 latency <= 200 ms, R2 RSSI >= 20 %, R3 no-link time <= 10 s. */ }
            then action linkDegraded { doc /* Environmental causes (range, spray and rain, multipath over water, low antenna height, shadowing; injected on M/S) make R1 or R2 unsatisfied; communication with GCS degraded. */ }
            then decide;
                if level == AuthorityLevel::L5 then conservativeParameters;
                else recordAssessment;
            action conservativeParameters { doc /* L5: lower cruise speed; safety preserved, timeliness decreased. */ }
            then action anticipateFailsafe { doc /* Estimate the time left before the FCS link-loss failsafe fires; plan the fallback to take effect before it (AN-10). */ }
            then action linkLostR3 { doc /* Link lost and R3 expires; no alternative for communication with GCS. */ }
            then decide;
                if returnPreservesMoreValue then returnToLastLink;
                else landInPlace;
            action returnToLastLink { doc /* Fallback objective: return to last waypoint with link, then land or loiter. */ }
            then noFailsafeInterference;
            action landInPlace { doc /* Fallback objective: immediate water landing, wait for link or recovery. */ }
            then noFailsafeInterference;
            action recordAssessment { doc /* A-1 (L1): would-have adaptation and timing vs FCS failsafe and crew actions. */ }
            then noFailsafeInterference;
            action noFailsafeInterference { doc /* A3Sys never interferes with the FCS failsafe (P-2): if it fires first, A3Sys records it, stops its own objective change and reports. */ }
            then done;
        }

        use case def S9_InternalFailure :> A3SysScenario {
            subject :>> a3sys;
            doc /* S9 - A3Sys internal failure. */
            actor operator : C2Operator;
            attribute :>> scenarioId = "S9";
            first start;
            then action exceptionOrTimeout { doc /* Reasoner exception, time-budget overrun or inconsistent self-model. */ }
            then action enterFault { doc /* Fault: no adaptations, STATIC mode, configuration in use kept and its label reported, effectors deactivated, flag raised; banner shows Fault. */ }
            then action craftUnaffected { doc /* Stack, FCS and RPIC continue unaffected. On A3Sys-M/S the internal faults are injected to verify fail silent. */ }
            then done;
        }

        use case def S10_PostRunEvaluation :> A3SysScenario {
            subject :>> a3sys;
            doc /* S10 - Post-run evaluation (L0). */
            actor evaluator : Evaluator;
            attribute :>> scenarioId = "S10";
            attribute :>> levels = AuthorityLevel::L0;
            first start;
            then action loadLogs { doc /* Load run logs, including the A-1 monitoring-mode logs through the adapters; same release and self-model. */ }
            then action reproduceDecisions { doc /* Reproduce assessments and decisions; compare with pilot and autonomy commands and, for M/S runs, with the injected ground truth. */ }
            then action feedFindings { doc /* False alarms, missed detections, useful anticipations, latency. */ }
            then done;
        }

        use case def S11_ProhibitedActions :> A3SysScenario {
            subject :>> a3sys;
            doc
            /*
             * S11 - What A3Sys must not do: command actuators; change FCS software or parameters;
             * switch propulsion, actuator or FCS power; override, delay or mask an RPIC command,
             * an Abort call or an FCS failsafe; act above the level or ceiling; raise its own
             * level; act outside the self-model knowledge or the hard constraints (P-3); use
             * NOT-VERIFIED configurations in STATIC mode or outside Table 10; offer fault injection
             * in the A-1 deployment configuration; change its own model, code or configuration
             * during a live run; send information directly to the RPIC.
             */
            attribute :>> scenarioId = "S11";
        }

        use case def S12_EnduranceUnderestimation :> A3SysScenario {
            subject :>> a3sys;
            doc /* S12 - Underestimation of energy endurance (D7.2 scenario 2; detailed on A3Sys-S). */
            actor supervisory : SupervisoryInterface;
            attribute :>> scenarioId = "S12";
            attribute :>> detailedOnSil = true;
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L5);
            attribute rtlFeasible : Boolean;
            first start;
            then action planWithPrediction { doc /* Mission planned with the predicted power demand and a reserve. */ }
            then action demandHigherThanPredicted { doc /* Headwind, sea state, drag or faster battery drain (injected on M/S). */ }
            then action estimateInsufficient { doc /* BMS, AiG monitors, power-demand estimator: energy insufficient with reserve; time to the FCS battery failsafe anticipated (AN-10). */ }
            then action markPredictedUnachievable { doc /* Reach destination predicted unachievable; no substitution restores margin. */ }
            then decide;
                if rtlFeasible then returnToLaunch;
                else landAtSafeLocation;
            action returnToLaunch { doc /* Objective: Return To Launch. */ }
            then informSupervisory;
            action landAtSafeLocation { doc /* Objective: land at a nearby safe location. */ }
            then informSupervisory;
            action informSupervisory { doc /* Console, GCS and T5.4 informed; fallback before the FCS battery failsafe, which prevails if it fires first (P-2); on A-1 (if deployed) a would-have decision only. */ }
            then done;
        }

        use case def S13_AuthorityChange :> A3SysScenario {
            subject :>> a3sys;
            doc /* S13 - Authority level change and enforcement (demonstrated on A3Sys-M). */
            actor operator : C2Operator;
            actor md : MissionDirector;
            actor mc : MissionCommander;
            actor console : A3SysControlConsole;
            attribute :>> scenarioId = "S13";
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L3, AuthorityLevel::L4, AuthorityLevel::L5);
            first start;
            then action selectL4 { doc /* At L2 the operator selects L4; console asks confirmation and shows the ceiling. */ }
            then action checkAndActivate { doc /* L4 <= ceiling; activate L3, L4 interfaces; then announce; banner updated; logged. */ }
            then action aboveCeilingRefused { doc /* Variation: on A-1 (ceiling L2) L3-L5 not offered; forced request refused and logged. */ }
            then action outOfLevelRefused { doc /* Variation: injected L5 objective change at L4 refused by the guard; violation logged; level lowered to L1. */ }
            then action lowerInOneAction { doc /* Variation: C2O lowers on MC request; interfaces deactivated before announcement; pending confirmations cancelled. */ }
            then action consoleLoss { doc /* Variation: console closed; lower to console-loss level; A3Sys keeps running. */ }
            then done;
        }

        use case def S14_LaptopDevelopment :> A3SysScenario {
            subject :>> a3sys;
            doc /* S14 - Developing and testing on a laptop and in simulation (A3Sys-M and A3Sys-S, L0-L5). */
            actor developer : A3SysDeveloper;
            actor mockups : MockupSuite;
            attribute :>> scenarioId = "S14";
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL);
            attribute :>> levels = (AuthorityLevel::L0, AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L3, AuthorityLevel::L4, AuthorityLevel::L5);
            first start;
            then action launchOffline { doc /* Launch A3Sys-M with the console, network disabled. */ }
            then action selectScenarioAndSeed { doc /* e.g. S8 with a seed; mockups script the mission and faults. */ }
            then action runEachLevel { doc /* L1 would-have, L2 advisory, L3 shadow, L4 confirmed, L5 objective change. */ }
            then action replayAtL0 { doc /* Replay and check decisions are reproduced. */ }
            then action runHeadlessInCi { doc /* Same scenarios headless in CI on every change, with the faults defined in scenario files. */ }
            then action injectOnSil { doc /* On A3Sys-S, the same console and scenario files inject faults into the SIL; detection latency, false alarms and missed faults measured against the ground truth (PF-06). */ }
            then done;
        }

        use case def S15_TrajectoryValidation :> A3SysScenario {
            subject :>> a3sys;
            doc /* S15 - Trajectory and mission validation for guidance (T7.1 c). */
            actor stack : AutonomyStack;
            attribute :>> scenarioId = "S15";
            first start;
            then action requestValidation { doc /* Local planner asks A3Sys to validate a new trajectory. */ }
            then action checkAgainstModel { doc /* Capabilities, sea state envelope, energy reserve. */ }
            then action answer { doc /* Valid, or not valid with reasons and binding constraint; informative, from L1. */ }
            then done;
        }

        use case def S16_PowerDemand :> A3SysScenario {
            subject :>> a3sys;
            doc /* S16 - Power-demand estimation for WIG mission phases (T7.3.2; off line on A3Sys-M, with A3Sys-S power data). */
            actor designer : PowerSystemDesigner;
            actor developer : A3SysDeveloper;
            attribute :>> scenarioId = "S16";
            attribute :>> deployments = DeploymentKind::DEPLOY_M;
            attribute :>> levels = AuthorityLevel::L0;
            first start;
            then action requestPhases { doc /* Take-off, landing, sudden avoidance, strong winds. */ }
            then action runScenarios { doc /* Parametric studies on A3Sys-M, calibrated with the power and energy logged in the A3Sys-S runs of S8, S12 and S17. */ }
            then action deliverEstimates { doc /* To T4.1/T4.2; same model used on line by the anticipator. */ }
            then done;
        }

        use case def S17_MainSensorDegradation :> A3SysScenario {
            subject :>> a3sys;
            doc /* S17 - Loss or degradation of main sensors (synthesis of S3, S4, S5; D7.2 scenario 3; detailed on A3Sys-S; A3Sys-M/S up to L5). */
            actor c2o : C2Operator;
            actor stack : AutonomyStack;
            actor aig : AigNetwork;
            attribute :>> scenarioId = "S17";
            attribute :>> detailedOnSil = true;
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL);
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2, AuthorityLevel::L3, AuthorityLevel::L4, AuthorityLevel::L5);
            attribute :>> craftModes = "IGE cruise";
            attribute verifiedAlternativeExists : Boolean;
            attribute dynamicMode : Boolean;
            attribute powerCycleRecovers : Boolean;

            first start;
            then action sensorLostOrDegraded { doc /* Laser altimeter or GNSS lost, or LiDAR / EO range or GNSS quality degraded; injected on M/S (C-23). */ }
            then action identifyImpact { doc /* Affected functions (height estimation, global localisation, obstacle detection) and objectives. */ }
            then action powerCycle { doc /* Variation (L4+): power-cycle the sensor node through the AiG network. */ }
            then decide;
                if powerCycleRecovers then fcsUnaffected;
                else searchAlternatives;
            action searchAlternatives { doc /* Other main sensors, degraded configurations, FCS internal sensors (barometers, IMUs, magnetometer through MAVLink), available only while the FCS reports them healthy. Variations run on A3Sys-S (hybrid form): S17f, the FMS air data also lost, so height from the FCS internal sensors; S17b, then one barometer of the FCS fails in SITL, ArduPilot clears its health flag and no alternative is left (P-7) while the FCS flies on its second barometer. */ }
            then decide;
                if verifiedAlternativeExists then selectAndApply;
                if not verifiedAlternativeExists and dynamicMode then assembleDynamic;
                else recommendFallback;
            action assembleDynamic { doc /* Variation (DYNAMIC): assemble a configuration, label it NOT-VERIFIED, check the hard constraints, run it on the shadow stack (L3); at L4 only with confirmation (Table 10). */ }
            then selectAndApply;
            action selectAndApply { doc /* Select the alternative preserving most value; execution by level: would-have (L1), advisory (L2), shadow (L3), confirmed (L4), automatic (L5). */ }
            then fcsUnaffected;
            action recommendFallback { doc /* No alternative meets the requirements at the current speed: recommend (L2) or request (L5) a speed reduction or a fallback objective. */ }
            then fcsUnaffected;
            action fcsUnaffected { doc /* The FCS and the RPIC are unaffected in all cases. */ }
            then done;
        }

        use case def S18_PrimaryComputerLoss :> A3SysScenario {
            subject :>> a3sys;
            doc /* S18 - Loss of the primary companion computer (A3Sys-M/S, L3-L5; C-22). On A-1 only if a secondary computer is installed (TBD-21). */
            actor c2o : C2Operator;
            actor aig : AigNetwork;
            attribute :>> scenarioId = "S18";
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL);
            attribute :>> levels = (AuthorityLevel::L2, AuthorityLevel::L3, AuthorityLevel::L4, AuthorityLevel::L5);
            attribute :>> craftModes = "IGE cruise";
            attribute degradedStackSustainsMission : Boolean;

            first start;
            then action primaryStops { doc /* Hardware fault or overload; its nodes stop publishing (injected on M/S). */ }
            then action detectLoss { doc /* A3Sys, on the secondary computer or restarted there, detects the loss from missing nodes and AiG condition monitoring. */ }
            then action findSingleComputerConfiguration { doc /* Functions hosted on the primary; configuration that can run on the secondary alone. */ }
            then action failover { doc /* L4 confirmed or L5 automatic: start the essential nodes on the secondary; L3: exercised on the shadow stack. Report degraded capabilities and value change. */ }
            then decide;
                if degradedStackSustainsMission then powerCyclePrimary;
                else fallbackObjective;
            action fallbackObjective { doc /* Select (L5) or recommend (L2) a fallback objective. */ }
            then powerCyclePrimary;
            action powerCyclePrimary { doc /* Variation: power-cycle the primary through the AiG network (C-18); if it recovers, migrate nodes back. */ }
            then done;
        }

        use case def S19_TakeOffWithPayload :> A3SysScenario {
            subject :>> a3sys;
            doc /* S19 - Take-off with payload (A3Sys-M, S; A3Sys-C on A-1 if deployed, L1-L2). The mission reports the loaded take-off mass. */
            actor md : MissionDirector;
            actor mc : MissionCommander;
            actor evaluator : Evaluator;
            attribute :>> scenarioId = "S19";
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL, DeploymentKind::DEPLOY_SOI);
            attribute :>> levels = (AuthorityLevel::L1, AuthorityLevel::L2);
            attribute :>> craftModes = "Ground, pre-flight; hump, take-off";
            attribute massAboveClearance : Boolean;

            first start;
            then action reportMass { doc /* The mission reports the take-off mass: 91.1 kg measured empty mass plus payload (D8.3). */ }
            then action checkMass { doc /* Requirement takeoff_mass: mass against the cleared take-off mass (95 kg until the wing is load-tested to the full design root bending moment, D8.3). */ }
            then decide;
                if massAboveClearance then recommendReducePayload;
                else humpThrust;
            action recommendReducePayload { doc /* Take-off at risk; no adaptation in the catalogue (P-7): recommendation to reduce the payload, would-have at L1, advisory at L2. Nothing reaches the craft. */ }
            then done;
            action humpThrust { doc /* Variation: in the hump, the thrust needed is scaled to the loaded mass (3.3 N/kg); a degraded pusher that is enough for the empty craft is not enough with payload: recommendation to abort take-off (S7). */ }
            then done;
        }

        use case s1 : S1_PreMissionReadiness;
        use case s2 : S2_NominalRun;
        use case s3 : S3_AltimeterLoss;
        use case s4 : S4_GnssDegradation;
        use case s5 : S5_PerceptionAtSpeed;
        use case s6 : S6_RisingSeaState;
        use case s7 : S7_TakeOffShortfall;
        use case s8 : S8_GcsLinkLoss;
        use case s9 : S9_InternalFailure;
        use case s10 : S10_PostRunEvaluation;
        use case s11 : S11_ProhibitedActions;
        use case s12 : S12_EnduranceUnderestimation;
        use case s13 : S13_AuthorityChange;
        use case s14 : S14_LaptopDevelopment;
        use case s15 : S15_TrajectoryValidation;
        use case s16 : S16_PowerDemand;
        use case s17 : S17_MainSensorDegradation;
        use case s18 : S18_PrimaryComputerLoss;
        use case s19 : S19_TakeOffWithPayload;
    }

    /* ======================================================================================== */
    package Sequences {
        doc /* Interaction sequences (OpsCon Figure 7 and scenario S13). */

        attribute def ComponentError;
        attribute def StatusUpdate;
        attribute def ConfirmationRequest;
        attribute def Confirmation;
        attribute def ActivateEstimator;
        attribute def LevelCheck;
        attribute def LevelOk;
        attribute def Refusal;
        attribute def ViolationReport;

        occurrence def S3AltimeterSequence {
            doc /* Figure 7: S3 at L4 on A3Sys-M/S. */
            part altimeterObserver { event occurrence sendError; }
            part metacontroller {
                event occurrence receiveError;
                then event occurrence sendConfirmationRequest;
                then event occurrence receiveConfirmation;
                then event occurrence sendActivate;
                then event occurrence sendSituation;
            }
            part console {
                event occurrence receiveConfirmationRequest;
                then event occurrence sendConfirmation;
                then event occurrence receiveSituation;
            }
            part reconfigurationExecutor {
                event occurrence receiveActivate;
                then event occurrence sendLevelCheck;
                then event occurrence receiveLevelOk;
                then event occurrence sendLifecycle;
            }
            part authorityManager {
                event occurrence receiveLevelCheck;
                then event occurrence sendLevelOk;
            }
            part activeStack { event occurrence receiveLifecycle; }

            message errorMsg of ComponentError from altimeterObserver.sendError to metacontroller.receiveError;
            message confirmRequest of ConfirmationRequest from metacontroller.sendConfirmationRequest to console.receiveConfirmationRequest;
            message confirmMsg of Confirmation from console.sendConfirmation to metacontroller.receiveConfirmation;
            message activateMsg of ActivateEstimator from metacontroller.sendActivate to reconfigurationExecutor.receiveActivate;
            message levelCheck of LevelCheck from reconfigurationExecutor.sendLevelCheck to authorityManager.receiveLevelCheck;
            message levelOk of LevelOk from authorityManager.sendLevelOk to reconfigurationExecutor.receiveLevelOk;
            message lifecycleMsg of LifecycleRequest from reconfigurationExecutor.sendLifecycle to activeStack.receiveLifecycle;
            message situationMsg of SituationUpdate from metacontroller.sendSituation to console.receiveSituation;
        }

        occurrence def S13EnforcementSequence {
            doc /* S13 raise to L4, then injected out-of-level L5 action refused and level lowered to L1. */
            part console {
                event occurrence sendRaise;
                then event occurrence receiveL4;
                then event occurrence receiveViolation;
                then event occurrence receiveL1;
            }
            part authorityManager {
                event occurrence receiveRaise;
                then event occurrence announceL4;
                then event occurrence receiveViolation;
                then event occurrence announceL1;
            }
            part faultInjector { event occurrence sendDefectiveDecision; }
            part objectiveClient {
                event occurrence receiveDefectiveDecision;
                then event occurrence sendViolation;
            }

            message raise of LevelChangeRequest from console.sendRaise to authorityManager.receiveRaise;
            message l4 of AuthorityState from authorityManager.announceL4 to console.receiveL4;
            message defective of CommandPathRequest from faultInjector.sendDefectiveDecision to objectiveClient.receiveDefectiveDecision;
            message violation of ViolationReport from objectiveClient.sendViolation to authorityManager.receiveViolation;
            message l1 of AuthorityState from authorityManager.announceL1 to console.receiveL1;
        }

        occurrence s3Sequence : S3AltimeterSequence;
        occurrence s13Sequence : S13EnforcementSequence;
    }
}
