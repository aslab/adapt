# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot (ROS adapter)
# Baseline: A3Sys 09 (worked example); SysML A3SysMyRobot::MyRobotApplication.rosAdapter
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""ROS adapter of MyRobot, loaded by the generic core node (ros_adapter in the deployment
configuration). Standard ROS messages only: MyRobot needs no interfaces package of its own.

Inputs     /lidar/scan     (sensor_msgs/LaserScan, the LiDAR driver's own topic; Nav2 reads
                            /scan, which the camera adaptor may produce instead)
           /battery_state  (sensor_msgs/BatteryState)
           and the generic inputs read by the core node: /diagnostics (amcl pose covariance,
           distances from the navigation stack, health of the other components),
           /a3sys/in/mission, /a3sys/in/stack_configuration
Effectors  the generic services, with the MyRobot names of the deployment configuration
           (/nav2/a3sys_reconfigure, /nav2_shadow/a3sys_reconfigure, /pdu/switch_load,
           /mission/a3sys_command).
"""
from a3sys.ros.application import RosApplicationAdapter
from sensor_msgs.msg import BatteryState, LaserScan

SENSOR_QOS = 10


class MyRobotRosAdapter(RosApplicationAdapter):

    def create_inputs(self) -> None:
        self.node.create_subscription(LaserScan, '/lidar/scan', self._on_scan, SENSOR_QOS)
        self.node.create_subscription(BatteryState, '/battery_state', self._on_battery, 10)

    def _on_scan(self, msg: LaserScan) -> None:
        with self.lock:
            self.application.lidar_scan(list(msg.ranges), msg.range_min, msg.range_max, self.now())

    def _on_battery(self, msg: BatteryState) -> None:
        with self.lock:
            self.application.battery(msg.percentage, self.now())
