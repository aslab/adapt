/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysMyRobotApplication.sysml - package A3SysMyRobotApplication
 * Role    : MyRobot example application: the application interface (observation, evaluation,
 *           effector binding) of the ROS 2 packages lyrical_pkg/applications/myrobot.
 *           Kept apart from A3SysMyRobot.sysml, whose layout belongs to lyrical_pkg/tools/yaml2sysml.py.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysMyRobotApplication {
    doc
    /*
     * Application interface of MyRobot: how A3Sys observes, evaluates and reconfigures the
     * robot (A3SysArchitecture::Core::Application). MyRobot is the running example of the
     * SysSelf article (doc/reference/SysSelf_Article), a Nav2 mobile robot:
     *
     *   lidar                    2D LiDAR (Hokuyo), powered through port 3 of the power
     *                            distribution unit
     *   camera                   RGB-D camera (RealSense D435) publishing point clouds
     *   pointcloud_to_laserscan  interface adaptor: point cloud in, laser scan out
     *   amcl, nav2               localisation, planner and controller
     *   base                     wheel motors (never switched: flightCritical)
     *   operator_link            radio link to the operator station
     *
     * The designs nav_lidar and nav_camera realise the same navigation capability with
     * different interfaces; the adaptor makes them equivalent (SysSelf Sc1, Sc4: Yoneda
     * equivalence). When no reconfiguration restores the waypoint goal, the goal changes to
     * the safe waypoint (Sc5). The self-model is in package A3SysMyRobot (A3SysMyRobot.sysml).
     */

    public import A3SysMyRobot;
    private import ScalarValues::*;

    /* Application interface: observation, evaluation and reconfiguration of MyRobot ------------ */
    part def MyRobotApplication :> A3SysArchitecture::Core::Application {
        doc
        /*
         * The MyRobot application (ROS 2 packages lyrical_pkg/applications/myrobot). Observes
         * the raw LiDAR scan (all-zero or invalid scans make the LiDAR unavailable, as the
         * SysSelf observer does) and the battery state; evaluates the battery range against
         * the distances to the goal and to the safe waypoint; binds the effect points to the
         * Nav2 lifecycle services, the power distribution unit and the mission manager. Uses
         * standard ROS messages only: no interfaces package of its own.
         */
        attribute :>> name = "myrobot";
        attribute :>> pluginSpec = "a3sys_myrobot.application:MyRobotApplication";
        part scanObserver : A3SysArchitecture::Core::ApplicationObserver :> observers;
        part batteryObserver : A3SysArchitecture::Core::ApplicationObserver :> observers;
        part :>> effectors {
            attribute :>> reconfigureActive = "/nav2/a3sys_reconfigure";
            attribute :>> reconfigureShadow = "/nav2_shadow/a3sys_reconfigure";
            attribute :>> switchLoad = "/pdu/switch_load";
            attribute :>> commandPath = "/mission/a3sys_command";
        }
        part :>> rosAdapter {
            attribute :>> adapterSpec = "a3sys_myrobot.ros_adapter:MyRobotRosAdapter";
        }
    }
}
