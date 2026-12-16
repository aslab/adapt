/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysAirShipSystem.sysml - package A3SysAirShipSystem
 * Role    : A3Sys applied to AIRSHIP A-1: structure and behaviour of the application as it is
 *           implemented in lyrical_pkg/applications/airship (application.py, evaluation.py,
 *           ros_adapter.py, fcs_bridge.py; the mockups sim.py, harness.py, runtime.py and the
 *           A3Sys Operator Console console.py). Views in A3SysAirShipViews.sysml.
 *           Builds on the generic A-1 parts of A3SysArchitecture::AirshipSystems and on the
 *           application interface of A3SysAirShipApplication.sysml. The self-model content is
 *           in A3SysAirShip.sysml, whose layout belongs to lyrical_pkg/tools/yaml2sysml.py.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysAirShipSystem {
    doc
    /*
     * The A-1 application of A3Sys. A-1 is a wing-in-ground-effect (WIG) craft, an ekranoplan:
     * it taxis on water, passes the hump, takes off, cruises close to the surface on ground
     * effect and lands on water. A3Sys runs on its FMS companion computer and observes the FCS
     * (read only, through the FCS bridge), the AiG power network, the companion computers, the
     * autonomy stacks and the environment. It projects energy, sea state, detection range,
     * GNSS drift, take-off thrust and the FCS failsafes forward, and adapts within the authority
     * level: power cycles through the AiG network, design substitutions and node migrations in
     * the autonomy stack, and objective changes through the FMS command path. The FCS failsafes
     * and the remote pilot keep their authority whatever A3Sys does.
     */

    public import Items::*;
    public import Structure::*;
    public import Behavior::*;

    /* ======================================================================================== */
    package Items {
        doc /* A-1 inputs, outputs and operator items not already in A3SysArchitecture::Messages. */
        private import ScalarValues::*;

        enum def MockupFaultKind {
            doc /* Faults of the A3Sys-M mockup world (sim.py FAULTS). Never injected on A-1 (CO-12). */
            altimeter_loss; altimeter_transient; gnss_degradation; fog; fog_dense; sea_state_rise;
            thrust_shortfall; link_degradation; link_loss; link_restore; battery_drain;
            battery_critical; eo_camera_loss; radar_loss; lidar_loss; primary_computer_loss;
            primary_computer_transient;
        }
        enum def CommandPathKind {
            doc /* Kinds of FMS command-path request (CommandPath.srv). */
            OBJECTIVE; PARAMETERS; MISSION; MODE; REPLAN;
        }
        item def CraftState {
            doc /* CraftState.msg: distances, speed, cruise speed, mass and available thrust. */
            attribute distanceToDestinationM : Real;
            attribute distanceFromLaunchM : Real;
            attribute distanceToLastLinkM : Real;
            attribute speedMps : Real;
            attribute cruiseSpeedMps : Real;
            attribute massKg : Real;
            attribute thrustAvailableN : Real;
        }
        item def PowerDemandRequest {
            doc /* EstimatePowerDemand.srv request: mission phase, mass, speed and wind. */
            attribute phase : String;
            attribute massKg : Real;
            attribute speedMps : Real;
            attribute windSpeedMps : Real;
        }
        item def ArduPilotRc { doc /* /ap/rc: link and RSSI (ArduPilot DDS interface). */ }
        item def MavrosState { doc /* /mavros/state, /mavros/battery, /mavros/timesync_status. */ }
        item def OperatorKey { doc /* A key press at the A3Sys Operator Console. */ attribute key : String; }
        item def ScreenUpdate { doc /* What the console draws every tick (0.1 s). */ }
    }

    /* ======================================================================================== */
    package Structure {
        doc /* The A-1 application, the craft it supervises and the A3Sys-M operator console. */
        private import ScalarValues::*;
        private import Items::*;
        private import A3SysArchitecture::Messages::*;
        private import A3SysArchitecture::Ports::*;
        private import A3SysArchitecture::Core::ApplicationObserver;
        private import A3SysArchitecture::Core::ApplicationEvaluator;
        private import A3SysArchitecture::Core::HostObserver;
        private import A3SysArchitecture::Core::RosApplicationAdapter;
        private import A3SysArchitecture::Core::A3SysCore;
        private import A3SysArchitecture::AirshipSystems::A1Craft;
        private import A3SysArchitecture::AirshipSystems::MaritimeEnvironment;
        private import A3SysArchitecture::Deployments::GroundSegment;
        private import A3SysArchitecture::Mockups::MockupSuite;
        private import A3SysAirShipApplication::AirShipApplication;
        private import Behavior::*;

        /* Ports of the A-1 application ------------------------------------------------------- */
        port def CraftStatePort { out item craftState : CraftState; }
        port def ArduPilotPort { doc /* ArduPilot ROS 2 (DDS) and MAVROS topics: read only. */ out item rc : ArduPilotRc; out item mavros : MavrosState; }
        port def PowerDemandPort { doc /* /a3sys/estimate_power_demand (EstimatePowerDemand.srv), server side. */ in item request : PowerDemandRequest; }
        port def OperatorKeyPort { out item key : OperatorKey; }

        /* Observation: the A-1 observers (AirShipApplication observation methods) ------------ */
        part def CraftStateObserver :> ApplicationObserver {
            doc /* craft_state(): distances to the destination, the launch point and the last point with a link; speed, cruise speed, mass, thrust. */
            port craftStateIn : ~CraftStatePort;
        }

        /* Evaluation: the A-1 evaluator (evaluation.py, AirShipApplication) ------------------ */
        part def A1Anticipator {
            doc
            /*
             * Anticipator.project(): the predicted metrics energy_margin_wh, predicted_wave_height
             * _destination_m, detection_margin_m, predicted_drift_m and thrust_margin_n, and the
             * predicates of the catalogue preconditions: rtl_feasible, return_last_link_feasible,
             * return_last_link_preferred, land_in_place_preferred, landing_sea_state_ok,
             * sheltered_route_available. Its numbers are parameters of the self-model.
             */
            perform action project : ProjectA1State;
        }
        part def FailsafePredictor {
            doc /* AirShipApplication._failsafes(): time left before FS_GCS (link loss, 30 s) and BATT_FS_LOW_ACT (battery) fire; ACTING once they have fired (SA-11, AN-10). */
        }
        part def HardConstraintChecker {
            doc /* hard_constraint_inputs(): rejects a new configuration that conflicts with an acting FCS failsafe, or that brings detection or tracking below the COLREG quality 0.6 (DYNAMIC mode). */
        }
        part def A1TrajectoryValidator {
            doc /* TrajectoryValidator (S15): a planned trajectory against function health, detection range versus speed, sea state and energy. */
            port validation : TrajectoryValidationPort;
        }
        part def A1PowerDemandEstimator {
            doc /* PowerDemandEstimator (S16): power, duration and energy of TAKEOFF, CRUISE, LANDING, AVOIDANCE and STRONG_WIND. */
            port service : PowerDemandPort;
        }
        part def A1Evaluator :> ApplicationEvaluator {
            doc /* The evaluation hook of A-1: from the observations of a cycle, derived metrics, predicates, anticipations, readiness figures and services. */
            part anticipator : A1Anticipator;
            part failsafes : FailsafePredictor;
            part hardConstraints : HardConstraintChecker;
            part trajectoryValidator : A1TrajectoryValidator;
            part powerDemandEstimator : A1PowerDemandEstimator;
        }

        /* The A-1 application, in full ------------------------------------------------------- */
        part def A1RosAdapter :> RosApplicationAdapter {
            doc /* AirShipRosAdapter: subscribes /a3sys/in/fcs_telemetry, /power, /environment, /craft_state; serves /a3sys/estimate_power_demand. */
            port fcsTelemetryIn : ~FcsTelemetryPort;
            port powerIn : ~PowerMonitorPort;
            port environmentIn : ~EnvironmentPort;
            port craftStateIn : ~CraftStatePort;
            port powerDemand : PowerDemandPort;
        }
        part def A1Application :> AirShipApplication {
            doc
            /*
             * AirShipApplication of application.py, with every part it has: the four A-1
             * observers (FCS telemetry, AiG power monitor, environment, craft state) and the host
             * observer of the generic interface; the A-1 evaluator; the effector binding to the
             * stack lifecycle services, the AiG load switch and the FMS command path; and the ROS
             * adapter. Diagnostics, mission and stack configuration are read by the generic core.
             */
            part hostStatus : HostObserver :> observers;
            part craftState : CraftStateObserver :> observers;
            part :>> evaluator : A1Evaluator;
            part :>> rosAdapter : A1RosAdapter;
        }

        part def FcsBridge {
            doc
            /*
             * fcs_bridge.py (executable a3sys_fcs_bridge): fills /a3sys/in/fcs_telemetry from
             * /ap/rc, /mavros/timesync_status, /mavros/state and /mavros/battery. Only reads: it
             * never publishes anything to the FCS (SA-06).
             */
            port ardupilotIn : ~ArduPilotPort;
            port telemetryOut : FcsTelemetryPort;
        }

        /* A-1 supervised by A3Sys ------------------------------------------------------------ */
        part def A1SupervisionContext {
            doc
            /*
             * A-1 with A3Sys-C (deployment a3sys_c_a1, OpsCon Figure 1) and the A-1 application
             * plugged into the generic core on the FMS companion computer. Ceiling L2: A3Sys
             * observes and advises; the FMS command path is physically disconnected (CO-04).
             * The same parts run on the SIL (a3sys_s) and on the HIL bench (a3sys_c_hil), where
             * the ceiling is L5.
             */
            part craft : A1Craft {
                part :>> fms {
                    part :>> a3sys {
                        part :>> application : A1Application;
                    }
                }
                part fcsBridge : FcsBridge;
                port ardupilot : ArduPilotPort;
                bind ardupilot = fcsBridge.ardupilotIn;
                connect fcsBridge.telemetryOut to fms.a3sys.telemetryIn;
            }
            part ground : GroundSegment;
            part environment : MaritimeEnvironment;

            interface telemetry : A3SysArchitecture::Interfaces::MavlinkLink connect ground.gcs.craftLink to craft.gcsLink;
            interface consoleLink : A3SysArchitecture::Interfaces::ConsoleLink connect craft.fms.consoleLink to ground.consoleComputer.console.link;
            interface gcsSummaries : A3SysArchitecture::Interfaces::SummaryLink connect craft.fms.summaryOut to ground.gcs.summaryIn;
            connect ground.gcs.levelChangeOut to craft.fms.levelChangeIn;
            connect environment to craft;
        }
        part a1Supervision : A1SupervisionContext;

        /* A3Sys-M operator console (no ROS) -------------------------------------------------- */
        part def AirShipWorld :> MockupSuite {
            doc
            /*
             * MockupWorld (sim.py) as a world of the generic harness (harness.py AirShipWorld):
             * kinematic and energy model of the craft (15 m/s cruise on a 10 km route, 6 kWh
             * battery), sensors and stack diagnostics, AiG network, FCS with FS_GCS and battery
             * failsafes, active and shadow stacks, GCS link, environment, two companion computers.
             * Its effect sinks refuse requests stamped below the level they need.
             */
            attribute seed : Integer;
            port faultIn : ~FaultInjectionPort;
            exhibit state phases : FlightPhaseMachine;
            exhibit state objectives : MissionObjectiveMachine;
            exhibit state link : LinkSupervisionMachine;
            exhibit state height : HeightEstimationMachine;
            exhibit state hosting : FmsHostingMachine;
        }
        part def AirShipRuntime {
            doc
            /*
             * runtime.py: the mockup world and the A3Sys core in one process, in simulated time
             * (dt 0.2 s), with the operator commands. The loop of the generic harness; scenario
             * events at their times; one sample a second for the console.
             */
            attribute dtS : Real = 0.2;
            attribute scenarioId : String[0..1];
            part world : AirShipWorld;
            part core : A3SysCore {
                part :>> application : A1Application;
            }
            perform action stepRuntime : StepRuntime;

            connect world.activeStack.diagnosticsOut to core.diagnosticsIn;
            connect world.activeStack.environmentOut to core.environmentIn;
            connect world.activeStack.missionOut to core.missionIn;
            connect world.aig.powerMonitorOut to core.powerIn;
            connect world.fcs.telemetryOut to core.telemetryIn;
            connect world.primaryHost.hostOut to core.hostIn;
            connect world.secondaryHost.hostOut to core.hostIn;
            connect core.activeLifecycleOut to world.activeStack.lifecycle;
            connect core.shadowLifecycleOut to world.shadowStack.lifecycle;
            connect core.loadSwitchOut to world.aig.loadSwitch;
            connect core.commandPathOut to world.activeStack.commandPath;
            connect core.summaryOut to world.gcs.summaryIn;
        }
        part def AirShipOperatorConsole {
            doc
            /*
             * The A3Sys Operator Console (console.py, Textual): level banner; craft panel with
             * anticipated threats and battery and speed histories; components table (mockup truth
             * next to the A3Sys view, AiG node, host); self-model panel (functions and designs in
             * use, requirements, objectives, values); fault list; decisions and events. Keys:
             * level, mode, pre-approval, confirmation, pause, speed.
             */
            port link : ~ConsoleLinkPort;
            port faultOut : FaultInjectionPort;
            port keysIn : ~OperatorKeyPort;
            part banner;
            part craftPanel;
            part componentsTable;
            part selfModelPanel;
            part faultList;
            part decisionLog;
            perform action tick : ConsoleTick;
        }
        part def A3SysMOperatorContext {
            doc /* The operator console of A3Sys-M (a3sys_m) on a laptop: one process, no ROS, simulated time. */
            part runtime : AirShipRuntime;
            part console : AirShipOperatorConsole;
            part operator {
                doc /* Sets the level and the mode, confirms and pre-approves, injects faults, loads a scenario. */
                port keysOut : OperatorKeyPort;
            }
            connect operator.keysOut to console.keysIn;
            connect console.link to runtime.core.consoleLink;
            connect console.faultOut to runtime.world.faultIn;
        }
        part a3sysMOperator : A3SysMOperatorContext;
    }

    /* ======================================================================================== */
    package Behavior {
        doc /* Behaviour of A-1 under A3Sys: the craft's phases, objectives, link, height estimation and FMS hosting, the A-1 observation and evaluation, and the operator console loop. */
        private import ScalarValues::*;

        package Signals {
            attribute def ThrottleUp { doc /* Take-off run started on the water. */ }
            attribute def OverHump { doc /* Past hump speed: the hull planes. */ }
            attribute def InGroundEffect { doc /* Airborne, in ground effect (IGE <= 2.5 m). */ }
            attribute def TakeoffAborted;
            attribute def DestinationReached;
            attribute def LandingCommanded { doc /* Objective land_in_place, or arrival at the target. */ }
            attribute def TouchedDown;
            attribute def Relaunch { doc /* A new objective other than land_in_place while landed. */ }
            attribute def ObjectiveCommanded { attribute objectiveName : String; }
            attribute def FailsafeFired { attribute failsafeName : String; }
            attribute def LinkDegraded { doc /* R1 or R2 violated: RTT above 200 ms or RSSI below 20 %. */ }
            attribute def LinkLost;
            attribute def LinkRestored;
            attribute def LinkTimeout { doc /* R3 violated: more than 10 s without the link. */ }
            attribute def ComponentUnavailable { attribute componentName : String; }
            attribute def ComponentRecovered { attribute componentName : String; }
            attribute def SettleTimeElapsed;
            attribute def DesignSelected { attribute functionName : String; attribute design : String; }
            attribute def HostLost { attribute host : String; }
            attribute def NodesMigrated { attribute host : String; }
            attribute def HostPowerCycled;
            attribute def ReasoningTick { doc /* Every A3Sys reasoning period. */ }
            attribute def ConsoleTimer { doc /* Every 0.1 s of wall-clock time. */ }
        }
        private import Signals::*;

        /* State machines -------------------------------------------------------------------- */
        state def FlightPhaseMachine {
            doc
            /*
             * Phases of the WIG craft (FlightPhaseKind). GROUND is at rest or taxiing on the water,
             * HUMP the take-off run up to planing, TAKEOFF the climb into ground effect. take_off
             * applies in HUMP and TAKEOFF (take-off thrust), hold_ige_altitude in TAKEOFF, CRUISE
             * and LANDING (height above the surface). GROUND and LANDED are the rest phases where
             * the hardware deployments allow raising the level.
             */
            entry; then ground;
            state ground { doc /* GROUND: phase role IDLE */ }
            state hump { doc /* HUMP: thrust margin = available - 3.3 N/kg x mass (takeoff_thrust) */ }
            state takeoff { doc /* TAKEOFF */ }
            state cruise { doc /* CRUISE: detection_vs_stopping applies */ }
            state landing { doc /* LANDING */ }
            state landed { doc /* LANDED: phase role COMPLETED */ }
            transition ground_hump first ground accept ThrottleUp then hump;
            transition hump_ground first hump accept TakeoffAborted then ground;
            transition hump_takeoff first hump accept OverHump then takeoff;
            transition takeoff_cruise first takeoff accept InGroundEffect then cruise;
            transition cruise_landing first cruise accept LandingCommanded then landing;
            transition landing_landed first landing accept TouchedDown then landed;
            transition landed_hump first landed accept Relaunch then hump;
        }

        state def MissionObjectiveMachine {
            doc
            /*
             * The objective of the mission. reach_destination falls back to the objectives of its
             * fallbacks list; each change is an objective adaptation sent on the FMS command path,
             * which needs L5. An FCS failsafe (RTL) acts on its own, outside this machine: A3Sys
             * records it and never conflicts with it.
             */
            entry; then reachDestination;
            state reachDestination;
            state returnToLastConnectedWaypoint { doc /* set_objective_return_to_last_link (R3; feasible and preferred) */ }
            state landInPlace { doc /* set_objective_land_in_place (R3; when landing in place is preferred) */ }
            state returnToLaunch { doc /* set_objective_return_to_launch (energy reserve, GNSS drift or sea state) */ }
            state landAtSafeLocation { doc /* set_objective_land_at_safe_location (energy reserve; RTL not feasible) */ }
            transition rd_rlw first reachDestination accept o : ObjectiveCommanded if o.objectiveName == "return_to_last_connected_waypoint" then returnToLastConnectedWaypoint;
            transition rd_lip first reachDestination accept o : ObjectiveCommanded if o.objectiveName == "land_in_place" then landInPlace;
            transition rd_rtl first reachDestination accept o : ObjectiveCommanded if o.objectiveName == "return_to_launch" then returnToLaunch;
            transition rd_las first reachDestination accept o : ObjectiveCommanded if o.objectiveName == "land_at_safe_location" then landAtSafeLocation;
            transition rlw_lip first returnToLastConnectedWaypoint accept o : ObjectiveCommanded if o.objectiveName == "land_in_place" then landInPlace;
            transition rtl_las first returnToLaunch accept o : ObjectiveCommanded if o.objectiveName == "land_at_safe_location" then landAtSafeLocation;
        }

        state def LinkSupervisionMachine {
            doc
            /*
             * The GCS link as A3Sys sees it (S8): requirements R1-R3 of communication_with_gcs and
             * the FS_GCS failsafe of the FCS.
             */
            entry; then linkGood;
            state linkGood;
            state linkDegraded { doc /* R1/R2 violated: reduce_cruise_speed (70 %, command path, L5) */ }
            state linkLost { doc /* lost for up to 10 s: speed still reduced; FS_GCS predicted */ }
            state linkLostTooLong { doc /* R3 violated: return to the last waypoint with a link, or land in place, whichever the facts favour */ }
            state failsafeActing { doc /* FS_GCS fired after 30 s: the FCS returns (RTL); A3Sys only records it */ }
            transition good_degraded first linkGood accept LinkDegraded then linkDegraded;
            transition good_lost first linkGood accept LinkLost then linkLost;
            transition degraded_lost first linkDegraded accept LinkLost then linkLost;
            transition degraded_good first linkDegraded accept LinkRestored then linkGood;
            transition lost_tooLong first linkLost accept LinkTimeout then linkLostTooLong;
            transition lost_good first linkLost accept LinkRestored then linkGood;
            transition tooLong_failsafe first linkLostTooLong accept FailsafeFired then failsafeActing;
            transition tooLong_good first linkLostTooLong accept LinkRestored then linkGood;
        }

        state def HeightEstimationMachine {
            doc
            /*
             * The design of height_above_surface_estimation in use (S3). The altimeter is first
             * power-cycled through its AiG node (power_cycle_altimeter, L4, settle 4 s); if it does
             * not recover, switch_height_estimator selects the best usable design: LiDAR (0.8),
             * GNSS + barometer (0.6), FCS sensors (0.5, M and S only).
             */
            entry; then laserAltimeter;
            state laserAltimeter { doc /* height_from_laser_altimeter, quality 1.0 */ }
            state powerCycling { doc /* aig_node_altimeter power-cycled; waiting for the settle time */ }
            state lidar { doc /* height_from_lidar, 0.8: safety DECREASED */ }
            state gnssBaro { doc /* height_from_gnss_baro, 0.6 */ }
            state fcsSensors { doc /* height_from_fcs_sensors, 0.5 */ }
            transition laser_cycle first laserAltimeter accept ComponentUnavailable then powerCycling;
            transition cycle_laser first powerCycling accept ComponentRecovered then laserAltimeter;
            transition cycle_lidar first powerCycling accept s : DesignSelected if s.design == "height_from_lidar" then lidar;
            transition cycle_gnss first powerCycling accept s : DesignSelected if s.design == "height_from_gnss_baro" then gnssBaro;
            transition lidar_gnss first lidar accept s : DesignSelected if s.design == "height_from_gnss_baro" then gnssBaro;
            transition gnss_fcs first gnssBaro accept s : DesignSelected if s.design == "height_from_fcs_sensors" then fcsSensors;
        }

        state def FmsHostingMachine {
            doc /* Where the essential FMS nodes (EKF localisation, local planner, fusion tracker) run (S18, C-22, DP-10). */
            entry; then onPrimary;
            state onPrimary;
            state primaryLost { doc /* the nodes stop publishing: their components become unavailable */ }
            state onSecondary { doc /* fms_failover: nodes started on the secondary computer (L4) */ }
            state onSecondaryPrimaryRestarted { doc /* power_cycle_primary: the primary is back; the nodes stay on the secondary */ }
            transition primary_lost first onPrimary accept HostLost then primaryLost;
            transition lost_secondary first primaryLost accept NodesMigrated then onSecondary;
            transition secondary_restarted first onSecondary accept HostPowerCycled then onSecondaryPrimaryRestarted;
        }

        /* Observation and evaluation of A-1 -------------------------------------------------- */
        action def ObserveA1 {
            doc /* AirShipWorld.feed() on A3Sys-M, the ROS adapter and the generic core node on the craft: every input stream of a cycle, independent of each other. */
            first start;
            then fork streams;
                then diagnostics;
                then fcsTelemetry;
                then powerMonitor;
                then hostStatus;
                then environment;
                then missionAndCraft;
                then stackConfiguration;
            action diagnostics { doc /* /diagnostics: one status per sensor and FMS node, as in the self-model; detection range, HDOP */ }
            action fcsTelemetry { doc /* fcs_telemetry(): rtt_ms, rssi_percent, time_without_link_s, state of charge, FCS mode, failsafe */ }
            action powerMonitor { doc /* power_monitor(): AiG nodes powered and fuses; a component on an unpowered node is unavailable at once */ }
            action hostStatus { doc /* host_status(): companion computers up, nodes hosted, CPU load */ }
            action environment { doc /* wave height now and at the destination, wind, visibility, GNSS HDOP and satellites, targets */ }
            action missionAndCraft { doc /* objective and phase; craft_state(): distances, speeds, mass, thrust */ }
            action stackConfiguration { doc /* designs and parameters of the active and shadow stacks */ }
            first diagnostics then observed;
            first fcsTelemetry then observed;
            first powerMonitor then observed;
            first hostStatus then observed;
            first environment then observed;
            first missionAndCraft then observed;
            first stackConfiguration then observed;
            join observed;
            then done;
        }

        action def ProjectA1State {
            doc /* Anticipator.project() and the failsafe prediction: the predicted metrics against their thresholds, over the remaining leg. */
            first start;
            then fork projections;
                then energy;
                then seaState;
                then detection;
                then drift;
                then thrust;
                then failsafes;
            action energy { doc /* energy_margin_wh: energy at the destination minus the 20 % reserve, cruise power model plus landing -> energy_reserve */ }
            action seaState { doc /* predicted_wave_height_destination_m against 0.5 m -> sea_state_destination */ }
            action detection { doc /* detection_margin_m: detection range minus stopping distance at the speed -> detection_vs_stopping (CRUISE) */ }
            action drift { doc /* predicted_drift_m: dead-reckoning drift over the leg when GNSS is degraded -> gnss_drift (25 m) */ }
            action thrust { doc /* thrust_margin_n: available thrust minus 3.3 N/kg x mass -> takeoff_thrust (HUMP, TAKEOFF) */ }
            action failsafes { doc /* time left before FS_GCS and BATT_FS_LOW_ACT; ACTING once fired */ }
            first energy then projected;
            first seaState then projected;
            first detection then projected;
            first drift then projected;
            first thrust then projected;
            first failsafes then projected;
            join projected;
            then action predicates { doc /* rtl_feasible, return_last_link_feasible / preferred, land_in_place_preferred, landing_sea_state_ok, sheltered_route_available */ }
            then done;
        }

        action def A1AdaptationCycle {
            doc
            /*
             * One A3Sys reasoning period over A-1 (generic AutonomicCycle, D16, with the A-1
             * application's observation and evaluation). The effect points check the level: a
             * request stamped below the level a service needs is refused at the service as well.
             */
            attribute adaptationTarget : String { doc /* target of the chosen adaptation: STACK, HARDWARE, MISSION or PEOPLE */ }
            first start;
            then action observe : ObserveA1;
            then action evaluate : ProjectA1State;
            then action infer { doc /* closed-world inference over the self-model: components, designs, functions, requirements, objectives, values */ }
            then action plan { doc /* catalogue triggers and preconditions (predicates), priority, attempts, settle time; in DYNAMIC mode, assemblies checked by HardConstraintChecker */ }
            then action classify { doc /* L1 would-have, L2 advised, L3 shadow stack only, L4 confirmed or pre-approved, L5 executed (objective changes) */ }
            then decide;
                if adaptationTarget == "STACK" then reconfigure;
                if adaptationTarget == "HARDWARE" then switchLoad;
                if adaptationTarget == "MISSION" then commandPath;
                else advise;
            action reconfigure { doc /* /stack/{shadow,active}/a3sys_reconfigure and a3sys_migrate: design substitution, re-weighting, node migration */ }
            then record;
            action switchLoad { doc /* /aig/switch_load: power cycle of a sensor or companion-computer node; never a flight-critical node */ }
            then record;
            action commandPath { doc /* /fms/command_path: objective, parameters (cruise_speed_factor), re-plan via sheltered water */ }
            then record;
            action advise { doc /* advisory to the console and the GCS: recommend_abort_takeoff, NO_ALTERNATIVE, decisions below their level */ }
            then record;
            action record { doc /* decision record with trigger and declared value changes; GCS summary */ }
            then done;
        }

        /* The A3Sys-M operator console loop -------------------------------------------------- */
        action def StepRuntime {
            doc /* AirShipRuntime.advance(): one step of dt = 0.2 s of simulated time. */
            attribute cycleDue : Boolean { doc /* a reasoning period has elapsed */ }
            first start;
            then action stepWorld { doc /* MockupWorld.step(): kinematics, energy, link timers, FCS failsafes */ }
            then action scenarioEvents { doc /* the scenario's timed events that are due: faults or A3Sys-side actions */ }
            then action feed : ObserveA1;
            then action heartbeats { doc /* console heartbeat and authority-bus heartbeat */ }
            then decide;
                if cycleDue then cycle;
                else sample;
            action cycle : A1AdaptationCycle;
            then sample;
            action sample { doc /* once a second: state of charge, speed, RSSI, detection range */ }
            then done;
        }

        action def ConsoleTick {
            doc /* AirShipConsole.tick(), every 0.1 s: advance the runtime by speed x 0.1 s in whole steps, then redraw. */
            attribute paused : Boolean;
            first start;
            then decide;
                if paused then redraw;
                else advance;
            action advance { doc /* owed time += 0.1 s x speed; run StepRuntime for each whole dt; effects of the world turned into log lines */ }
            then redraw;
            action redraw { doc /* banner, craft, components, self-model, decisions and events */ }
            then done;
        }
    }
}
