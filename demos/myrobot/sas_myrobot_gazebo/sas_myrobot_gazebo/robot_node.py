# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : SAS v3 - example application MyRobot in Gazebo: robot software node
# Baseline: sas_myrobot_mockups.mockup_node (the same interfaces, on a simulated Pioneer 2-AT)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The software of the simulated Pioneer 2-AT that SAS supervises, around Gazebo and Nav2.

It gives SAS the same interfaces as the mock-up (README of sas_myrobot, "Run on a real
robot"), from the simulated robot:

Reads      /lidar/raw (the Gazebo LiDAR), /camera/scan (pointcloud_to_laserscan on the
           Gazebo RGB-D camera), /camera/camera_info, /odom, /amcl_pose, TF map -> base_footprint,
           the Nav2 actions navigate_to_pose and compute_path_to_pose
Publishes  /lidar/scan (the LiDAR driver: nothing without power, zeros under a LiDAR fault),
           /scan (what Nav2 reads: the LiDAR or the camera scan, by the active design),
           /battery_state, /diagnostics, /sas/in/mission, /sas/in/stack_configuration
Serves     /nav2/sas_reconfigure, /nav2_shadow/sas_reconfigure, /pdu/switch_load,
           /mission/sas_command (the effectors of the deployment configuration), and the
           test controls of the mock-up: /sas_m/select_scenario, /sas_m/inject_fault
Drives     Nav2 along the patrol of config/mission.yaml, or to the safe waypoint.
"""
import json
import math
import sys
from functools import partial
from typing import Optional

import rclpy
from sas_interfaces.msg import MissionState, StackConfiguration
from sas_interfaces.srv import CommandPath, InjectFault, Reconfigure, SelectScenario, SwitchLoad
from action_msgs.msg import GoalStatus
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav2_msgs.action import ComputePathToPose, NavigateToPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import BatteryState, CameraInfo, LaserScan
from tf2_ros import Buffer, TransformException, TransformListener

from .robot_software import CLEAR, FAULTS, SAFE_WAYPOINT, RobotSoftware, pairs

AMCL_QOS = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE)
AMCL_QOS.durability = rclpy.qos.DurabilityPolicy.TRANSIENT_LOCAL


def yaw_quaternion(yaw: float):
    return 0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)


class RobotNode(Node):
    def __init__(self):
        super().__init__('sas_myrobot_robot')
        p = self.declare_parameter
        p('start', [0.0, 0.0, 0.0])
        p('safe_waypoint', [0.0, 0.0, 0.0])
        p('waypoints', [1.0, 0.0])
        p('laps', 1)
        p('soc', 0.9)
        p('drain_cap_soc', 0.15)
        p('drain_factor', 2.0)
        p('power_cycle_s', 2.0)
        p('autostart', True)
        p('scenario', '')
        p('stale_s', 1.5)
        p('path_check_s', 5.0)
        get = lambda name: self.get_parameter(name).value          # noqa: E731
        self.start_pose = [float(v) for v in get('start')]
        safe = [float(v) for v in get('safe_waypoint')]
        self.sw = RobotSoftware(pairs(get('waypoints')), (safe[0], safe[1]), laps=int(get('laps')),
                                soc=float(get('soc')), drain_cap_soc=float(get('drain_cap_soc')),
                                drain_factor=float(get('drain_factor')), power_cycle_s=float(get('power_cycle_s')))
        self.autostart = bool(get('autostart'))
        self.stale_s = float(get('stale_s'))
        self.pending_scenario = str(get('scenario'))
        self.events = []                 # (time from the scenario start, fault), sorted
        self.scenario_t0 = None

        # Robot state seen by this node
        self.x, self.y = self.start_pose[0], self.start_pose[1]
        self.localised = False
        self.last_odom_xy = None
        self.speed = 0.0
        self.pose_cov: Optional[float] = None
        self.last = {'camera': -math.inf, 'camera_scan': -math.inf, 'odom': -math.inf}
        self.safe_path_m: Optional[float] = None

        # Nav2 goal in progress
        self.goal_handle = None
        self.goal_pending = False
        self.goal_key = None
        self.generation = 0
        self.retry_at = -math.inf
        self.path_pending = False

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # Reliable publishers: they serve reliable readers (the SAS adapter) and best-effort
        # readers (Nav2's sensor-data subscriptions) alike
        self.pub_lidar = self.create_publisher(LaserScan, '/lidar/scan', 10)
        self.pub_scan = self.create_publisher(LaserScan, '/scan', 10)
        self.pub_battery = self.create_publisher(BatteryState, '/battery_state', 10)
        self.pub_diag = self.create_publisher(DiagnosticArray, '/diagnostics', 10)
        self.pub_mission = self.create_publisher(MissionState, '/sas/in/mission', 10)
        self.pub_stack = self.create_publisher(StackConfiguration, '/sas/in/stack_configuration', 10)

        self.create_subscription(LaserScan, '/lidar/raw', self._on_lidar, qos_profile_sensor_data)
        self.create_subscription(LaserScan, '/camera/scan', self._on_camera_scan, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, '/camera/camera_info', self._on_camera_info, qos_profile_sensor_data)
        self.create_subscription(Odometry, '/odom', self._on_odom, 10)
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self._on_amcl, AMCL_QOS)

        self.create_service(Reconfigure, '/nav2/sas_reconfigure', partial(self._reconfigure, 'active'))
        self.create_service(Reconfigure, '/nav2_shadow/sas_reconfigure', partial(self._reconfigure, 'shadow'))
        self.create_service(SwitchLoad, '/pdu/switch_load', self._switch)
        self.create_service(CommandPath, '/mission/sas_command', self._command)
        self.create_service(SelectScenario, '/sas_m/select_scenario', self._select)
        self.create_service(InjectFault, '/sas_m/inject_fault', self._inject)

        self.nav = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.planner = ActionClient(self, ComputePathToPose, 'compute_path_to_pose')

        self.create_timer(0.2, self._publish)
        self.create_timer(0.5, self._mission_tick)
        self.create_timer(float(get('path_check_s')), self._check_safe_path)
        self.get_logger().info(f'Pioneer 2-AT software running: patrol of {len(self.sw.plan)} waypoints, '
                               f'safe waypoint {self.sw.safe}')

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def fresh(self, key: str) -> bool:
        return self.now() - self.last[key] <= self.stale_s

    # ------------------------------------------------------------------------------ sensors
    def _on_lidar(self, msg: LaserScan) -> None:
        ranges = self.sw.lidar_out(msg.ranges, self.now())
        if ranges is None:
            return                                              # no power: the driver is silent
        msg.ranges = ranges
        msg.intensities = []
        msg.header.frame_id = 'laser'                           # the driver's frame, whatever Gazebo calls it
        self.pub_lidar.publish(msg)
        if self.sw.scan_source() == 'lidar':
            self.pub_scan.publish(msg)

    def _on_camera_scan(self, msg: LaserScan) -> None:
        self.last['camera_scan'] = self.now()
        if self.sw.scan_source() == 'camera' and self.sw.camera_scan_usable():
            self.pub_scan.publish(msg)

    def _on_camera_info(self, _msg: CameraInfo) -> None:
        self.last['camera'] = self.now()

    def _on_odom(self, msg: Odometry) -> None:
        self.last['odom'] = self.now()
        x, y = msg.pose.pose.position.x, msg.pose.pose.position.y
        if self.last_odom_xy is not None:
            self.sw.drive(math.hypot(x - self.last_odom_xy[0], y - self.last_odom_xy[1]))
        self.last_odom_xy = (x, y)
        self.speed = math.hypot(msg.twist.twist.linear.x, msg.twist.twist.linear.y)

    def _on_amcl(self, msg: PoseWithCovarianceStamped) -> None:
        c = msg.pose.covariance
        self.pose_cov = math.sqrt(max(c[0], c[7], 0.0))

    def _update_pose(self) -> None:
        try:
            t = self.tf_buffer.lookup_transform('map', 'base_footprint', Time())
        except TransformException:
            return
        self.x, self.y = t.transform.translation.x, t.transform.translation.y
        self.localised = True

    # ------------------------------------------------------------------------------ outputs
    def _publish(self) -> None:
        self._update_pose()
        stamp = self.get_clock().now().to_msg()
        to_safe = self.safe_path_m if self.safe_path_m is not None else \
            math.hypot(self.sw.safe[0] - self.x, self.sw.safe[1] - self.y)
        fresh = {k: self.fresh(k) for k in self.last}
        fresh['nav2'] = self.nav.server_is_ready()
        diag = DiagnosticArray()
        diag.header.stamp = stamp
        for d in self.sw.diagnostics(fresh, self.pose_cov, self.sw.distance_to_goal(self.x, self.y), to_safe,
                                     self.speed):
            status = DiagnosticStatus(name=d['name'], hardware_id=d['hardware_id'], message='gazebo')
            status.level = bytes([d['level']]) if isinstance(DiagnosticStatus().level, bytes) else d['level']
            status.values = [KeyValue(key=k, value=v) for k, v in d['values'].items()]
            diag.status.append(status)
        self.pub_diag.publish(diag)
        battery = BatteryState(percentage=float(self.sw.soc), present=True)
        battery.header.stamp = stamp
        self.pub_battery.publish(battery)
        self.pub_mission.publish(MissionState(stamp=stamp, objective=self.sw.objective, phase=self.sw.phase))
        for stack in ('active', 'shadow'):
            cfg = self.sw.stack_configuration(stack)
            self.pub_stack.publish(StackConfiguration(
                stack=stack, has_control_authority=cfg['has_control_authority'],
                functions=list(cfg['designs'].keys()), designs=list(cfg['designs'].values()),
                params_json=json.dumps(cfg['params'])))

    # ------------------------------------------------------------------------------ mission
    def _mission_tick(self) -> None:
        now = self.now()
        if self.sw.phase == 'PARKED' and self.autostart and self.localised and self.nav.server_is_ready():
            self.sw.start()
            self.get_logger().info('mission started: patrol (objective waypoints_goal)')
            if self.pending_scenario:
                self.get_logger().info(self._start_scenario(self.pending_scenario))
                self.pending_scenario = ''
        while self.events and self.scenario_t0 is not None and self.events[0][0] <= now - self.scenario_t0:
            _, fault = self.events.pop(0)
            self.sw.inject(fault)
            self.get_logger().info(f'scenario event {fault}')
        if self.sw.battery_empty():
            if self.goal_handle is not None or self.goal_pending:
                self.get_logger().warning('battery empty: the robot stops')
            self._cancel_goal()
            return
        target = self.sw.target()
        if target is None:
            self._cancel_goal()
            return
        key = (self.sw.objective, self.sw.index)
        if self.goal_key is not None and self.goal_key != key:
            self._cancel_goal()                                 # the objective changed
        if self.goal_key is None and not self.goal_pending and now >= self.retry_at:
            self._send_goal(target, key)

    def _send_goal(self, target, key) -> None:
        if not self.nav.server_is_ready():
            return
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x, goal.pose.pose.position.y = float(target[0]), float(target[1])
        q = yaw_quaternion(self.sw.next_heading())
        o = goal.pose.pose.orientation
        o.x, o.y, o.z, o.w = q
        self.goal_pending, self.goal_key = True, key
        what = 'safe waypoint' if key[0] == SAFE_WAYPOINT else f'waypoint {key[1] + 1}/{len(self.sw.plan)}'
        self.get_logger().info(f'Nav2 goal: {what} ({target[0]:.1f}, {target[1]:.1f})')
        self.nav.send_goal_async(goal).add_done_callback(partial(self._goal_response, self.generation, key))

    def _goal_response(self, generation, key, future) -> None:
        if generation != self.generation:
            return
        self.goal_pending = False
        handle = future.result()
        if handle is None or not handle.accepted:
            self.get_logger().warning('Nav2 rejected the goal; retrying')
            self.goal_key, self.retry_at = None, self.now() + 3.0
            return
        self.goal_handle = handle
        handle.get_result_async().add_done_callback(partial(self._goal_result, generation, key))

    def _goal_result(self, generation, key, future) -> None:
        if generation != self.generation:
            return
        status = future.result().status
        self.goal_handle, self.goal_key = None, None
        if status == GoalStatus.STATUS_SUCCEEDED:
            if key == (self.sw.objective, self.sw.index):
                self.sw.reached()
                if self.sw.phase == 'ARRIVED':
                    self.get_logger().info(f'arrived ({self.sw.objective})')
        elif status != GoalStatus.STATUS_CANCELED:
            self.get_logger().warning(f'Nav2 goal ended with status {status}; retrying')
            self.retry_at = self.now() + 3.0

    def _cancel_goal(self) -> None:
        if self.goal_handle is not None:
            self.goal_handle.cancel_goal_async()
        self.generation += 1                                    # ignore what the old goal returns
        self.goal_handle, self.goal_pending, self.goal_key = None, False, None

    def _check_safe_path(self) -> None:
        """Distance to the safe waypoint along the path the Nav2 planner finds."""
        if self.path_pending or not self.localised or not self.planner.server_is_ready():
            return
        goal = ComputePathToPose.Goal(use_start=False, planner_id='')
        goal.goal = PoseStamped()
        goal.goal.header.frame_id = 'map'
        goal.goal.pose.position.x, goal.goal.pose.position.y = self.sw.safe
        goal.goal.pose.orientation.w = 1.0
        self.path_pending = True
        self.planner.send_goal_async(goal).add_done_callback(self._path_response)

    def _path_response(self, future) -> None:
        handle = future.result()
        if handle is None or not handle.accepted:
            self.path_pending = False
            return
        handle.get_result_async().add_done_callback(self._path_result)

    def _path_result(self, future) -> None:
        self.path_pending = False
        res = future.result()
        poses = res.result.path.poses if res.status == GoalStatus.STATUS_SUCCEEDED else []
        if len(poses) >= 2:
            pts = [(q.pose.position.x, q.pose.position.y) for q in poses]
            self.safe_path_m = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))

    # ---------------------------------------------------------------------------- scenarios
    def _start_scenario(self, scenario_id: str) -> str:
        try:
            from sas_myrobot_mockups.scenarios import SCENARIOS
        except ImportError as e:                                # pragma: no cover
            return f'scenarios not available: {e}'
        scenario = SCENARIOS.get(scenario_id)
        if scenario is None:
            return f'unknown scenario {scenario_id}; known: {", ".join(SCENARIOS)}'
        self._cancel_goal()
        self.sw.reset()
        if self.localised and self.nav.server_is_ready():
            self.sw.start()
        self.events = sorted(e for e in scenario.events if e[1] in FAULTS or e[1].startswith(CLEAR))
        self.scenario_t0 = self.now()
        return f'scenario {scenario_id}: {scenario.title} (events {self.events})'

    def _select(self, req, res):
        res.message = self._start_scenario(req.scenario_id)
        res.success = res.message.startswith('scenario ')
        self.get_logger().info(res.message)
        return res

    def _inject(self, req, res):
        fid = req.fault_id
        known = fid in FAULTS or (fid.startswith(CLEAR) and fid[len(CLEAR):] in FAULTS)
        res.success = known and self.sw.inject(fid)
        if res.success:
            res.message = 'removed' if fid.startswith(CLEAR) else 'injected'
        elif known:
            res.message = 'not active, nothing to remove'
        else:
            res.message = f'unknown fault; known: {", ".join(FAULTS)}, and clear:<fault> to remove one'
        self.get_logger().info(f'[fault] {fid}: {res.message}')
        return res

    # ----------------------------------------------------------------------------- services
    def _reconfigure(self, stack, req, res):
        res.success = self.sw.reconfigure(stack, req.function, req.design, req.level_stamp, self.now(),
                                          req.decision_id)
        res.message = f'{stack} Nav2 {req.function} -> {req.design}' if res.success else 'refused at the boundary'
        if res.success and stack == 'active':
            res.message += f' (Nav2 now reads the {self.sw.scan_source()} scan on /scan)'
        self.get_logger().info(f'[Nav2 {stack}] {res.message} (stamp L{req.level_stamp})')
        return res

    def _switch(self, req, res):
        res.success = self.sw.switch(req.node, req.power_on, req.power_cycle, req.level_stamp, self.now(),
                                     req.decision_id)
        res.message = f'{req.node} {"power-cycled" if req.power_cycle else ("on" if req.power_on else "off")}' \
            if res.success else 'refused (unknown node or stamped below L4)'
        self.get_logger().info(f'[PDU] {res.message}')
        return res

    def _command(self, req, res):
        res.success = self.sw.command(req.kind, req.argument, req.level_stamp, self.now(), req.decision_id)
        res.message = f'goal {req.argument}' if res.success else 'refused (stamped below L5 or unknown objective)'
        self.get_logger().info(f'[mission] {res.message}')
        return res


def main(args=None) -> int:
    rclpy.init(args=args)
    node = RobotNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:                                   # a timer that fires during Ctrl-C
        if rclpy.ok():
            raise
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
