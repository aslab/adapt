/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysMyRobotViews.sysml - package A3SysMyRobotViews
 * Role    : MyRobot example application: the main structural and behavioural views
 *           (MR01-MR11). Each view usage is typed by a view definition of A3SysViews, so it
 *           satisfies the same viewpoint as the corresponding view of the generic A3Sys model,
 *           exposes model content of A3SysMyRobot, A3SysMyRobotApplication and
 *           A3SysMyRobotSystem, and selects a rendering. Renderings drawn after these views:
 *           model/myrobot/views/.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysMyRobotViews {
    doc
    /*
     * Views of the MyRobot example. Structure: MR01-MR06. Behaviour: MR07-MR11.
     */

    private import Views::*;
    private import StandardViewDefinitions::*;
    private import A3SysViews::*;

    package Diagrams {

        /* Structure ------------------------------------------------------------------- */
        view <MR01> 'MR01 MyRobot Supervision Context' : OperationalContextView {
            doc /* The robot, A3Sys (generic core with the MyRobot application) and the operator station, connected through the generic ports and the two application inputs (LiDAR scan, battery state). */
            expose A3SysMyRobotSystem::Structure::MyRobotSupervisionContext;
            expose A3SysMyRobotSystem::Structure::MyRobotSupervisionContext::*;
            render asInterconnectionDiagram;
        }
        view <MR02> 'MR02 Robot Navigation Pipelines' : PartInterconnectionView {
            doc /* The parts of the robot and the two navigation pipelines: LiDAR -> AMCL (nav_lidar) and camera -> pointcloud_to_laserscan -> AMCL (nav_camera), made equivalent by the adaptor; Nav2, base, PDU, battery, mission manager. */
            expose A3SysMyRobotSystem::Structure::MyRobot;
            expose A3SysMyRobotSystem::Structure::MyRobot::*;
            render asInterconnectionDiagram;
        }
        view <MR03> 'MR03 MyRobot Application Decomposition' : PartDecompositionView {
            doc /* The MyRobot application plugged into the generic core: LiDAR scan observer, battery observer, range evaluator, effector binding and ROS adapter. */
            expose A3SysMyRobotApplication::MyRobotApplication;
            expose A3SysMyRobotSystem::Structure::MyRobotFullApplication;
            expose A3SysMyRobotSystem::Structure::LidarScanObserver;
            expose A3SysMyRobotSystem::Structure::BatteryObserver;
            expose A3SysMyRobotSystem::Structure::RangeEvaluator;
            expose A3SysMyRobotSystem::Structure::MyRobotRosAdapter;
            render asTreeDiagram;
        }
        view <MR04> 'MR04 A3Sys-M of MyRobot' : PartInterconnectionView {
            doc /* Launch myrobot_m: the generic core node with the MyRobot application, the mockup node (RobotWorld) and the A3Sys Control Console, through ROS topics and services. */
            expose A3SysMyRobotSystem::Structure::MyRobotMLaptop::**;
            expose A3SysMyRobotSystem::Structure::RobotWorldMockup;
            render asInterconnectionDiagram;
        }
        view <MR05> 'MR05 MyRobot Self-Model' : MetamodelView {
            doc /* Values and stakeholders, components, functions and designs, requirements, objectives with the safe-waypoint fallback, and the anticipation parameters. */
            expose A3SysMyRobot::RobotPhaseKind;
            expose A3SysMyRobot::MyRobotApplicationModel::*;
            render asTreeDiagram;
        }
        view <MR06> 'MR06 MyRobot Catalogue of Adaptations' : MetamodelView {
            doc /* The four verified adaptations: power_cycle_lidar, use_camera_scan, go_to_safe_waypoint, recommend_operator_check. */
            expose A3SysMyRobot::MyRobotApplicationModel::my_robot_catalogue::**;
            render asTreeDiagram;
        }

        /* Behaviour ------------------------------------------------------------------- */
        view <MR07> 'MR07 Robot Phases' : BehaviorStateView {
            doc /* PARKED, NAVIGATING (driving or stopped without localisation), ARRIVED. */
            expose A3SysMyRobotSystem::Behavior::RobotPhaseMachine::**;
        }
        view <MR08> 'MR08 Navigation Design (R2, R2t)' : BehaviorStateView {
            doc /* LiDAR publishing zeros: power cycle through the PDU, then the camera scan through the adaptor. */
            expose A3SysMyRobotSystem::Behavior::NavigationDesignMachine::**;
        }
        view <MR09> 'MR09 Goal and Safe Waypoint (R3, R4)' : BehaviorStateView {
            doc /* The goal falls back to the safe waypoint when the operator link is lost or the battery no longer covers the goal (SysSelf Sc5). */
            expose A3SysMyRobotSystem::Behavior::GoalMachine::**;
        }
        view <MR10> 'MR10 Observation and Range Evaluation' : BehaviorActionFlowView {
            doc /* The input streams of a cycle, observed in parallel (the LiDAR judged from its raw scan), and the battery range evaluation. */
            expose A3SysMyRobotSystem::Behavior::ObserveMyRobot::**;
            expose A3SysMyRobotSystem::Behavior::ScanValidFraction;
            expose A3SysMyRobotSystem::Behavior::EvaluateRange::**;
        }
        view <MR11> 'MR11 MyRobot Adaptation Cycle' : BehaviorActionFlowView {
            doc /* One reasoning period over MyRobot: observe, evaluate, infer, plan, classify by level, and the effect point chosen by the target of the adaptation. */
            expose A3SysMyRobotSystem::Behavior::MyRobotAdaptationCycle::**;
        }
    }
}
