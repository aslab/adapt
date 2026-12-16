/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysArchitecture.sysml - package A3SysArchitecture
 * Baseline: A3Sys OpsCon v3.0, sections 3.3, 5.3, 5.4 (Figures 1, 4, 6; Tables 5, 6, 9, 10)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysArchitecture {
    doc
    /*
     * Structure of A3Sys (model v3.0) and of the systems it is deployed over.
     *
     *   Messages        items exchanged; every A3Sys output carries the level in force (AU-07)
     *   Ports           port definitions (provider side; users connect through conjugated ports)
     *   Interfaces      interface definitions
     *   Core            the A3Sys core: self-model, observers, metacontroller, anticipator,
     *                   authority manager and the effect points, each behind an authority guard;
     *                   the application interface through which an application supplies its
     *                   observation, evaluation and reconfiguration (A3Sys 09)
     *   Console         the independent A3Sys Control Console (OpsCon 5.3.2)
     *   Testing         the fault injector of A3Sys-M and A3Sys-S (C-23; never on A-1, CO-12)
     *   ConfigurationGeneration    generators of dynamic assemblies (AD-16): built-in, future, mock
     *   ConfigurationVerification  run-time verifiers of dynamic assemblies (AD-15; future work)
     *   Release         the A3Sys package as release unit and the deployment configuration
     *   AirshipSystems  the as-built A-1 and its ground segment (one FCS with its internal
     *                   sensors and failsafes; one companion computer, a secondary one modelled;
     *                   FMS command path physically disconnected under the current arrangement)
     *   Mockups         the mockups of A3Sys-M
     *   Deployments     the contexts A3Sys-M, A3Sys-S (target form through ROS 2, and the hybrid
     *                   form with ArduPlane SITL and the mockups that ran S8, S12 and S17),
     *                   A3Sys-C on HIL/ironbird and A3Sys-C on A-1
     *                   (A3Sys-C available, not deployed within the project; HIL only if requested)
     */

    private import ScalarValues::*;
    private import A3SysMetamodel::AuthorityLevel;
    private import A3SysMetamodel::Permits;
    private import A3SysMetamodel::LevelRank;
    private import A3SysMetamodel::Catalogue;
    private import A3SysMetamodel::ApplicationModel;
    private import A3SysMetamodel::RuntimeOntology;
    private import A3SysMetamodel::AdaptationModeKind;
    private import A3SysMetamodel::ConfigurationLabelKind;
    private import A3SysMetamodel::FcsFailsafe;
    private import A3SysMetamodel::VerificationMethodKind;
    private import A3SysMetamodel::ConfigurationVerdictKind;
    private import A3SysMetamodel::VerificationEvidence;
    private import A3SysMetamodel::GenerationMethodKind;
    private import A3SysMetamodel::DynamicAssembly;

    /* ======================================================================================== */
    package Messages {
        doc /* Items exchanged through ports. */

        /* DeploymentKind is defined in the metamodel (it also restricts application-model elements) and re-exported here. */
        public import A3SysMetamodel::DeploymentKind;

        enum def StackKind {
            doc /* Active stack: guides the craft. Shadow stack: same software, outputs connected to nothing (OpsCon 5.4). */
            ACTIVE;
            SHADOW;
        }

        enum def DiagnosticLevelKind {
            OK;
            WARN;
            ERROR;
            STALE;
        }

        enum def LevelChangeSourceKind {
            CONSOLE;
            GCS;
            FMS;
            CREW_VIA_C2O;
            AUTOMATIC;
        }

        enum def FaultClassKind {
            doc /* Classes of injected faults (C-23). */
            EXTERNAL       { doc /* Sensor loss, freezing or noise; node crash; link degradation or loss; battery drain; computer loss. */ }
            ENVIRONMENTAL  { doc /* Sea state, fog, GNSS interference. */ }
            INTERNAL       { doc /* Reasoner exception or time-out, inconsistent self-model, stale level, defective decision (S9, S13). */ }
        }

        enum def CommandPathRequestKind {
            SET_OBJECTIVE;
            SET_PARAMETERS;
            SET_MISSION;
            SET_MODE;
            REPLAN;
        }

        abstract item def A3SysOutput {
            doc /* Any output of A3Sys: stamped with the authority level in force when it was produced (OpsCon 5.3.1 item 6). */
            attribute levelStamp : AuthorityLevel;
            attribute timeStamp : Real;
        }

        /* Inputs ----------------------------------------------------------------------------- */
        item def DiagnosticStatus {
            doc /* diagnostic_msgs/DiagnosticStatus (or equivalent) from an autonomy-stack node (AS-02). */
            attribute hardwareId : String;
            attribute name : String;
            attribute level : DiagnosticLevelKind;
            attribute keyValues : String[0..*];
        }
        item def PowerMonitorData { doc /* AiG node power, current, over-current alerts and fuse status (INA260 monitors). */ }
        item def BatteryState { doc /* BMS state of charge, voltage, current, temperature. */ attribute stateOfCharge : Real; }
        item def RcMsg {
            doc /* ardupilot_msgs/msg/Rc on /ap/rc: link status and RSSI. */
            attribute is_connected : Boolean;
            attribute receiver_rssi : Real;
        }
        item def TimesyncStatusMsg {
            doc /* mavros_msgs/msg/TimesyncStatus on /mavros/timesync_status: round-trip time. */
            attribute round_trip_time_ms : Real;
        }
        item def FlightModeState { doc /* Current FCS flight mode. */ attribute mode : String; }
        item def FailsafeEvent { doc /* FCS failsafe triggered (RC/GCS link, battery, GNSS, ...). */ attribute failsafe : String; }
        item def FailsafeParameters { doc /* FCS failsafe parameters read through MAVLink: action, timeout and RTL altitude per failsafe (TBD-18). */ item failsafes : FcsFailsafe[0..*]; }
        item def FcsSensorData { doc /* Raw / scaled IMU, barometer and magnetometer data of the sensors inside the flight controller, read through MAVLink (TBD-19). */ attribute sensorId : String; }
        item def EkfStatus { doc /* FCS EKF status (innovations, lane health). */ }
        item def FcsSensorHealth {
            doc /* Health of the sensors inside the flight controller as the FCS reports it (MAVLink SYS_STATUS: present, enabled and healthy flags of the barometers, gyros, accelerometers and GNSS). ArduPilot reports a sensor class healthy only if every instance is. */
            attribute unhealthy : String[0..*];
        }
        item def GcsHeartbeat { doc /* MAVLink HEARTBEAT of the ground control station; the FCS GCS failsafe fires when none arrives for its time-out. */ }
        item def BatteryReset { doc /* MAV_CMD_BATTERY_RESET: sets the remaining capacity of an FCS battery monitor (A3Sys-S hybrid form: from the energy model of the mockups). */ attribute remainingPercent : Real; }
        item def HostStatus { doc /* Status of a companion computer: alive, load, hosted nodes (from AiG condition monitoring and node heartbeats). */ attribute host : String; attribute alive : Boolean; attribute load : Real; }
        item def SituationalModel { doc /* T6.4 WIG-centred situational-awareness model: obstacles, traffic (AIS), conditions. */ }
        item def SeaSurfaceModel { doc /* WP6 T6.3 sea-surface model and swell data. */ }
        item def TrackedTargets { doc /* Tracked targets from perception fusion and AIS. */ }
        item def MissionDefinition { doc /* Goals, route and constraints from the global planner / GCS. */ }
        item def SensorData { doc /* Raw sensor measurements. */ }
        item def OntologyDocument { doc /* Self-model ontology (OWL) of a deployment. */ attribute filePath : String; }
        item def LogFile { doc /* Recorded A3Sys and craft logs used for L0 replay, including the A-1 monitoring-mode logs (AS-04). */ attribute filePath : String; attribute fromA1 : Boolean; }

        /* Requests to A3Sys ------------------------------------------------------------------ */
        item def LevelChangeRequest {
            doc /* Request to raise (console only, confirmed) or lower (anyone) the authority level. */
            attribute targetLevel : AuthorityLevel;
            attribute raise : Boolean;
            attribute confirmed : Boolean;
            attribute source : LevelChangeSourceKind;
        }
        item def AdaptationConfirmation { doc /* Operator confirmation or rejection of an L4 adaptation. */ attribute adaptationId : String; attribute approved : Boolean; }
        item def PreApproval { doc /* Named subset of pre-approvable adaptations approved for a run (AU-11). */ attribute adaptationIds : String[0..*]; }
        item def ReplayRequest { doc /* Start an L0 replay of a log file. */ attribute logPath : String; }
        item def GenerationRequest { doc /* Request for dynamic assemblies (AD-16): the function to restore, the self-model snapshot (with unavailable components and functions), the maximum number of candidates and the time budget. */ attribute requestId : String; attribute functionId : String; attribute snapshotId : String; attribute maxCandidates : Integer; attribute timeBudgetS : Real; }
        item def GenerationResult { doc /* Candidate dynamic assemblies, all NOT-VERIFIED, each with the generator method (AD-16). */ attribute requestId : String; item assemblies : DynamicAssembly[0..*]; }
        item def VerificationRequest { doc /* A dynamic assembly to verify (by reference to the run-time ontology), the current self-model snapshot and the time budget (AD-15). */ attribute assemblyId : String; attribute snapshotId : String; attribute timeBudgetS : Real; }
        item def VerificationResult { doc /* Verdict and evidence for a dynamic assembly (AD-15). */ attribute assemblyId : String; item evidence : VerificationEvidence; }
        item def ModeChangeRequest { doc /* Request to change the adaptation mode (P-11): DYNAMIC only by the operator at the console, within the highest mode; STATIC by anyone. */ attribute targetMode : AdaptationModeKind; attribute source : LevelChangeSourceKind; }
        item def ScenarioSelection { doc /* Where fault injection is enabled (A3Sys-M, A3Sys-S): scenario identifier (S1-S19) and seed. */ attribute scenarioId : String; attribute seed : Integer; }
        item def FaultInjection { doc /* Where fault injection is enabled (A3Sys-M, A3Sys-S; never A-1, CO-12): fault to inject into a mockup, the SIL or A3Sys internals. */ attribute faultId : String; attribute faultClass : FaultClassKind; attribute target : String; }
        item def InjectedFaultRecord { doc /* Ground truth: every injected fault, time-stamped and labelled (P-5). */ attribute faultId : String; attribute faultClass : FaultClassKind; attribute timeStamp : Real; }
        item def TrajectoryValidationRequest { doc /* Trajectory or mission to be validated (T7.1 c). */ }

        /* A3Sys outputs ---------------------------------------------------------------------- */
        item def AuthorityState :> A3SysOutput {
            doc /* Published by the authority manager with a heartbeat (AU-03). */
            attribute level : AuthorityLevel;
            attribute ceiling : AuthorityLevel;
            attribute mode : AdaptationModeKind;
            attribute maxMode : AdaptationModeKind;
            attribute faultInjectionEnabled : Boolean;
            attribute deployment : DeploymentKind;
            attribute application : String;   // name of the loaded application, e.g. myrobot
            attribute fault : Boolean;
            attribute heartbeat : Natural;
        }
        item def SituationUpdate :> A3SysOutput { doc /* Status of all subsystems as A3Sys believes it (incl. companion computers, FCS failsafe state and time to failsafe), and of components, functions, objectives, values; anticipations; energy. */ }
        item def ConfigurationUpdate :> A3SysOutput { doc /* Configuration in use per function; feasible alternatives with label, value, hard-constraint result and verifier verdict; shadow vs active; history of changes in the run. */ }
        item def DecisionRecord :> A3SysOutput { doc /* Pending, executed or would-have decision with reasons, value changes, label and mode in force. */ attribute executed : Boolean; attribute label : ConfigurationLabelKind; attribute mode : AdaptationModeKind; }
        item def Advisory :> A3SysOutput { doc /* Recommendation or finding for the crew (L2). */ attribute text : String; }
        item def ReadinessReport :> A3SysOutput { doc /* Pre-mission readiness report (S1). */ }
        item def NoAlternativeReport :> A3SysOutput { doc /* Explicit "no adaptation available" report (P-7). */ }
        item def A3SysSummary :> A3SysOutput { doc /* Summary for the GCS and the T5.4 interface; always includes the current level (P-10). */ attribute currentLevel : AuthorityLevel; }
        item def LogRecord :> A3SysOutput { doc /* Log record (P-5). */ }
        item def TrajectoryValidationResult :> A3SysOutput { doc /* Valid, or not valid with reasons and binding constraint. */ attribute valid : Boolean; attribute bindingConstraint : String; }
        item def LifecycleRequest :> A3SysOutput { doc /* ROS 2 lifecycle transition, remapping or parameter set of the selected configuration; node start, stop or migration to a companion computer (C-22). */ attribute node : String; attribute stack : StackKind; attribute host : String[0..1]; attribute label : ConfigurationLabelKind; }
        item def LoadSwitchCommand :> A3SysOutput { doc /* Power state of a non-flight-critical node through the AiG network. */ attribute node : String; attribute powerOn : Boolean; }
        item def CommandPathRequest :> A3SysOutput { doc /* Objective, parameter, mission or mode request through the FMS command path (L5). */ attribute kind : CommandPathRequestKind; attribute argument : String; }

        /* AIRSHIP internal flows ------------------------------------------------------------- */
        item def Setpoints { doc /* Guidance setpoints, mission and mode requests from the FMS to the FCS. */ }
        item def ActuatorCommand { doc /* Control-surface, motor and waterjet commands. */ }
        item def ElectricPower;
        item def MavlinkMessage { doc /* MAVLink v2 message over the 433 / 866 MHz links. */ }
        item def PilotCommand { doc /* RPIC control inputs. */ }
        item def VoiceCallout { doc /* Crew radio callout (standard phraseology, D3.3). */ }
    }

    /* ======================================================================================== */
    package Ports {
        doc /* Port definitions, provider (publisher / server) side; users connect through conjugated ports (~). */
        private import Messages::*;

        port def DiagnosticsPort { out item diagnostic : DiagnosticStatus; }
        port def PowerMonitorPort { out item powerData : PowerMonitorData; out item battery : BatteryState; }
        port def FcsTelemetryPort {
            doc /* ArduPilot ROS 2 interface and MAVROS topics (/ap/rc, /mavros/timesync_status, mode, failsafes and their parameters, battery, internal sensors, EKF status). */
            out item rc : RcMsg;
            out item timesync : TimesyncStatusMsg;
            out item mode : FlightModeState;
            out item failsafe : FailsafeEvent;
            out item failsafeParameters : FailsafeParameters;
            out item battery : BatteryState;
            out item fcsSensors : FcsSensorData;
            out item sensorHealth : FcsSensorHealth;
            out item ekf : EkfStatus;
        }
        port def HostStatusPort { doc /* Companion-computer status (C-22). */ out item host : HostStatus; }
        port def EnvironmentPort { out item situation : SituationalModel; out item seaSurface : SeaSurfaceModel; out item targets : TrackedTargets; }
        port def MissionPort { out item mission : MissionDefinition; }
        port def TrajectoryValidationPort {
            doc /* Service offered by A3Sys to guidance (server side). */
            in item request : TrajectoryValidationRequest;
            out item result : TrajectoryValidationResult;
        }
        port def LifecyclePort { doc /* Lifecycle / configuration service of an autonomy stack (server side). */ in item request : LifecycleRequest; }
        port def LoadSwitchPort { doc /* AiG load-switching service (server side). */ in item command : LoadSwitchCommand; }
        port def CommandPathPort { doc /* FMS command-path service: objective, mission, parameter and mode requests (server side). */ in item request : CommandPathRequest; }
        port def AuthorityStatePort { doc /* Authority bus: current level, ceiling and heartbeat. */ out item authorityState : AuthorityState; }
        port def LevelChangePort { doc /* Level change requests accepted by A3Sys (server side). */ in item request : LevelChangeRequest; }
        port def ConsoleLinkPort {
            doc /* A3Sys side of the console link. */
            out item authority : AuthorityState;
            out item situation : SituationUpdate;
            out item configuration : ConfigurationUpdate;
            out item decision : DecisionRecord;
            out item advisory : Advisory;
            out item groundTruth : InjectedFaultRecord;
            in item levelChange : LevelChangeRequest;
            in item modeChange : ModeChangeRequest;
            in item confirmation : AdaptationConfirmation;
            in item preApproval : PreApproval;
            in item replay : ReplayRequest;
            in item scenario : ScenarioSelection;
            in item fault : FaultInjection;
        }
        port def SummaryPort { out item summary : A3SysSummary; }
        port def LogPort { out item record : LogRecord; }
        port def LogFilePort { out item logFile : LogFile; }
        port def ConfigurationGenerationPort { doc /* Generator side: requests in, candidate assemblies out (AD-16, IF-18). */ in item request : GenerationRequest; out item result : GenerationResult; }
        port def ConfigurationVerificationPort { doc /* Verifier side: requests in, verdicts out (AD-15, IF-17). */ in item request : VerificationRequest; out item result : VerificationResult; }
        port def FaultInjectionPort { doc /* Fault injector side: faults to targets and ground truth to the log (C-23). */ out item fault : FaultInjection; out item groundTruth : InjectedFaultRecord; }
        port def OntologyFilePort { out item document : OntologyDocument; }
        port def SensorDataPort { out item data : SensorData; }
        port def SetpointPort { out item setpoints : Setpoints; }
        port def ActuatorPort { out item command : ActuatorCommand; }
        port def PowerPort { out item power : ElectricPower; }
        port def MavlinkPort { inout item msg : MavlinkMessage; }
        port def MavlinkCompanionPort {
            doc /* Companion-computer MAVLink port of the FCS (FCS side): telemetry, status texts and sensor health out; missions, speed and mode commands and battery resets in. ArduPlane SITL: TCP 5762. */
            out item telemetry : MavlinkMessage;
            out item sensorHealth : FcsSensorHealth;
            in item command : MavlinkMessage;
            in item batteryReset : BatteryReset;
        }
        port def MavlinkGcsPort { doc /* GCS MAVLink port of the FCS (FCS side); the GCS failsafe watches the heartbeats that arrive here. ArduPlane SITL: TCP 5760. */ in item heartbeat : GcsHeartbeat; }
        port def PilotHmiPort { out item command : PilotCommand; }
        port def CalloutPort { out item callout : VoiceCallout; }
    }

    /* ======================================================================================== */
    package Interfaces {
        doc /* Interface definitions between ports. */
        private import Messages::*;
        private import Ports::*;

        interface def DiagnosticsLink {
            end node : DiagnosticsPort;
            end observer : ~DiagnosticsPort;
            flow of DiagnosticStatus from node.diagnostic to observer.diagnostic;
        }
        interface def TelemetryLink {
            doc /* FCS telemetry to A3Sys; read only (SA-06). */
            end fcs : FcsTelemetryPort;
            end observer : ~FcsTelemetryPort;
            flow of RcMsg from fcs.rc to observer.rc;
            flow of TimesyncStatusMsg from fcs.timesync to observer.timesync;
        }
        interface def LifecycleLink {
            end client : ~LifecyclePort;
            end stack : LifecyclePort;
            flow of LifecycleRequest from client.request to stack.request;
        }
        interface def LoadSwitchLink {
            end client : ~LoadSwitchPort;
            end aig : LoadSwitchPort;
            flow of LoadSwitchCommand from client.command to aig.command;
        }
        interface def CommandPathLink {
            doc /* A3Sys objective client to the FMS command path (L5). */
            end client : ~CommandPathPort;
            end fms : CommandPathPort;
            flow of CommandPathRequest from client.request to fms.request;
        }
        interface def SetpointLink {
            doc /* FMS command path to the FCS. Physically disconnected on A-1 under the current arrangement (D8.2). */
            attribute physicallyConnected : Boolean;
            end fms : SetpointPort;
            end fcs : ~SetpointPort;
        }
        interface def AuthorityBus {
            end manager : AuthorityStatePort;
            end effectPoint : ~AuthorityStatePort;
            flow of AuthorityState from manager.authorityState to effectPoint.authorityState;
        }
        interface def ConsoleLink {
            end a3sys : ConsoleLinkPort;
            end console : ~ConsoleLinkPort;
            flow of AuthorityState from a3sys.authority to console.authority;
            flow of LevelChangeRequest from console.levelChange to a3sys.levelChange;
        }
        interface def SummaryLink {
            end a3sys : SummaryPort;
            end receiver : ~SummaryPort;
            flow of A3SysSummary from a3sys.summary to receiver.summary;
        }
        interface def MavlinkLink { end a : MavlinkPort; end b : MavlinkPort; }
        interface def MavlinkCompanionLink {
            doc /* FCS to companion computer over MAVLink, without MAVROS (A3Sys-S hybrid form). Commands reach the FCS only through the FMS command path at L5 (P-2: none while an FCS failsafe is in progress). */
            end fcs : MavlinkCompanionPort;
            end companion : ~MavlinkCompanionPort;
            flow of FcsSensorHealth from fcs.sensorHealth to companion.sensorHealth;
            flow of BatteryReset from companion.batteryReset to fcs.batteryReset;
        }
        interface def EmulatedGcsLink {
            doc /* GCS radio link emulated as a function of the distance between the craft and the GCS at home: nominal up to nominalRangeM; beyond it RSSI falls, round-trip time rises and heartbeats are dropped in proportion; lost beyond loseRangeM, restored below restoreRangeM. The FCS GCS failsafe sees exactly the heartbeats that pass. */
            attribute nominalRangeM : Real;
            attribute loseRangeM : Real;
            attribute restoreRangeM : Real;
            end gcs : ~MavlinkGcsPort;
            end fcs : MavlinkGcsPort;
            flow of GcsHeartbeat from gcs.heartbeat to fcs.heartbeat;
        }
        interface def SensorLink { end sensor : SensorDataPort; end consumer : ~SensorDataPort; }
        interface def ActuationLink { end controller : ActuatorPort; end actuator : ~ActuatorPort; }
        interface def PowerLink { end source : PowerPort; end sink : ~PowerPort; }
    }

    /* ======================================================================================== */
    package Core {
        doc /* The A3Sys core (OpsCon 5.3 b). New code in Python (CO-09); reasoners reused from open source. */
        private import Messages::*;
        private import Ports::*;
        private import Interfaces::*;

        /* Self-model and reasoning ----------------------------------------------------------- */
        part def OwlReasoner {
            doc /* OWL reasoner reused through Owlready2: Pellet or HermiT (Java), Openllet as maintained alternative (CO-09). */
            attribute engine : String = "Pellet";
        }
        part def AdaptationSolver {
            doc /* Optional engine for alternative search where it simplifies the work (e.g. answer-set programming, doc/A3Sys_07). */
            attribute engine : String;
        }
        part def SelfModelManager {
            doc /* Loads the application model of the deployment, checks consistency, holds the self-model: the read-only release ontology (application model and VERIFIED catalogue) and the run-time ontology of dynamic assemblies (SA-01, SA-03, P-3, P-11). */
            port ontologyIn : ~OntologyFilePort;
            item selfModel : ApplicationModel;
            item catalogue : Catalogue;
            item runtimeOntology : RuntimeOntology;
            part reasoner : OwlReasoner;
            part solver : AdaptationSolver[0..1];
        }

        /* Observers (T7.2 item 2) ------------------------------------------------------------- */
        abstract part def Observer { doc /* Turns signals into component statuses and metric values. */ }
        part def DiagnosticsObserver :> Observer { doc /* Generic: /diagnostics. */ port diagnosticsIn : ~DiagnosticsPort; }
        part def MissionObserver :> Observer { doc /* Generic: objective and phase (/a3sys/in/mission). */ port missionIn : ~MissionPort; }
        part def PowerObserver :> ApplicationObserver { doc /* Supplied by the application (A-1: AiG power monitor). */ port powerIn : ~PowerMonitorPort; }
        part def FcsTelemetryObserver :> ApplicationObserver { doc /* Supplied by the application (A-1: FCS telemetry, failsafe state and parameters, internal sensors). Read only (SA-06, SA-11). */ port telemetryIn : ~FcsTelemetryPort; }
        part def HostObserver :> ApplicationObserver { doc /* Supplied by the application: companion-computer status and node allocation (SA-12, C-22). */ port hostIn : ~HostStatusPort; }
        part def EnvironmentObserver :> ApplicationObserver { doc /* Supplied by the application (A-1: wind, sea state, visibility). */ port environmentIn : ~EnvironmentPort; }

        /* Application interface (A3Sys 09) --------------------------------------------------- */
        abstract part def ApplicationObserver :> Observer {
            doc
            /*
             * Observation hook. An application input (topic, bus, file) converted to the
             * generic observations through the self-model observers: component seen, metric
             * values, power nodes, environment, mission and opaque application state.
             */
        }
        part def ApplicationEvaluator {
            doc
            /*
             * Evaluation hook. From the observations of a cycle: derived metrics, predicates
             * (used by catalogue preconditions) and anticipations (threats over a horizon);
             * trajectory validation (AN-09), readiness metrics (S1) and the key metrics shown in
             * the situation. The generic metacontroller, not the evaluator, decides.
             */
        }
        part def EffectorBinding {
            doc
            /*
             * Reconfiguration hook. The service names behind the effect points, from the
             * deployment configuration; an application may instead supply its own transports.
             * The effect points keep their level checks (AU-05..AU-07) whatever the binding.
             */
            attribute reconfigureActive : String;
            attribute reconfigureShadow : String;
            attribute switchLoad : String;
            attribute commandPath : String;
        }
        part def RosApplicationAdapter {
            doc /* ROS 2 side of an application: input subscriptions, extra services and effector entities of its own. */
            attribute adapterSpec : String;
        }
        part def Application {
            doc
            /*
             * Everything A3Sys needs to know about the supervised system beyond its application
             * model: how it is observed, how its states are evaluated and how reconfiguration
             * actions reach it. Loaded at start-up from the deployment configuration
             * (package.module:Class). Without one, the generic application observes only
             * diagnostics, mission and stack configuration and evaluates nothing. Delivered in
             * an application package separate from the generic A3Sys packages (DP-01).
             */
            attribute name : String default "generic";
            attribute pluginSpec : String;
            part observers : ApplicationObserver[0..*];
            part evaluator : ApplicationEvaluator[0..1];
            part effectors : EffectorBinding;
            part rosAdapter : RosApplicationAdapter[0..1];
        }

        /* Metacontroller and anticipator ----------------------------------------------------- */
        part def Metacontroller {
            doc /* Updates the self-model, reasons, searches alternatives (VERIFIED, and in DYNAMIC mode dynamic assemblies from the configuration generator, checked against HardConstraintsSatisfied and, if a verifier is connected, verified), decides according to the level, propagates value changes (AU-04). */
            port authorityIn : ~AuthorityStatePort;
            perform action cycle : A3SysBehavior::AutonomicCycle;
        }
        part def PowerDemandEstimator {
            doc /* Supplied by the application evaluator (A-1). Power demand of mission phases (take-off, landing, sudden avoidance, strong winds); on line and off line (AN-08, T7.3.2). */
        }
        part def TrajectoryValidator {
            doc /* Trajectory and mission validation service for guidance; available from L1, informative (AN-09). */
            port validation : TrajectoryValidationPort;
        }
        part def Anticipator {
            doc /* Projects craft and environment states against thresholds, including the time left before an FCS failsafe fires; feeds predicted statuses (AN-01..AN-07, AN-10). The projections are computed by the application evaluator. */
            ref part evaluator : ApplicationEvaluator[0..1];
            part powerDemand : PowerDemandEstimator;
            part trajectoryValidator : TrajectoryValidator;
        }

        /* Authority manager ------------------------------------------------------------------ */
        part def AuthorityManager {
            doc /* Single authoritative current level (<= ceiling) and adaptation mode (<= highest mode); publishes them with a heartbeat; applies raise and lower rules (AU-02, AU-03, AU-08..AU-10, AU-13, P-11). */
            attribute currentLevel : AuthorityLevel;
            attribute ceiling : AuthorityLevel;
            attribute consoleLossLevel : AuthorityLevel;
            attribute currentMode : AdaptationModeKind;
            attribute maxMode : AdaptationModeKind;
            assert constraint levelWithinCeiling { LevelRank(currentLevel) <= LevelRank(ceiling) }
            assert constraint modeWithinMax { currentMode == AdaptationModeKind::STATIC or maxMode == AdaptationModeKind::DYNAMIC }
            port authorityOut : AuthorityStatePort;
            port levelChangeIn : LevelChangePort;
            exhibit state levels : A3SysBehavior::AuthorityLevelMachine;
            exhibit state modes : A3SysBehavior::AdaptationModeMachine;
        }

        /* Effect points (OpsCon 5.3.1, Table 5) ---------------------------------------------- */
        abstract part def EffectPoint {
            doc
            /*
             * A part of A3Sys that can produce an effect outside A3Sys. It checks the current
             * level itself, immediately before acting (AU-05); its interfaces are inactive while
             * the level is below requiredLevel (AU-06). It also checks the label of the
             * configuration it applies against the adaptation mode and Table 10 (AU-14).
             */
            attribute requiredLevel : AuthorityLevel;
            attribute currentLevel : AuthorityLevel;
            attribute permitted : Boolean = Permits(currentLevel, requiredLevel);
            port authorityIn : ~AuthorityStatePort;
            perform action guardedEffect : A3SysBehavior::GuardedEffect;
        }
        part def Logger :> EffectPoint {
            doc /* Logs and status topic (L0 replay, L1 live). Every record stamped with the level (P-5, AU-07). */
            attribute :>> requiredLevel = AuthorityLevel::L0;
            port logOut : LogPort;
        }
        part def ConsoleGateway :> EffectPoint {
            doc /* A3Sys side of the console link: authority state, situation and decisions for the A3Sys operator (L1). */
            attribute :>> requiredLevel = AuthorityLevel::L1;
            port consoleLink : ConsoleLinkPort;
        }
        part def AdvisoryReporter :> EffectPoint {
            doc /* Advisories to the console, the C2O at the GCS and the T5.4 interface (L2). Never to the RPIC directly. */
            attribute :>> requiredLevel = AuthorityLevel::L2;
            port summaryOut : SummaryPort;
        }
        part def ReconfigurationExecutor :> EffectPoint {
            doc /* Lifecycle transitions, remappings and parameter sets of the selected configuration, including node start, stop and migration between companion computers (FMS failover): shadow stack at L3; active stack at L4 (confirmed / pre-approved; NOT-VERIFIED only confirmed) and L5 (automatic; NOT-VERIFIED only on A3Sys-M/S). */
            attribute :>> requiredLevel = AuthorityLevel::L3;
            attribute activeStackLevel : AuthorityLevel = AuthorityLevel::L4;
            port shadowLifecycleOut : ~LifecyclePort;
            port activeLifecycleOut : ~LifecyclePort;
        }
        part def HardwareReconfigurator :> EffectPoint {
            doc /* Non-flight-critical node power, including the companion computers, through the AiG network (L4 confirmed, L5 automatic). */
            attribute :>> requiredLevel = AuthorityLevel::L4;
            port loadSwitchOut : ~LoadSwitchPort;
        }
        part def ObjectiveMissionClient :> EffectPoint {
            doc /* Fallback objectives, conservative parameters, mission and mode requests through the FMS command path (L5). */
            attribute :>> requiredLevel = AuthorityLevel::L5;
            port commandPathOut : ~CommandPathPort;
        }
        part def GcsBridge :> EffectPoint {
            doc /* Boundary adapter to the GCS / T5.4 interface; drops messages stamped above the current level (AU-07). */
            attribute :>> requiredLevel = AuthorityLevel::L2;
            port summaryIn : ~SummaryPort;
            port summaryOut : SummaryPort;
        }
        part def Replayer {
            doc /* L0 replay of recorded logs through the same release and self-model, including the A-1 monitoring-mode logs through the A3Sys adapters (S10, AS-04, DP-09). */
            port logFileIn : ~LogFilePort;
        }

        /* The core ------------------------------------------------------------------------- */
        part def A3SysCore {
            doc
            /*
             * The A3Sys runtime (ROS 2 nodes). Same code in every deployment (DP-01). Runs on the
             * FMS in A3Sys-C (primary companion computer; the secondary one, where it exists, is
             * its fallback host, AS-01), on a SIL computer in A3Sys-S and on the laptop in A3Sys-M.
             */
            port ontologyIn : ~OntologyFilePort;
            port diagnosticsIn : ~DiagnosticsPort;
            port powerIn : ~PowerMonitorPort;
            port telemetryIn : ~FcsTelemetryPort;
            port hostIn : ~HostStatusPort;
            port environmentIn : ~EnvironmentPort;
            port missionIn : ~MissionPort;
            port validation : TrajectoryValidationPort;
            port levelChangeIn : LevelChangePort;
            port consoleLink : ConsoleLinkPort;
            port summaryOut : SummaryPort;
            port logOut : LogPort;
            port shadowLifecycleOut : ~LifecyclePort;
            port activeLifecycleOut : ~LifecyclePort;
            port loadSwitchOut : ~LoadSwitchPort;
            port commandPathOut : ~CommandPathPort;
            port logFileIn : ~LogFilePort;
            port generationOut : ~ConfigurationGenerationPort;
            port verificationOut : ~ConfigurationVerificationPort;

            part selfModelManager : SelfModelManager;
            part diagnosticsObserver : DiagnosticsObserver;
            part powerObserver : PowerObserver;
            part fcsTelemetryObserver : FcsTelemetryObserver;
            part hostObserver : HostObserver;
            part environmentObserver : EnvironmentObserver;
            part missionObserver : MissionObserver;
            part metacontroller : Metacontroller;
            part configurationGenerator : ConfigurationGeneration::SelfModelConfigurationGenerator;
            part anticipator : Anticipator;
            part authorityManager : AuthorityManager;
            part logger : Logger;
            part consoleGateway : ConsoleGateway;
            part advisoryReporter : AdvisoryReporter;
            part reconfigurationExecutor : ReconfigurationExecutor;
            part hardwareReconfigurator : HardwareReconfigurator;
            part objectiveClient : ObjectiveMissionClient;
            part gcsBridge : GcsBridge;
            part replayer : Replayer;
            part application : Application;

            bind ontologyIn = selfModelManager.ontologyIn;
            bind diagnosticsIn = diagnosticsObserver.diagnosticsIn;
            bind powerIn = powerObserver.powerIn;
            bind telemetryIn = fcsTelemetryObserver.telemetryIn;
            bind hostIn = hostObserver.hostIn;
            bind environmentIn = environmentObserver.environmentIn;
            bind missionIn = missionObserver.missionIn;
            bind validation = anticipator.trajectoryValidator.validation;
            bind levelChangeIn = authorityManager.levelChangeIn;
            bind consoleLink = consoleGateway.consoleLink;
            bind summaryOut = gcsBridge.summaryOut;
            bind logOut = logger.logOut;
            bind shadowLifecycleOut = reconfigurationExecutor.shadowLifecycleOut;
            bind activeLifecycleOut = reconfigurationExecutor.activeLifecycleOut;
            bind loadSwitchOut = hardwareReconfigurator.loadSwitchOut;
            bind commandPathOut = objectiveClient.commandPathOut;
            bind logFileIn = replayer.logFileIn;

            /* Authority bus: every effect point and the metacontroller receive the level (Figure 6). */
            interface : AuthorityBus connect authorityManager.authorityOut to metacontroller.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to logger.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to consoleGateway.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to advisoryReporter.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to reconfigurationExecutor.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to hardwareReconfigurator.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to objectiveClient.authorityIn;
            interface : AuthorityBus connect authorityManager.authorityOut to gcsBridge.authorityIn;
            interface : SummaryLink connect advisoryReporter.summaryOut to gcsBridge.summaryIn;

            exhibit state lifecycle : A3SysBehavior::A3SysLifecycle;
        }
    }

    /* ======================================================================================== */
    package Console {
        doc /* A3Sys Control Console (OpsCon 5.3.2): own graphical application, independent of GCS and T5.4 (CO-11). */
        private import Messages::*;
        private import Ports::*;

        part def AuthorityBanner {
            doc
            /*
             * Permanent banner visible in every view: current level (number and name), ceiling,
             * adaptation mode and deployment, colour-coded by level, with distinct Fault and
             * stale-link indications and a conspicuous fault-injection indicator when enabled.
             * Level and mode changes are announced and acknowledged (CN-02, P-10).
             */
            attribute shownLevel : AuthorityLevel;
            attribute shownCeiling : AuthorityLevel;
            attribute shownMode : AdaptationModeKind;
            attribute faultInjectionShown : Boolean;
            attribute shownDeployment : DeploymentKind;
            attribute faultShown : Boolean;
            attribute staleLinkShown : Boolean;
            attribute alwaysVisible : Boolean = true;
        }
        part def SubsystemsView { doc /* All subsystems as A3Sys believes them: sensors and nodes, AiG and power, companion computers and hosted nodes, FCS mode and failsafe state with time to failsafe, radio links, battery; drill-down to functions, objectives and values (CN-06). */ }
        part def ConfigurationsView { doc /* Configuration in use per function; feasible alternatives with VERIFIED / NOT-VERIFIED label, value, hard-constraint result and verifier verdict; shadow vs active; history of changes (CN-07). */ }
        part def SituationView { doc /* Anticipations and horizon; energy and power demand (CN-03). */ }
        part def DecisionsView { doc /* Pending, executed and would-have adaptations with reasons and value changes; L4 confirmations (CN-04). */ }
        part def ControlPanel { doc /* Raise (confirmed, <= ceiling); lower / disable in one action; select the adaptation mode (<= highest mode); confirm / reject; pre-approve (VERIFIED only); L0 replay incl. A-1 logs (CN-05). */ }
        part def ScenarioPanel { doc /* Where the deployment configuration enables fault injection (A3Sys-M, A3Sys-S): scenario selection, seed, and injection of external, environmental and internal faults, interactively or from a scenario file (CN-08). */ }

        part def A3SysControlConsole {
            doc /* Python GUI with open-source libraries (CO-08, CO-09). A3Sys does not need it to run (CO-11). */
            port link : ~ConsoleLinkPort;
            part banner : AuthorityBanner;
            part subsystemsView : SubsystemsView;
            part configurationsView : ConfigurationsView;
            part situationView : SituationView;
            part decisionsView : DecisionsView;
            part controlPanel : ControlPanel;
            part scenarioPanel : ScenarioPanel[0..1];
        }
    }

    /* ======================================================================================== */
    package Release {
        doc /* The A3Sys package as release unit, and its deployment configurations (DP-01, DP-02, AU-02). */
        private import Messages::*;

        item def DeploymentConfiguration {
            doc
            /*
             * Release-controlled configuration selecting a deployment: application model,
             * catalogue, interfaces, authority ceiling, highest adaptation mode, fault-injection
             * availability and console-loss level. Integrity-checked at start-up, read-only at
             * run time; A3Sys refuses to start if missing or altered.
             */
            attribute deployment : DeploymentKind;
            attribute ceiling : AuthorityLevel;
            attribute consoleLossLevel : AuthorityLevel;
            attribute maxMode : AdaptationModeKind;
            attribute faultInjectionEnabled : Boolean;
            attribute applicationModelFile : String;
            attribute catalogueRelease : String;
            attribute applicationPlugin : String;
            attribute rosAdapter : String;
            attribute effectorServices : String[0..4];
            attribute integrityDigest : String;
            assert constraint consoleLossWithinCeiling { LevelRank(consoleLossLevel) <= LevelRank(ceiling) }
            assert constraint noFaultInjectionOnSoi { deployment != DeploymentKind::DEPLOY_SOI or not faultInjectionEnabled }
        }

        part def A3SysPackage {
            doc
            /*
             * The deliverable: ROS 2 package(s) from the A3Sys repository: the generic packages
             * (core, interfaces, console, mockup harness) and, for each application, its own
             * packages (application plugin, messages, application model, catalogue, deployment
             * configurations, mockups, fault-injection scenarios), under tagged releases (CO-07). Third-party software open
             * source only (CO-08).
             */
            attribute repository : String = "https://github.com/aslab/airship_a3sys";
            attribute license : String = "BSD-3-Clause";
            attribute rosDistro : String = "humble";
            part core : Core::A3SysCore;
            part console : Console::A3SysControlConsole;
            part mockups : Mockups::MockupSuite;
            part faultInjector : Testing::FaultInjector;
            item configurations : DeploymentConfiguration[1..*];
        }
    }

    /* ======================================================================================== */
    package Testing {
        doc /* Fault injection for testing A3Sys (C-23): A3Sys-M and A3Sys-S; HIL bench only if a deployment is requested; never A-1 (CO-12). */
        private import Messages::*;
        private import Ports::*;

        part def FaultInjector {
            doc
            /*
             * A separate element, outside the metacontroller: A3Sys sees only the effects of a
             * fault, as it would a real one. Injects external faults (into mockups or SIL nodes,
             * topics, simulator settings and ArduPilot SITL parameters), environmental conditions
             * and internal A3Sys faults (S9, S13). Driven by the console or by scenario files and a
             * command-line tool (CO-11). Every injected fault is logged as ground truth (P-5).
             * Active only where the deployment configuration enables it.
             */
            attribute enabled : Boolean;
            attribute scenarioFile : String[0..1];
            port faultsOut : FaultInjectionPort;
        }
    }

    /* ======================================================================================== */
    package ConfigurationGeneration {
        doc
        /*
         * Generators of dynamic assemblies (AD-16, C-21). In DYNAMIC mode, when the catalogue
         * offers no VERIFIED alternative, the metacontroller asks a generator for candidate
         * configurations. Every candidate is NOT-VERIFIED, bounded by the knowledge of the
         * self-model, and must then satisfy HardConstraintsSatisfied and, if present, the
         * configuration verifier before selection. The built-in generator runs in every
         * deployment (DP-01); other generators are future work, connected through IF-18.
         */
        private import Ports::*;

        abstract part def ConfigurationGenerator {
            doc /* Builds candidate configurations for a function from the self-model within a time budget and a maximum number of candidates; never acts on the craft; reports how each candidate was derived (inferredFrom). */
            attribute method : GenerationMethodKind;
            attribute timeBudgetS : Real;
            attribute maxCandidates : Integer;
            port generatorLink : ConfigurationGenerationPort;
            perform action assembleConfigurations : A3SysBehavior::AutonomicLoop::AssembleDynamic;
        }

        part def SelfModelConfigurationGenerator :> ConfigurationGenerator {
            doc
            /*
             * Built-in generator, within the project. Capability matching over the self-model:
             * for a function with no usable design, it composes new function designs from
             * available components that realise the capabilities required by the missing
             * dependencies (e.g. FCS barometers for a lost laser altimeter), checks the
             * function requirements they can satisfy and ranks them by expected value. Uses the
             * reasoners of the self-model (OWL classification, rules).
             */
            attribute :>> method = GenerationMethodKind::SELF_MODEL_REASONING;
        }
        part def ConstraintSolvingGenerator :> ConfigurationGenerator {
            doc /* Future work. Encodes the self-model, the function requirements and the hard constraints as an answer-set program or SAT/SMT problem and returns optimal configurations by value; hard constraints satisfied by construction (still re-checked). */
            attribute :>> method = GenerationMethodKind::CONSTRAINT_SOLVING;
        }
        part def SearchBasedGenerator :> ConfigurationGenerator {
            doc /* Future work. Heuristic or evolutionary search over the configuration space, with candidates scored by a configuration verifier (e.g. digital-twin simulation); needs compute beyond the FMS budget (AS-01). */
            attribute :>> method = GenerationMethodKind::SEARCH_BASED;
        }
    }

    /* ======================================================================================== */
    package ConfigurationVerification {
        doc
        /*
         * Run-time verifiers of dynamic assemblies (AD-15). Future work: the A3Sys core
         * defines the interface and the verdict handling; the verifiers below are candidate
         * technologies. Only the mockup (Mockups::MockConfigurationVerifier) is planned within
         * the project. A verifier runs after HardConstraintsSatisfied and before selection;
         * its verdict is evidence, never a label change (P-3, P-11).
         */
        private import Ports::*;

        abstract part def ConfigurationVerifier {
            doc
            /*
             * Checks a dynamic assembly against the function requirements, the hard constraints
             * and the predicted craft and environment states over a horizon, within a time
             * budget, and returns PASSED, FAILED or INCONCLUSIVE with evidence. Must not act on
             * the craft. Time-out counts as INCONCLUSIVE.
             */
            attribute method : VerificationMethodKind;
            attribute timeBudgetS : Real;
            attribute horizonS : Real;
            port verifierLink : ConfigurationVerificationPort;
            perform action checkAssembly : A3SysBehavior::AutonomicLoop::VerifyConfiguration;
        }

        part def FormalConfigurationVerifier :> ConfigurationVerifier {
            doc /* Future work. Formal verification: model checking or SMT solving of the assembly (component graph, contracts on ROS 2 interfaces, timing) against the function requirements and the hard constraints. */
            attribute :>> method = VerificationMethodKind::FORMAL_VERIFICATION;
        }
        part def ModelExecutionVerifier :> ConfigurationVerifier {
            doc /* Future work. Model execution: executes the behaviour of the assembly as described in the self-model (executable SysML v2, ontology and rule reasoning) from the current state over the horizon. */
            attribute :>> method = VerificationMethodKind::MODEL_EXECUTION;
        }
        part def DigitalTwinVerifier :> ConfigurationVerifier {
            doc /* Future work. Simulation in a digital twin (e.g. the D5.3 SIL twin) of the assembly, faster than real time, from the current craft and environment state; needs compute beyond the FMS budget (AS-01), e.g. on the secondary companion computer or on the ground. */
            attribute :>> method = VerificationMethodKind::DIGITAL_TWIN_SIMULATION;
        }
    }

    /* ======================================================================================== */
    package AirshipSystems {
        doc /* The as-built A-1 and its ground segment (OpsCon 3.3; D8.2, D8.3). */
        private import Messages::*;
        private import Ports::*;
        private import Interfaces::*;
        private import Core::A3SysCore;

        /* Autonomy stack (FMS) ------------------------------------------------------------- */
        part def Perception { doc /* RADAR, LiDAR, EO/IR, AIS fusion and tracking; sea-surface modelling (WP6). */ }
        part def Localisation { doc /* EKF navigation (GNSS, IMU, magnetometer, barometer, air data, altimeters). */ }
        part def Guidance { doc /* Global and local planning, waypoint guidance (WP7, T7.1). Uses the A3Sys trajectory-validation service. */ }
        part def ControlRuntime { doc /* Control runtime with safety supervisor (D5.3). */ }

        part def AutonomyStack {
            doc
            /*
             * Perception, navigation and guidance software on the FMS. An ACTIVE stack guides the
             * craft (where it has control authority). A SHADOW stack runs the same software on the
             * same live inputs, but its outputs are connected to nothing that controls the craft
             * (AU-12).
             */
            attribute stackKind : StackKind;
            attribute hasControlAuthority : Boolean;
            part perception : Perception;
            part localisation : Localisation;
            part guidance : Guidance;
            part controlRuntime : ControlRuntime;
            port sensorsIn : ~SensorDataPort;
            port diagnosticsOut : DiagnosticsPort;
            port environmentOut : EnvironmentPort;
            port missionOut : MissionPort;
            port lifecycle : LifecyclePort;
            port commandPath : CommandPathPort;
            port validationClient : ~TrajectoryValidationPort;
            port setpointsOut : SetpointPort;
        }

        part def CompanionComputer {
            doc /* Computer hosting the FMS. A-1 has one (primary, Jetson Orin); a secondary one is modelled for FMS redundancy and FMS-level reconfiguration (C-22, TBD-21). */
            attribute hardware : String = "NVIDIA Jetson Orin";
            attribute installed : Boolean = true;
            port hostOut : HostStatusPort;
        }

        part def FlightManagementSystem {
            doc /* FMS on the companion computer(s): autonomy stack (monitoring mode on A-1) and A3Sys core. The secondary companion computer, where installed, is the fallback host of the essential nodes, A3Sys and the shadow stack (C-22, AS-01). */
            part primaryComputer : CompanionComputer;
            part secondaryComputer : CompanionComputer[0..1];
            port sensorsIn : ~SensorDataPort;
            port powerIn : ~PowerMonitorPort;
            port telemetryIn : ~FcsTelemetryPort;
            port setpointsOut : SetpointPort;
            port loadSwitchOut : ~LoadSwitchPort;
            port consoleLink : ConsoleLinkPort;
            port summaryOut : SummaryPort;
            port levelChangeIn : LevelChangePort;

            part activeStack : AutonomyStack {
                attribute :>> stackKind = StackKind::ACTIVE;
            }
            part shadowStack : AutonomyStack[0..1] {
                attribute :>> stackKind = StackKind::SHADOW;
                attribute :>> hasControlAuthority = false;
            }
            part a3sys : A3SysCore;

            bind sensorsIn = activeStack.sensorsIn;
            bind setpointsOut = activeStack.setpointsOut;
            bind powerIn = a3sys.powerIn;
            bind telemetryIn = a3sys.telemetryIn;
            bind loadSwitchOut = a3sys.loadSwitchOut;
            bind consoleLink = a3sys.consoleLink;
            bind summaryOut = a3sys.summaryOut;
            bind levelChangeIn = a3sys.levelChangeIn;

            interface : DiagnosticsLink connect activeStack.diagnosticsOut to a3sys.diagnosticsIn;
            connect primaryComputer.hostOut to a3sys.hostIn;
            connect secondaryComputer.hostOut to a3sys.hostIn;
            connect activeStack.environmentOut to a3sys.environmentIn;
            connect activeStack.missionOut to a3sys.missionIn;
            connect activeStack.validationClient to a3sys.validation;
            interface : LifecycleLink connect a3sys.activeLifecycleOut to activeStack.lifecycle;
            interface : LifecycleLink connect a3sys.shadowLifecycleOut to shadowStack.lifecycle;
            interface : CommandPathLink connect a3sys.commandPathOut to activeStack.commandPath;
        }

        /* FCS, power and sensors ----------------------------------------------------------- */
        part def FlightControlSystem {
            doc /* ArduPilot FCS executing the RPIC's commands. Failsafes for RC/GCS link loss, low and critical battery and GNSS loss, each with a preset action (typically RTL, circle or land; [AP-FS], TBD-18). Its internal sensors are read by A3Sys through MAVLink and never configured (CO-03). One FCS: the standby FCS was not installed (DC-04 of D8.2). */
            attribute firmware : String = "ArduPilot";
            part internalSensors : FcsInternalSensors;
            item failsafes : FcsFailsafe[0..*];
            port telemetryOut : FcsTelemetryPort;
            port setpointsIn : ~SetpointPort;
            port actuatorOut : ActuatorPort;
            port radioLink : MavlinkPort;
        }
        part def FcsInternalSensors {
            doc /* Sensors inside the flight controller (Pixhawk-class: redundant IMUs, barometers, magnetometer; TBD-19). Alternative inputs to FMS-side estimators (AS-05, S3, S4, S17). */
            part imus : Imu[1..*];
            part barometers : Barometer[1..*];
            part magnetometer : Magnetometer;
        }
        part def AigNetwork {
            doc /* Fibre-optic ring with Arm-in-Ground nodes: condition monitoring and intelligent fuses; load switching (switchable loads TBD-17). */
            port powerMonitorOut : PowerMonitorPort;
            port loadSwitch : LoadSwitchPort;
            port powerOut : PowerPort;
        }
        part def BatterySystem {
            doc /* Two isolated DC buses (propulsion; avionics/FCS) with BMS. */
            port powerOut : PowerPort;
        }
        abstract part def Sensor { port dataOut : SensorDataPort; }
        part def Radar :> Sensor;
        part def Lidar :> Sensor;
        part def EoCamera :> Sensor;
        part def IrCamera :> Sensor;
        part def GnssReceiver :> Sensor;
        part def Imu :> Sensor;
        part def Barometer :> Sensor;
        part def Magnetometer :> Sensor;
        part def LaserAltimeter :> Sensor;
        part def AirData :> Sensor { doc /* Pitot and AoA. */ }
        part def AisReceiver :> Sensor;
        part def SensorSuite {
            doc /* A-1 sensors (D6.2). */
            part radar : Radar;
            part lidar : Lidar;
            part eoCameras : EoCamera[2];
            part irCamera : IrCamera;
            part gnss : GnssReceiver;
            part imu : Imu;
            part altimeters : LaserAltimeter[1..*];
            part airData : AirData;
            part ais : AisReceiver;
            port dataOut : SensorDataPort;
        }
        part def RadioLinks {
            doc /* 433 MHz command and telemetry; 866 MHz independent telemetry. */
            port airLink : MavlinkPort;
            port fcsLink : MavlinkPort;
        }
        part def Propulsion { doc /* Two electric pusher motors; twin waterjets with vectoring and reversing buckets. */ port commandIn : ~ActuatorPort; port powerIn : ~PowerPort; }
        part def ControlSurfaces { port commandIn : ~ActuatorPort; }
        part def EmergencyCutOff { doc /* Local and remote emergency cut-off of propulsion power. */ }

        part def A1Craft {
            doc /* AIRSHIP-1 full-scale demonstrator (5.49 m span, 111 kg, cruise 28 m/s, IGE <= 2.5 m). As built: one companion computer (no secondary, TBD-21). */
            part fms : FlightManagementSystem;
            part fcs : FlightControlSystem;
            part aig : AigNetwork;
            part battery : BatterySystem;
            part sensors : SensorSuite;
            part radios : RadioLinks;
            part propulsion : Propulsion;
            part controlSurfaces : ControlSurfaces;
            part emergencyCutOff : EmergencyCutOff;
            port gcsLink : MavlinkPort;

            bind gcsLink = radios.airLink;
            interface : SensorLink connect sensors.dataOut to fms.sensorsIn;
            connect fcs.telemetryOut to fms.telemetryIn;
            connect aig.powerMonitorOut to fms.powerIn;
            interface : LoadSwitchLink connect fms.loadSwitchOut to aig.loadSwitch;
            interface fmsCommandPath : SetpointLink connect fms.setpointsOut to fcs.setpointsIn {
                attribute :>> physicallyConnected = false;
            }
            interface : MavlinkLink connect radios.fcsLink to fcs.radioLink;
            interface : ActuationLink connect fcs.actuatorOut to propulsion.commandIn;
            interface : ActuationLink connect fcs.actuatorOut to controlSurfaces.commandIn;
            interface : PowerLink connect battery.powerOut to propulsion.powerIn;
        }

        /* Ground segment ------------------------------------------------------------------- */
        part def GroundControlStation {
            doc /* GCS (Mission Planner in development); receives A3Sys summaries for the C2O; may request A3Sys to be lowered. */
            port craftLink : MavlinkPort;
            port pilotHmi : ~PilotHmiPort;
            port summaryIn : ~SummaryPort;
            port levelChangeOut : ~LevelChangePort;
        }
        part def SupervisoryInterface {
            doc /* T5.4 supervisory operator interface (Trisolaris): mission and energy monitoring, fault handling, emergency returns. */
            port summaryIn : ~SummaryPort;
        }
        part def ConsoleComputer {
            doc /* Ground-station computer running the A3Sys Control Console. */
            part console : Console::A3SysControlConsole;
        }
        part def MaritimeEnvironment {
            doc /* Waves and swell, wind, spray, visibility, traffic, shoreline, GNSS interference. */
            attribute waveHeight : Real;
            attribute windSpeed : Real;
        }
    }

    /* ======================================================================================== */
    package Mockups {
        doc /* Mockups of A3Sys-M: same (assumed, AS-03) interfaces as the AIRSHIP systems, scripted behaviour and fault injection; no flight dynamics (DP-03). */
        private import Messages::*;
        private import Ports::*;
        private import AirshipSystems::AutonomyStack;
        private import AirshipSystems::CompanionComputer;
        private import Testing::FaultInjector;
        private import ConfigurationVerification::ConfigurationVerifier;
        private import ConfigurationGeneration::ConfigurationGenerator;

        part def CraftKinematicEnergyModel {
            doc /* Simplified kinematic and energy model of the craft: shows the effect of adaptations; no flight-dynamics fidelity. */
        }
        part def MockSensors { port dataOut : SensorDataPort; }
        part def MockAig { port powerMonitorOut : PowerMonitorPort; port loadSwitch : LoadSwitchPort; }
        part def MockFcs { doc /* Mode, failsafes (same triggers, timeouts and actions as the SITL configuration of A3Sys-S), link, battery, internal sensors and EKF telemetry; accepts setpoints and mode requests. */ port telemetryOut : FcsTelemetryPort; port setpointsIn : ~SetpointPort; }
        part def MockConfigurationGenerator :> ConfigurationGenerator {
            doc
            /*
             * Mockup of an external configuration generator (A3Sys-M). Returns the assemblies
             * scripted in the scenario file for a function, including assemblies that
             * deliberately violate one hard constraint, so that HardConstraintsSatisfied, the
             * verifier and the console can be tested independently of the built-in generator.
             */
            attribute :>> method = GenerationMethodKind::MOCK;
            attribute scriptedAssemblies : String[0..1];
            attribute simulatedLatencyS : Real;
        }
        part def MockConfigurationVerifier :> ConfigurationVerifier {
            doc
            /*
             * Mockup of a run-time configuration verifier, so that the verdict handling of
             * A3Sys (AD-15) can be developed and tested on A3Sys-M before any real verifier
             * exists. Returns the verdict scripted for an assembly in the scenario file, or
             * defaultVerdict; when projectWithCraftModel is set, it first projects the energy
             * and kinematic consequences of the assembly with the craft model and returns FAILED
             * if a function requirement is predicted to be violated. Simulated latency allows
             * testing time-outs (INCONCLUSIVE).
             */
            attribute :>> method = VerificationMethodKind::MOCK;
            attribute defaultVerdict : ConfigurationVerdictKind;
            attribute scriptedVerdicts : String[0..1];
            attribute projectWithCraftModel : Boolean;
            attribute simulatedLatencyS : Real;
            ref part craftModel : CraftKinematicEnergyModel[0..1];
        }
        part def MockHost :> CompanionComputer { doc /* Mocked companion computer; A3Sys-M has two (C-22). */ }
        part def MockAutonomyStack :> AutonomyStack { doc /* Lifecycle nodes with alternative configurations (height estimators, detection pipelines, localisation, guidance). */ }
        part def MockGcs { port summaryIn : ~SummaryPort; port levelChangeOut : ~LevelChangePort; }
        part def MockEnvironment { doc /* Sea state, wind, traffic, visibility, GNSS interference. */ }
        part def ScenarioRunner { doc /* Plays scenarios S1-S19 from a seed; headless in CI or driven by the console. */ attribute seed : Integer; }

        part def MockupSuite {
            part craftModel : CraftKinematicEnergyModel;
            part sensors : MockSensors;
            part aig : MockAig;
            part fcs : MockFcs;
            part primaryHost : MockHost;
            part secondaryHost : MockHost;
            part activeStack : MockAutonomyStack {
                attribute :>> stackKind = Messages::StackKind::ACTIVE;
                attribute :>> hasControlAuthority = true;
            }
            part shadowStack : MockAutonomyStack {
                attribute :>> stackKind = Messages::StackKind::SHADOW;
                attribute :>> hasControlAuthority = false;
            }
            part gcs : MockGcs;
            part environment : MockEnvironment;
            part scenarioRunner : ScenarioRunner;
            part faultInjector : FaultInjector { attribute :>> enabled = true; }
            part configurationGenerator : MockConfigurationGenerator;
            part configurationVerifier : MockConfigurationVerifier {
                attribute :>> defaultVerdict = ConfigurationVerdictKind::PASSED;
                attribute :>> projectWithCraftModel = true;
                ref part :>> craftModel = MockupSuite::craftModel;
            }
            connect sensors.dataOut to activeStack.sensorsIn;
            connect sensors.dataOut to shadowStack.sensorsIn;
            connect activeStack.setpointsOut to fcs.setpointsIn;
        }
    }

    /* ======================================================================================== */
    package Deployments {
        doc /* Deployment contexts (OpsCon 5.4, Table 6, Table 9, Figure 4). */
        private import Messages::*;
        private import Ports::*;
        private import Interfaces::*;
        private import Core::A3SysCore;
        private import Console::A3SysControlConsole;
        private import Release::DeploymentConfiguration;
        private import Testing::FaultInjector;
        private import AirshipSystems::*;
        private import Mockups::*;
        private import A3SysConcerns::Stakeholders::*;

        part def ROS2Middleware { attribute distro : String = "humble"; }

        /* A3Sys-M ------------------------------------------------------------------------- */
        part def A3SysMLaptop {
            doc /* A3Sys-M: one Linux laptop, no network, no external hardware, no simulator (CO-10). Ceiling L5. */
            attribute operatingSystem : String = "Ubuntu 22.04 LTS";
            attribute networkConnected : Boolean = false;
            part ros2 : ROS2Middleware;
            part core : A3SysCore;
            part console : A3SysControlConsole;
            part mockups : MockupSuite;
            item config : DeploymentConfiguration {
                attribute :>> deployment = DeploymentKind::DEPLOY_M;
                attribute :>> ceiling = AuthorityLevel::L5;
                attribute :>> consoleLossLevel = AuthorityLevel::L5;
                attribute :>> maxMode = AdaptationModeKind::DYNAMIC;
                attribute :>> faultInjectionEnabled = true;
            }
            interface : ConsoleLink connect core.consoleLink to console.link;
            connect mockups.activeStack.diagnosticsOut to core.diagnosticsIn;
            connect mockups.activeStack.environmentOut to core.environmentIn;
            connect mockups.activeStack.missionOut to core.missionIn;
            connect mockups.activeStack.validationClient to core.validation;
            connect mockups.aig.powerMonitorOut to core.powerIn;
            interface : TelemetryLink connect mockups.fcs.telemetryOut to core.telemetryIn;
            interface : LifecycleLink connect core.activeLifecycleOut to mockups.activeStack.lifecycle;
            interface : LifecycleLink connect core.shadowLifecycleOut to mockups.shadowStack.lifecycle;
            interface : LoadSwitchLink connect core.loadSwitchOut to mockups.aig.loadSwitch;
            interface : CommandPathLink connect core.commandPathOut to mockups.activeStack.commandPath;
            interface : SummaryLink connect core.summaryOut to mockups.gcs.summaryIn;
            connect mockups.gcs.levelChangeOut to core.levelChangeIn;
            connect mockups.primaryHost.hostOut to core.hostIn;
            connect mockups.configurationGenerator.generatorLink to core.generationOut;
            connect mockups.configurationVerifier.verifierLink to core.verificationOut;
            connect mockups.secondaryHost.hostOut to core.hostIn;
        }

        /* A3Sys-S ------------------------------------------------------------------------- */
        part def VehicleSimulator {
            doc /* Simulated craft, sensors and environment. In A3Sys-S: the WIG model of the A3Sys SIL simulator (Gazebo Harmonic or JSBSim, simulator/), with estimated A-1 data. Not the D5.3 X-Plane digital twin (DP-05). Not an A3Sys dependency (CO-08). */
            port sensorsOut : SensorDataPort;
            port powerMonitorOut : PowerMonitorPort;
            port loadSwitch : LoadSwitchPort;
        }
        part def ArduPilotSitl :> FlightControlSystem {
            doc /* ArduPilot software-in-the-loop: the real ArduPlane failsafe logic and parameters, and simulated redundant IMUs, barometers and magnetometer that can be failed one by one (SIM_ parameters). */
            port companionPort : MavlinkCompanionPort;
            port gcsPort : MavlinkGcsPort;
        }

        part def A3SysSilBench {
            doc /* A3Sys-S: A3Sys over the A3Sys SIL simulator (ArduPlane SITL), through adapters where the real nodes differ from the assumed interfaces (AS-03). Ceiling L5; DYNAMIC allowed; fault injection into nodes, topics, simulator settings and ArduPilot SITL parameters. The second FMS host is a second SIL machine or container. S8, S12 and S17 are developed in detail here. */
            part ros2 : ROS2Middleware;
            part vehicleSim : VehicleSimulator;
            part fcs : ArduPilotSitl;
            part fms : FlightManagementSystem {
                part :>> activeStack { attribute :>> hasControlAuthority = true; }
                part :>> secondaryComputer[1];
            }
            part gcs : GroundControlStation;
            part console : A3SysControlConsole;
            part faultInjector : FaultInjector { attribute :>> enabled = true; }
            item config : DeploymentConfiguration {
                attribute :>> deployment = DeploymentKind::DEPLOY_SIL;
                attribute :>> ceiling = AuthorityLevel::L5;
                attribute :>> consoleLossLevel = AuthorityLevel::L5;
                attribute :>> maxMode = AdaptationModeKind::DYNAMIC;
                attribute :>> faultInjectionEnabled = true;
            }
            connect vehicleSim.sensorsOut to fms.sensorsIn;
            connect vehicleSim.powerMonitorOut to fms.powerIn;
            connect fcs.telemetryOut to fms.telemetryIn;
            interface : SetpointLink connect fms.setpointsOut to fcs.setpointsIn { attribute :>> physicallyConnected = true; }
            interface : LoadSwitchLink connect fms.loadSwitchOut to vehicleSim.loadSwitch;
            interface : ConsoleLink connect fms.consoleLink to console.link;
            interface : SummaryLink connect fms.summaryOut to gcs.summaryIn;
            connect gcs.levelChangeOut to fms.levelChangeIn;
        }

        /* A3Sys-S, hybrid form ---------------------------------------------------------- */
        part def MavlinkFcsAdapter {
            doc
            /*
             * Companion side of the MAVLink link to the FCS, in place of MAVROS and the FCS bridge:
             * reads mode, arming, mission progress, position, height and speeds, status texts
             * (failsafes) and the sensor health of SYS_STATUS; gives A3Sys the FCS telemetry, with
             * the link quality of the emulated GCS link and the state of charge of the energy
             * model; reports the FCS internal sensors of the application model available or not
             * from their health. Never commands the FCS by itself (SA-06).
             */
            port companion : ~MavlinkCompanionPort;
            port telemetryOut : FcsTelemetryPort;
            part batteryCoupling : BatteryCoupling;
        }
        part def BatteryCoupling {
            doc /* Sets the remaining capacity of the FCS battery monitor to the state of charge of the energy model every periodS (MAV_CMD_BATTERY_RESET), so that the ArduPlane battery failsafe fires on the craft's energy figures at the threshold of the self-model (battery_failsafe_soc -> BATT_LOW_MAH). */
            attribute periodS : Real = 1.0;
        }
        part def FmsCommandPathMockup {
            doc
            /*
             * Serves the FMS command path in the hybrid form: an objective becomes a MAVLink mission
             * (go to a point and land on the water); a parameter change becomes
             * MAV_CMD_DO_CHANGE_SPEED, clamped to minAirspeedMps (AIRSPEED_MIN). Refuses requests
             * stamped below L5 (AU-07); sends nothing to the FCS while an FCS failsafe is in
             * progress (P-2). Also updates the mockup of the active stack.
             */
            attribute minAirspeedMps : Real;
            port commandPath : CommandPathPort;
            port setpointsOut : SetpointPort;
        }
        part def EmulatedGcs {
            doc /* Ground control station emulated by the runner: sends a heartbeat every heartbeatPeriodS through the emulated GCS link. */
            attribute heartbeatPeriodS : Real = 1.0;
            port gcsOut : ~MavlinkGcsPort;
        }
        part def SilScenarioRunner {
            doc
            /*
             * Drives the hybrid runs (a3sys_airship_mockups.sil, simulator/scripts/run_a3sys_s*.sh):
             * starts a fresh SITL per run, sets the FCS failsafe parameters of the self-model,
             * uploads the mission, plays the scenario faults (world faults, FMS air data, SITL
             * parameters, logged as ground truth) at times counted from the first CRUISE, acts as
             * the operator at the console (raise at the start, pre-approvals and confirmations at
             * L4), and checks every run against the expected outcome and the S11 invariants.
             * A3Sys runs on the FCS boot time, so decisions and failsafes are timed on one clock.
             */
            attribute scenarios : String[1..*];
            attribute stepS : Real = 0.2;
            attribute seed : Integer;
            attribute clockSource : String = "FCS boot time (SITL)";
            attribute sitlSpeedup : Real;
        }

        part def A3SysSilHybridBench {
            doc
            /*
             * A3Sys-S, hybrid form (DP-05; D7.2 Appendix B): the real ArduPlane SITL software flies
             * the JSBSim WIG model, and the A3Sys-M mockups stand in for the rest of the FMS (sensors
             * and nodes, companion computers, AiG network, battery energy, environment). A3Sys, the
             * mockups and the runner run in one process, without ROS 2: A3Sys talks MAVLink to the
             * FCS through the adapter. From SITL: flight modes, mission progress, position and phase,
             * the GCS and battery failsafes, the health of the FCS internal sensors. Kept next to
             * A3SysSilBench, the target form through ROS 2, MAVROS and the FCS bridge. Same
             * deployment configuration (a3sys_s); STATIC mode in the runs of 14 December 2026.
             */
            attribute rosInTheLoop : Boolean = false;
            part vehicleSim : VehicleSimulator { doc /* JSBSim WIG model (simulator/jsbsim), 91.1 kg, estimated coefficients; the water is the ground at altitude 0. */ }
            part fcs : ArduPilotSitl;
            part runner : SilScenarioRunner {
                attribute :>> scenarios = ("S8", "S12", "S17", "S17f", "S17b");
                attribute :>> seed = 0;
                attribute :>> sitlSpeedup = 4.0;
            }
            part core : A3SysCore;
            part fcsAdapter : MavlinkFcsAdapter;
            part fmsCommandPath : FmsCommandPathMockup { attribute :>> minAirspeedMps = 16.0; }
            part gcs : EmulatedGcs;
            part energyModel : CraftKinematicEnergyModel { doc /* Energy part only: power at the ground speed reported by SITL; the kinematics come from SITL. */ }
            part sensors : MockSensors;
            part aig : MockAig;
            part primaryHost : MockHost;
            part secondaryHost : MockHost;
            part activeStack : MockAutonomyStack {
                attribute :>> stackKind = Messages::StackKind::ACTIVE;
                attribute :>> hasControlAuthority = true;
            }
            part shadowStack : MockAutonomyStack {
                attribute :>> stackKind = Messages::StackKind::SHADOW;
                attribute :>> hasControlAuthority = false;
            }
            part environment : MockEnvironment;
            part faultInjector : FaultInjector { attribute :>> enabled = true; }
            item config : DeploymentConfiguration {
                attribute :>> deployment = DeploymentKind::DEPLOY_SIL;
                attribute :>> ceiling = AuthorityLevel::L5;
                attribute :>> consoleLossLevel = AuthorityLevel::L5;
                attribute :>> maxMode = AdaptationModeKind::DYNAMIC;
                attribute :>> faultInjectionEnabled = true;
            }
            interface companionLink : MavlinkCompanionLink connect fcs.companionPort to fcsAdapter.companion;
            interface gcsLink : EmulatedGcsLink connect gcs.gcsOut to fcs.gcsPort {
                doc /* S8: lost within the circuit. S12 and S17: nominal over the circuit (5000, 8000, 7900 m). */
                attribute :>> nominalRangeM = 600.0;
                attribute :>> loseRangeM = 1100.0;
                attribute :>> restoreRangeM = 1050.0;
            }
            interface : TelemetryLink connect fcsAdapter.telemetryOut to core.telemetryIn;
            interface : CommandPathLink connect core.commandPathOut to fmsCommandPath.commandPath;
            interface : SetpointLink connect fmsCommandPath.setpointsOut to fcs.setpointsIn { attribute :>> physicallyConnected = true; }
            connect sensors.dataOut to activeStack.sensorsIn;
            connect sensors.dataOut to shadowStack.sensorsIn;
            connect activeStack.diagnosticsOut to core.diagnosticsIn;
            connect activeStack.environmentOut to core.environmentIn;
            connect activeStack.missionOut to core.missionIn;
            connect activeStack.validationClient to core.validation;
            connect aig.powerMonitorOut to core.powerIn;
            interface : LifecycleLink connect core.activeLifecycleOut to activeStack.lifecycle;
            interface : LifecycleLink connect core.shadowLifecycleOut to shadowStack.lifecycle;
            interface : LoadSwitchLink connect core.loadSwitchOut to aig.loadSwitch;
            connect primaryHost.hostOut to core.hostIn;
            connect secondaryHost.hostOut to core.hostIn;
        }

        /* A3Sys-C on the HIL / ironbird bench ----------------------------------------------- */
        part def HilIronbirdBench {
            doc /* Verification of A3Sys-C, only if a deployment of A3Sys-C is requested (CO-04, D-2): real FMS, FCS and AiG; simulated vehicle and environment. Ceiling L5. */
            part fms : FlightManagementSystem;
            part fcs : FlightControlSystem;
            part aig : AigNetwork;
            part vehicleSimulation : VehicleSimulator;
            part console : A3SysControlConsole;
            item config : DeploymentConfiguration {
                attribute :>> deployment = DeploymentKind::DEPLOY_HIL;
                attribute :>> ceiling = AuthorityLevel::L5;
                attribute :>> consoleLossLevel = AuthorityLevel::L2;
                attribute :>> maxMode = AdaptationModeKind::DYNAMIC;
                attribute :>> faultInjectionEnabled = true;
            }
            connect vehicleSimulation.sensorsOut to fms.sensorsIn;
            connect aig.powerMonitorOut to fms.powerIn;
            connect fcs.telemetryOut to fms.telemetryIn;
            interface : SetpointLink connect fms.setpointsOut to fcs.setpointsIn { attribute :>> physicallyConnected = true; }
            interface : LoadSwitchLink connect fms.loadSwitchOut to aig.loadSwitch;
            interface : ConsoleLink connect fms.consoleLink to console.link;
        }

        /* A3Sys-C on A-1 -------------------------------------------------------------------- */
        part def GroundSegment {
            part gcs : GroundControlStation;
            part supervisory : SupervisoryInterface;
            part consoleComputer : ConsoleComputer;
            part md : MissionDirector;
            part mc : MissionCommander;
            part rpic : RemotePilotInCommand;
            part c2o : C2Operator;
            part so : SafetyObserver;
        }

        part def A1Operation {
            doc
            /*
             * A3Sys-C on A-1, if deployed (Figure 1): available, not deployed within the project
             * (CO-04). Default ceiling L2 under the current arrangement; set by the MD per campaign
             * (TBD-15, deferred). STATIC mode by default; no fault injection (CO-12). The FMS
             * command path is physically disconnected, so L3-L5 actions reach only autonomy stacks
             * without control authority (OpsCon 4.4).
             */
            part craft : A1Craft {
                part :>> fms {
                    part :>> activeStack { attribute :>> hasControlAuthority = false; }
                }
            }
            part ground : GroundSegment;
            part environment : MaritimeEnvironment;
            item config : DeploymentConfiguration {
                attribute :>> deployment = DeploymentKind::DEPLOY_SOI;
                attribute :>> ceiling = AuthorityLevel::L2;
                attribute :>> consoleLossLevel = AuthorityLevel::L1;
                attribute :>> maxMode = AdaptationModeKind::STATIC;
                attribute :>> faultInjectionEnabled = false;
            }
            interface telemetry : MavlinkLink connect ground.gcs.craftLink to craft.gcsLink;
            interface consoleLink : ConsoleLink connect craft.fms.consoleLink to ground.consoleComputer.console.link;
            interface gcsSummaries : SummaryLink connect craft.fms.summaryOut to ground.gcs.summaryIn;
            interface t54Summaries : SummaryLink connect craft.fms.summaryOut to ground.supervisory.summaryIn;
            connect ground.gcs.levelChangeOut to craft.fms.levelChangeIn;
            connect environment to craft;
        }

        /* Deployment usages ---------------------------------------------------------------- */
        part a3sysM : A3SysMLaptop;
        part a3sysS : A3SysSilBench;
        part a3sysSHybrid : A3SysSilHybridBench;
        part a3sysCHil : HilIronbirdBench;
        part a3sysC : A1Operation;
    }
}
