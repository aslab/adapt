/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysMyRobotSystem.sysml - package A3SysMyRobotSystem
 * Role    : MyRobot example application: structure and behaviour of the robot and of its
 *           supervision by A3Sys, as implemented in lyrical_pkg/applications/myrobot
 *           (application.py, ros_adapter.py; the mockups sim.py, harness.py, mockup_node.py,
 *           scenarios.py). Views in A3SysMyRobotViews.sysml. The self-model content is in
 *           A3SysMyRobot.sysml, whose layout belongs to lyrical_pkg/tools/yaml2sysml.py; the
 *           application interface is in A3SysMyRobotApplication.sysml.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysMyRobotSystem {
    doc
    /*
     * MyRobot, the running example of the SysSelf article and of A3Sys 09: a Nav2 mobile robot
     * that drives along a route to a goal, with a safe waypoint near the start. It localises
     * with AMCL on the scan of a 2D LiDAR (design nav_lidar), or on the scan that the
     * pointcloud_to_laserscan adaptor derives from the RGB-D camera (nav_camera): two designs
     * with different interfaces made equivalent by the adaptor (SysSelf Sc1, Sc4). The LiDAR
     * is judged from its raw scan: a driver alive but publishing zeros is unavailable. When no
     * reconfiguration restores the operator link, or the battery no longer covers the goal,
     * the goal changes to the safe waypoint (Sc5).
     */

    public import Items::*;
    public import Structure::*;
    public import Behavior::*;

    /* ======================================================================================== */
    package Items {
        doc /* What flows between the parts of the robot (standard ROS 2 messages). */
        private import ScalarValues::*;

        enum def RobotFaultKind {
            doc /* Faults of the A3Sys-M mockup world (sim.py FAULTS). */
            lidar_zeros; lidar_transient; camera_loss; link_loss; link_restore; battery_drain;
        }
        item def LaserScan {
            doc /* sensor_msgs/LaserScan: /lidar/scan from the LiDAR driver, /scan for Nav2. */
            attribute ranges : Real[0..*];
            attribute rangeMin : Real;
            attribute rangeMax : Real;
        }
        item def PointCloud { doc /* sensor_msgs/PointCloud2 of the RGB-D camera. */ }
        item def PoseEstimate { doc /* geometry_msgs/PoseWithCovarianceStamped from AMCL; pose_cov_m in /diagnostics. */ attribute poseCovM : Real; }
        item def VelocityCommand { doc /* geometry_msgs/Twist on /cmd_vel. */ }
        item def BatteryState { doc /* sensor_msgs/BatteryState: /battery_state. */ attribute percentage : Real; }
        item def OperatorMessage { doc /* Traffic of the radio link with the operator station. */ }
    }

    /* ======================================================================================== */
    package Structure {
        doc /* The robot, the MyRobot application, and their two deployments (myrobot_m, myrobot_soi). */
        private import ScalarValues::*;
        private import Items::*;
        private import A3SysArchitecture::Ports::*;
        private import A3SysArchitecture::Core::ApplicationObserver;
        private import A3SysArchitecture::Core::ApplicationEvaluator;
        private import A3SysArchitecture::Core::RosApplicationAdapter;
        private import A3SysArchitecture::Core::A3SysCore;
        private import A3SysArchitecture::Console::A3SysControlConsole;
        private import A3SysMyRobotApplication::MyRobotApplication;
        private import Behavior::*;

        /* Ports of the robot ---------------------------------------------------------------- */
        port def ScanPort { out item scan : LaserScan; }
        port def PointCloudPort { out item cloud : PointCloud; }
        port def PosePort { out item pose : PoseEstimate; }
        port def VelocityPort { out item cmdVel : VelocityCommand; }
        port def BatteryPort { out item battery : BatteryState; }
        port def OperatorLinkPort { inout item msg : OperatorMessage; }

        /* Components of the robot (named as in the self-model) ------------------------------ */
        abstract part def RobotComponent {
            doc /* A component of the self-model; reports its health on /diagnostics (all but the LiDAR, judged from its scan). */
            port diagnosticsOut : DiagnosticsPort;
        }
        part def Lidar :> RobotComponent {
            doc /* lidar: 2D LiDAR (Hokuyo) on port 3 of the power distribution unit. Publishes zeros when it fails (SysSelf Sc1). */
            port scanOut : ScanPort;
            port powerIn : ~PowerPort;
        }
        part def RgbdCamera :> RobotComponent {
            doc /* camera: RGB-D camera (RealSense D435) publishing point clouds. */
            port cloudOut : PointCloudPort;
        }
        part def PointcloudToLaserscan :> RobotComponent {
            doc /* pointcloud_to_laserscan: interface adaptor, point cloud in, laser scan out; started by the Nav2 lifecycle adapter for nav_camera. */
            port cloudIn : ~PointCloudPort;
            port scanOut : ScanPort;
        }
        part def Amcl :> RobotComponent {
            doc /* amcl: localisation on the scan; without a usable scan the pose covariance grows (2.5 m) and the robot stops. */
            port scanIn : ~ScanPort;
            port poseOut : PosePort;
        }
        part def Nav2 :> RobotComponent {
            doc /* nav2: planner and controller; distances to the goal and to the safe waypoint in /diagnostics. A lifecycle adapter selects the design of navigation. */
            attribute hasControlAuthority : Boolean;
            port poseIn : ~PosePort;
            port cmdVelOut : VelocityPort;
            port lifecycle : LifecyclePort;
            port validationClient : ~TrajectoryValidationPort;
            part planner;
            part controller;
        }
        part def Base :> RobotComponent {
            doc /* base: wheel motors. Flight-critical in the self-model: never switched by A3Sys. */
            port cmdVelIn : ~VelocityPort;
            port powerIn : ~PowerPort;
        }
        part def OperatorLink :> RobotComponent {
            doc /* operator_link: radio link with the operator station. */
            port radio : OperatorLinkPort;
        }
        part def PowerDistributionUnit {
            doc /* PDU: switchable outputs; only pdu_port_3 (the LiDAR) is switchable by A3Sys. Serves /pdu/switch_load. */
            port loadSwitch : LoadSwitchPort;
            port port3 : PowerPort;
            port basePower : PowerPort;
        }
        part def Battery {
            doc /* Full battery: 3000 m of driving; reserve 10 %. */
            port powerOut : PowerPort;
            port stateOut : BatteryPort;
        }
        part def MissionManager {
            doc /* Goal of the robot: waypoints_goal or safe_waypoint; phase PARKED, NAVIGATING, ARRIVED. Serves /mission/a3sys_command. */
            port missionOut : MissionPort;
            port commandPath : CommandPathPort;
            exhibit state goal : GoalMachine;
        }

        part def MyRobot {
            doc
            /*
             * The robot. Both navigation pipelines exist: LiDAR -> AMCL (nav_lidar) and camera ->
             * pointcloud_to_laserscan -> AMCL (nav_camera); the Nav2 lifecycle adapter starts the
             * one the design in use needs. A second Nav2 instance without control authority is
             * the shadow stack (myrobot_m only). Its boundary ports delegate, by binding, to the
             * ports of its parts, so that a context connects to the robot at one level.
             */
            // Boundary ports, bound to the ports of the parts below
            port scanOut : ScanPort;
            port batteryStateOut : BatteryPort;
            port cameraDiagnosticsOut : DiagnosticsPort;
            port adaptorDiagnosticsOut : DiagnosticsPort;
            port amclDiagnosticsOut : DiagnosticsPort;
            port nav2DiagnosticsOut : DiagnosticsPort;
            port baseDiagnosticsOut : DiagnosticsPort;
            port operatorLinkDiagnosticsOut : DiagnosticsPort;
            port missionOut : MissionPort;
            port nav2Lifecycle : LifecyclePort;
            port nav2ShadowLifecycle : LifecyclePort;
            port loadSwitch : LoadSwitchPort;
            port commandPath : CommandPathPort;
            port validationClient : ~TrajectoryValidationPort;
            port radio : OperatorLinkPort;

            part lidar : Lidar;
            part camera : RgbdCamera;
            part adaptor : PointcloudToLaserscan;
            part amcl : Amcl;
            part nav2 : Nav2 { attribute :>> hasControlAuthority = true; }
            part nav2Shadow : Nav2[0..1] { attribute :>> hasControlAuthority = false; }
            part base : Base;
            part operatorLink : OperatorLink;
            part pdu : PowerDistributionUnit;
            part battery : Battery;
            part missionManager : MissionManager;
            exhibit state phases : RobotPhaseMachine;
            exhibit state navigationDesign : NavigationDesignMachine;

            connect lidar.scanOut to amcl.scanIn {
                doc /* nav_lidar */
            }
            connect camera.cloudOut to adaptor.cloudIn {
                doc /* nav_camera */
            }
            connect adaptor.scanOut to amcl.scanIn {
                doc /* nav_camera: the same interface as the LiDAR scan */
            }
            connect amcl.poseOut to nav2.poseIn;
            connect nav2.cmdVelOut to base.cmdVelIn;
            connect pdu.port3 to lidar.powerIn;
            connect pdu.basePower to base.powerIn;
            connect battery.powerOut to pdu.basePower;

            bind scanOut = lidar.scanOut;
            bind batteryStateOut = battery.stateOut;
            bind cameraDiagnosticsOut = camera.diagnosticsOut;
            bind adaptorDiagnosticsOut = adaptor.diagnosticsOut;
            bind amclDiagnosticsOut = amcl.diagnosticsOut;
            bind nav2DiagnosticsOut = nav2.diagnosticsOut;
            bind baseDiagnosticsOut = base.diagnosticsOut;
            bind operatorLinkDiagnosticsOut = operatorLink.diagnosticsOut;
            bind missionOut = missionManager.missionOut;
            bind nav2Lifecycle = nav2.lifecycle;
            bind nav2ShadowLifecycle = nav2Shadow.lifecycle;
            bind loadSwitch = pdu.loadSwitch;
            bind commandPath = missionManager.commandPath;
            bind validationClient = nav2.validationClient;
            bind radio = operatorLink.radio;
        }

        /* The MyRobot application, in full -------------------------------------------------- */
        part def LidarScanObserver :> ApplicationObserver {
            doc /* lidar_scan(): the LiDAR is available only if some readings are valid (finite, > 0, within range): scan_valid_fraction > 0 (SysSelf Sc1). */
            port scanIn : ~ScanPort;
            calc validFraction : ScanValidFraction;
        }
        part def BatteryObserver :> ApplicationObserver {
            doc /* battery(): state of charge -> metric battery_soc. */
            port batteryIn : ~BatteryPort;
        }
        part def RangeEvaluator :> ApplicationEvaluator {
            doc
            /*
             * evaluate(): usable range = battery_soc x 3000 m - 10 % reserve; goal_range_margin_m =
             * usable range - distance to the goal (requirement goal_reachable, predicted);
             * predicate safe_waypoint_reachable; anticipation goal_range. validate_trajectory():
             * a path is valid if it fits in the usable range. readiness(): goal_range_margin_m.
             */
            perform action evaluate : EvaluateRange;
        }
        part def MyRobotRosAdapter :> RosApplicationAdapter {
            doc /* Subscribes /lidar/scan and /battery_state; standard ROS messages only. */
            port scanIn : ~ScanPort;
            port batteryIn : ~BatteryPort;
        }
        part def MyRobotFullApplication :> MyRobotApplication {
            doc /* MyRobotApplication of application.py with the types of its parts: the two observers, the range evaluator and the ROS adapter. Diagnostics, mission and stack configuration are read by the generic core. */
            part :>> scanObserver : LidarScanObserver;
            part :>> batteryObserver : BatteryObserver;
            part :>> evaluator : RangeEvaluator;
            part :>> rosAdapter : MyRobotRosAdapter;
        }

        /* MyRobot supervised by A3Sys ------------------------------------------------------- */
        part def OperatorStation {
            doc /* The operator station: the A3Sys Control Console and the radio link to the robot. */
            port radio : OperatorLinkPort;
            port consoleLink : ~ConsoleLinkPort;
            part console : A3SysControlConsole;
            bind consoleLink = console.link;
        }
        part def MyRobotSupervisionContext {
            doc
            /*
             * The robot under A3Sys. On the robot (myrobot_soi): ceiling L2, no shadow Nav2, no
             * switchable PDU port, no mission command path. With the mockups (myrobot_m): ceiling
             * L5 and everything connected.
             */
            part robot : MyRobot;
            part a3sys : A3SysCore {
                part :>> application : MyRobotFullApplication;
                // Ports of the MyRobot application, brought to the boundary of the core
                port scanIn : ~ScanPort;
                port batteryIn : ~BatteryPort;
                bind scanIn = application.scanObserver.scanIn;
                bind batteryIn = application.batteryObserver.batteryIn;
            }
            part station : OperatorStation;
            part operator {
                doc /* Robotic worker and mine worker: set the level, confirm, check the robot. */
            }

            // Every connection joins boundary ports of the four parts above
            connect robot.scanOut to a3sys.scanIn;
            connect robot.batteryStateOut to a3sys.batteryIn;
            connect robot.cameraDiagnosticsOut to a3sys.diagnosticsIn;
            connect robot.adaptorDiagnosticsOut to a3sys.diagnosticsIn;
            connect robot.amclDiagnosticsOut to a3sys.diagnosticsIn;
            connect robot.nav2DiagnosticsOut to a3sys.diagnosticsIn;
            connect robot.baseDiagnosticsOut to a3sys.diagnosticsIn;
            connect robot.operatorLinkDiagnosticsOut to a3sys.diagnosticsIn;
            connect robot.missionOut to a3sys.missionIn;
            connect a3sys.activeLifecycleOut to robot.nav2Lifecycle;
            connect a3sys.shadowLifecycleOut to robot.nav2ShadowLifecycle;
            connect a3sys.loadSwitchOut to robot.loadSwitch;
            connect a3sys.commandPathOut to robot.commandPath;
            connect robot.validationClient to a3sys.validation;
            connect a3sys.consoleLink to station.consoleLink;
            connect robot.radio to station.radio;
            connect operator to station {
                doc /* The operator works with the robot through the A3Sys Control Console of the station. */
            }
        }
        part myRobotSupervision : MyRobotSupervisionContext;

        /* A3Sys-M of MyRobot --------------------------------------------------------------- */
        part def RobotWorldMockup {
            doc
            /*
             * RobotWorld (sim.py) behind the ROS node a3sys_myrobot_mockups: a one-dimensional
             * robot on a 1500 m route (start 200 m, safe waypoint 100 m, 0.8 m/s). Publishes
             * /diagnostics, /lidar/scan, /battery_state, /a3sys/in/mission and
             * /a3sys/in/stack_configuration; serves /nav2{,_shadow}/a3sys_reconfigure,
             * /pdu/switch_load, /mission/a3sys_command (each refuses a lower level stamp),
             * /a3sys_m/select_scenario and /a3sys_m/inject_fault.
             */
            attribute seed : Integer;
            port scanOut : ScanPort;
            port batteryOut : BatteryPort;
            port diagnosticsOut : DiagnosticsPort;
            port missionOut : MissionPort;
            port lifecycle : LifecyclePort;
            port shadowLifecycle : LifecyclePort;
            port loadSwitch : LoadSwitchPort;
            port commandPath : CommandPathPort;
            port faultIn : ~FaultInjectionPort;
            exhibit state phases : RobotPhaseMachine;
            exhibit state navigationDesign : NavigationDesignMachine;
            exhibit state goal : GoalMachine;
        }
        part def MyRobotMLaptop {
            doc /* A3Sys-M of MyRobot (launch myrobot_m): the generic core node with the MyRobot application, the mockup node and the A3Sys Control Console, on one computer; scenarios R1-R4. */
            part core : A3SysCore {
                part :>> application : MyRobotFullApplication;
            }
            part mockups : RobotWorldMockup;
            part console : A3SysControlConsole;

            connect mockups.scanOut to core.application.scanObserver.scanIn;
            connect mockups.batteryOut to core.application.batteryObserver.batteryIn;
            connect mockups.diagnosticsOut to core.diagnosticsIn;
            connect mockups.missionOut to core.missionIn;
            connect core.activeLifecycleOut to mockups.lifecycle;
            connect core.shadowLifecycleOut to mockups.shadowLifecycle;
            connect core.loadSwitchOut to mockups.loadSwitch;
            connect core.commandPathOut to mockups.commandPath;
            connect core.consoleLink to console.link;
        }
        part myRobotM : MyRobotMLaptop;
    }

    /* ======================================================================================== */
    package Behavior {
        doc /* Behaviour of MyRobot under A3Sys: phases, navigation design, goal, observation, evaluation, adaptation cycle. */
        private import ScalarValues::*;

        package Signals {
            attribute def GoalSet { doc /* A goal is given to the mission manager. */ }
            attribute def LocalisationLost { doc /* pose_cov_m above 0.5 m: no usable scan; the robot stops. */ }
            attribute def LocalisationRegained;
            attribute def TargetReached;
            attribute def GoalCommanded { attribute objectiveName : String; }
            attribute def ScanInvalid { doc /* All readings zero or invalid: lidar UNAVAILABLE. */ }
            attribute def ScanValid;
            attribute def DesignSelected { attribute design : String; }
            attribute def SettleTimeElapsed;
            attribute def OperatorLinkLost { doc /* operator_communication FAILED: no design without operator_link. */ }
            attribute def OperatorLinkRestored;
            attribute def GoalUnreachable { doc /* goal_reachable VIOLATED: goal_range_margin_m < 0 (predicted). */ }
        }
        private import Signals::*;

        /* State machines -------------------------------------------------------------------- */
        state def RobotPhaseMachine {
            doc /* Mission phases (RobotPhaseKind). pose_covariance and goal_reachable apply only in NAVIGATING; PARKED and ARRIVED are the rest phases where myrobot_soi allows raising the level. */
            entry; then parked;
            state parked { doc /* PARKED: phase role IDLE */ }
            state navigating {
                doc /* NAVIGATING: 0.8 m/s towards the target while localised */
                entry; then driving;
                state driving;
                state stopped { doc /* no usable scan: AMCL pose covariance 2.5 m, speed 0 */ }
                transition driving_stopped first driving accept LocalisationLost then stopped;
                transition stopped_driving first stopped accept LocalisationRegained then driving;
            }
            state arrived { doc /* ARRIVED: phase role COMPLETED */ }
            transition parked_navigating first parked accept GoalSet then navigating;
            transition navigating_arrived first navigating accept TargetReached then arrived;
            transition arrived_navigating first arrived accept GoalCommanded then navigating;
        }

        state def NavigationDesignMachine {
            doc
            /*
             * The design of navigation in use (R2, R2t). The LiDAR is first power-cycled through
             * pdu_port_3 (power_cycle_lidar, L4, settle 4 s); if it does not recover,
             * use_camera_scan selects nav_camera (L3 shadow Nav2 only, L4 confirmed or
             * pre-approved, L5 on its own): robot_integrity DECREASED. The goal is not changed for
             * a sensor loss.
             */
            entry; then navLidar;
            state navLidar { doc /* nav_lidar: lidar, amcl, nav2, base; quality 0.9 */ }
            state powerCycling { doc /* pdu_port_3 power-cycled; waiting for the settle time */ }
            state navCamera { doc /* nav_camera: camera, pointcloud_to_laserscan, amcl, nav2, base; quality 0.5 */ }
            transition lidar_cycle first navLidar accept ScanInvalid then powerCycling;
            transition cycle_lidar first powerCycling accept ScanValid then navLidar;
            transition cycle_camera first powerCycling accept s : DesignSelected if s.design == "nav_camera" then navCamera;
            transition camera_lidar first navCamera accept s : DesignSelected if s.design == "nav_lidar" then navLidar;
        }

        state def GoalMachine {
            doc
            /*
             * The goal (R3, R4; SysSelf Sc5). waypoints_goal falls back to safe_waypoint when
             * operator_communication has failed or goal_reachable is violated, and the safe
             * waypoint is reachable (go_to_safe_waypoint, mission command path, L5). With the
             * link lost, recommend_operator_check advises people from L2.
             */
            entry; then waypointsGoal;
            state waypointsGoal { doc /* exploration, efficiency; requires goal_reachable */ }
            state safeWaypoint { doc /* robot_integrity; wait for maintenance */ }
            transition goal_safe first waypointsGoal accept g : GoalCommanded if g.objectiveName == "safe_waypoint" then safeWaypoint;
            transition safe_goal first safeWaypoint accept g : GoalCommanded if g.objectiveName == "waypoints_goal" then waypointsGoal;
        }

        /* Observation and evaluation -------------------------------------------------------- */
        calc def ScanValidFraction {
            doc /* Fraction of finite readings > 0 within [range_min, range_max]: the LiDAR is available only if it is > 0. */
            in ranges : Real[0..*];
            in rangeMin : Real;
            in rangeMax : Real;
            return fraction : Real;
        }

        action def ObserveMyRobot {
            doc /* MyRobotWorld.feed() on A3Sys-M, the ROS adapter and the generic core node on the robot: the input streams of a cycle. */
            first start;
            then fork streams;
                then diagnostics;
                then lidarScan;
                then battery;
                then mission;
                then stackConfiguration;
            action diagnostics { doc /* /diagnostics: camera, adaptor, amcl (pose_cov_m), nav2 (distance_to_goal_m, distance_to_safe_waypoint_m, speed), base, operator_link */ }
            action lidarScan { doc /* /lidar/scan: ScanValidFraction; all zeros -> lidar UNAVAILABLE although its driver is alive */ }
            action battery { doc /* /battery_state -> battery_soc */ }
            action mission { doc /* objective and phase */ }
            action stackConfiguration { doc /* design of navigation in the active and shadow Nav2 */ }
            first diagnostics then observed;
            first lidarScan then observed;
            first battery then observed;
            first mission then observed;
            first stackConfiguration then observed;
            join observed;
            then done;
        }

        action def EvaluateRange {
            doc /* MyRobotApplication.evaluate(): the battery range against the remaining distances. */
            first start;
            then action usableRange { doc /* battery_soc x 3000 m - 10 % reserve -> battery_range_m */ }
            then action margin { doc /* goal_range_margin_m = usable range - distance_to_goal_m -> goal_reachable (>= 0, NAVIGATING) */ }
            then action predicate { doc /* safe_waypoint_reachable = usable range >= distance_to_safe_waypoint_m (precondition of go_to_safe_waypoint) */ }
            then action anticipation { doc /* goal_range: threat when the margin is negative */ }
            then done;
        }

        action def MyRobotAdaptationCycle {
            doc /* One A3Sys reasoning period over MyRobot (generic AutonomicCycle, every 1 s). */
            attribute adaptationTarget : String { doc /* STACK, HARDWARE, MISSION or PEOPLE */ }
            first start;
            then action observe : ObserveMyRobot;
            then action evaluate : EvaluateRange;
            then action infer { doc /* components, designs, functions, requirements, objectives, values */ }
            then action plan { doc /* catalogue triggers and preconditions, priority, attempts, settle time */ }
            then action classify { doc /* L1 would-have, L2 advised, L3 shadow Nav2 only, L4 confirmed or pre-approved, L5 executed */ }
            then decide;
                if adaptationTarget == "STACK" then reconfigure;
                if adaptationTarget == "HARDWARE" then switchLoad;
                if adaptationTarget == "MISSION" then command;
                else advise;
            action reconfigure { doc /* /nav2{,_shadow}/a3sys_reconfigure: use_camera_scan */ }
            then record;
            action switchLoad { doc /* /pdu/switch_load: power_cycle_lidar; never the base */ }
            then record;
            action command { doc /* /mission/a3sys_command: go_to_safe_waypoint */ }
            then record;
            action advise { doc /* recommend_operator_check; decisions below their level */ }
            then record;
            action record { doc /* decision record with trigger and declared value changes */ }
            then done;
        }
    }
}
