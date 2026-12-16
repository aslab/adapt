# ASLab-UPM - A3Sys v3 - MyRobot in Gazebo: ROS 2 integration of A3Sys and the robot software
# (BSD-3-Clause)
"""Runs the A3Sys core (myrobot_m) and the robot software node against a stand-in for Gazebo
and Nav2 in this process: the simulated sensors publish, the Nav2 actions succeed at once and
TF says where the robot is. Checks the whole chain of the LiDAR loss (power cycle, then the
camera scan on /scan) and of the operator link loss (Nav2 sent to the safe waypoint).

Skipped where ROS 2, a3sys_interfaces or nav2_msgs is missing (the A3Sys image has no Nav2)."""
import os
import shutil
import signal
import subprocess
import threading
import time

import pytest

rclpy = pytest.importorskip('rclpy')
pytest.importorskip('a3sys_interfaces.msg')
pytest.importorskip('nav2_msgs.action')
pytest.importorskip('tf2_ros')
if shutil.which('ros2') is None:
    pytest.skip('ros2 CLI not available', allow_module_level=True)

from a3sys_interfaces.msg import AuthorityState, DecisionRecord, MissionState  # noqa: E402
from a3sys_interfaces.srv import InjectFault, SetLevel  # noqa: E402
from diagnostic_msgs.msg import DiagnosticArray  # noqa: E402
from geometry_msgs.msg import PoseWithCovarianceStamped, TransformStamped  # noqa: E402
from nav2_msgs.action import ComputePathToPose, NavigateToPose  # noqa: E402
from nav_msgs.msg import Odometry  # noqa: E402
from rclpy.action import ActionServer  # noqa: E402
from rclpy.callback_groups import ReentrantCallbackGroup  # noqa: E402
from rclpy.executors import MultiThreadedExecutor  # noqa: E402
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data  # noqa: E402
from sensor_msgs.msg import CameraInfo, LaserScan  # noqa: E402
from std_msgs.msg import Empty  # noqa: E402
from tf2_ros import TransformBroadcaster  # noqa: E402

DOMAIN = '76'
HERE = os.path.dirname(os.path.abspath(__file__))
MISSION = os.path.join(os.path.dirname(HERE), 'config', 'mission.yaml')


class FakeSimulation:
    """Gazebo and Nav2 as the robot software sees them."""

    def __init__(self, node):
        self.node = node
        self.goals = []
        self.x = 6.0
        self.lidar = node.create_publisher(LaserScan, '/lidar/raw', qos_profile_sensor_data)
        self.camera_scan = node.create_publisher(LaserScan, '/camera/scan', qos_profile_sensor_data)
        self.camera_info = node.create_publisher(CameraInfo, '/camera/camera_info', qos_profile_sensor_data)
        self.odom = node.create_publisher(Odometry, '/odom', 10)
        amcl_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                              durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.amcl = node.create_publisher(PoseWithCovarianceStamped, '/amcl_pose', amcl_qos)
        self.tf = TransformBroadcaster(node)
        group = ReentrantCallbackGroup()
        ActionServer(node, NavigateToPose, 'navigate_to_pose', self._navigate, callback_group=group)
        ActionServer(node, ComputePathToPose, 'compute_path_to_pose', self._plan, callback_group=group)
        node.create_timer(0.1, self._tick)

    def _navigate(self, handle):
        p = handle.request.pose.pose.position
        self.goals.append((round(p.x, 1), round(p.y, 1)))
        time.sleep(2.0)
        handle.succeed()
        return NavigateToPose.Result()

    def _plan(self, handle):
        handle.succeed()
        res = ComputePathToPose.Result()
        for x, y in ((self.x, 2.0), (-2.0, 2.0), (-2.0, 10.0)):
            pose = handle.request.goal.__class__()
            pose.pose.position.x, pose.pose.position.y = x, y
            res.path.poses.append(pose)
        return res

    def _tick(self):
        stamp = self.node.get_clock().now().to_msg()
        self.x += 0.04
        scan = LaserScan(range_min=0.1, range_max=30.0, angle_min=-1.5708, angle_max=1.5708,
                         angle_increment=0.01745, ranges=[4.0] * 181)
        scan.header.stamp, scan.header.frame_id = stamp, 'laser'
        self.lidar.publish(scan)
        cam = LaserScan(range_min=0.35, range_max=8.0, ranges=[3.0] * 175)
        cam.header.stamp, cam.header.frame_id = stamp, 'base_link'
        self.camera_scan.publish(cam)
        self.camera_info.publish(CameraInfo())
        odom = Odometry()
        odom.header.stamp = stamp
        odom.pose.pose.position.x = self.x - 6.0
        odom.twist.twist.linear.x = 0.4
        self.odom.publish(odom)
        amcl = PoseWithCovarianceStamped()
        amcl.pose.covariance[0] = amcl.pose.covariance[7] = 0.01
        self.amcl.publish(amcl)
        t = TransformStamped()
        t.header.stamp, t.header.frame_id, t.child_frame_id = stamp, 'map', 'base_footprint'
        t.transform.translation.x, t.transform.translation.y = self.x, 2.0
        t.transform.rotation.w = 1.0
        self.tf.sendTransform(t)


@pytest.fixture(scope='module')
def system():
    env = dict(os.environ, ROS_DOMAIN_ID=DOMAIN, ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST')
    procs = [subprocess.Popen(cmd, env=env, start_new_session=True) for cmd in (
        ['ros2', 'run', 'a3sys', 'a3sys_core', '--ros-args', '-p', 'config_package:=a3sys_myrobot',
         '-p', 'deployment:=myrobot_m'],
        ['ros2', 'run', 'a3sys_myrobot_gazebo', 'a3sys_myrobot_robot', '--ros-args', '--params-file', MISSION,
         '-p', 'laps:=10'])]
    os.environ['ROS_DOMAIN_ID'] = DOMAIN
    os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'
    rclpy.init()
    sim_node = rclpy.create_node('fake_gazebo_and_nav2')
    sim = FakeSimulation(sim_node)
    test_node = rclpy.create_node('a3sys_myrobot_gazebo_integration_test')
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(sim_node)
    executor.add_node(test_node)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    yield test_node, sim
    executor.shutdown()
    rclpy.shutdown()
    for proc in procs:
        os.killpg(proc.pid, signal.SIGINT)
    for proc in procs:
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)


def wait_for(predicate, timeout, step=0.2, each=None):
    end = time.time() + timeout
    while time.time() < end:
        if each:
            each()
        if predicate():
            return True
        time.sleep(step)
    return False


def call(client, request, timeout=10):
    assert client.wait_for_service(timeout_sec=20), client.srv_name
    fut = client.call_async(request)
    assert wait_for(fut.done, timeout)
    return fut.result()


def test_robot_software_with_a3sys(system):
    node, sim = system
    states, decisions, missions, diags, scans = [], [], [], [], []
    node.create_subscription(AuthorityState, '/a3sys/authority', states.append, 10)
    node.create_subscription(DecisionRecord, '/a3sys/console/decisions', decisions.append, 10)
    node.create_subscription(MissionState, '/a3sys/in/mission', missions.append, 10)
    node.create_subscription(DiagnosticArray, '/diagnostics', diags.append, 10)
    node.create_subscription(LaserScan, '/scan', scans.append, qos_profile_sensor_data)
    heartbeat = node.create_publisher(Empty, '/a3sys/console/heartbeat', 10)
    beat = lambda: heartbeat.publish(Empty())                         # noqa: E731

    # The patrol starts once Nav2 is up and the robot is localised
    assert wait_for(lambda: missions and missions[-1].phase == 'NAVIGATING', 30), missions[-1:]
    assert wait_for(lambda: len(sim.goals) >= 2, 20), sim.goals
    assert sim.goals[0] == (17.0, 2.0)
    names = {s.name for s in diags[-1].status}
    assert names == {'camera', 'pointcloud_to_laserscan', 'amcl', 'nav2', 'base', 'operator_link'}, names
    assert wait_for(lambda: scans and scans[-1].header.frame_id == 'laser', 10)     # Nav2 reads the LiDAR

    # L5, then the LiDAR publishes zeros: power cycle, then the camera scan on /scan
    assert wait_for(lambda: len(states) > 3, 30), 'no authority state'
    res = call(node.create_client(SetLevel, '/a3sys/set_level'),
               SetLevel.Request(target_level=5, source=0, confirmed=True, reason='test'))
    assert res.accepted, res.message
    assert wait_for(lambda: states[-1].level == 5, 10, each=beat)

    def executed(adaptation):
        return any(d.adaptation_id == adaptation and d.state == 'EXECUTED' for d in decisions)
    wait_for(lambda: False, 4, each=beat)                     # at L5 for a while: nothing to do
    assert not decisions, [(d.adaptation_id, d.state) for d in decisions]
    inject = node.create_client(InjectFault, '/a3sys_m/inject_fault')
    assert call(inject, InjectFault.Request(fault_id='lidar_zeros')).success
    assert wait_for(lambda: executed('power_cycle_lidar'), 30, each=beat), \
        [(d.adaptation_id, d.state) for d in decisions]
    assert wait_for(lambda: executed('use_camera_scan'), 30, each=beat), \
        [(d.adaptation_id, d.state) for d in decisions]
    assert wait_for(lambda: scans[-1].header.frame_id == 'base_link', 10, each=beat)  # the camera scan

    # The operator link is lost: Nav2 is sent to the safe waypoint
    assert call(inject, InjectFault.Request(fault_id='link_loss')).success
    assert wait_for(lambda: executed('go_to_safe_waypoint'), 30, each=beat), \
        [(d.adaptation_id, d.state) for d in decisions]
    assert wait_for(lambda: missions[-1].objective == 'safe_waypoint', 10, each=beat)
    assert wait_for(lambda: (-2.0, 10.0) in sim.goals, 15, each=beat), sim.goals
