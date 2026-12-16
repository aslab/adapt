# ASLab-UPM - A3Sys v3 - MyRobot example: ROS 2 integration of core, adapter and mockup (BSD-3-Clause)
"""Launches myrobot_m: the application and its ROS adapter are loaded by the generic core node,
the LiDAR scan is read on /lidar/scan, and the camera substitution reaches the mockup through
the effector service named in the deployment configuration (/nav2/a3sys_reconfigure)."""
import os
import shutil
import signal
import subprocess
import time

import pytest

rclpy = pytest.importorskip('rclpy')
pytest.importorskip('a3sys_interfaces.msg')
if shutil.which('ros2') is None:
    pytest.skip('ros2 CLI not available', allow_module_level=True)

from a3sys_interfaces.msg import AuthorityState, DecisionRecord  # noqa: E402
from a3sys_interfaces.srv import InjectFault, SetLevel  # noqa: E402
from std_msgs.msg import Empty  # noqa: E402

DOMAIN = '74'    # not the domain of the A-1 integration test, which may run at the same time


@pytest.fixture(scope='module')
def system():
    env = dict(os.environ, ROS_DOMAIN_ID=DOMAIN, ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST')
    proc = subprocess.Popen(['ros2', 'launch', 'a3sys_myrobot_mockups', 'myrobot_m.launch.py', 'console:=false'],
                            env=env, start_new_session=True)
    os.environ['ROS_DOMAIN_ID'] = DOMAIN
    os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'
    rclpy.init()
    node = rclpy.create_node('a3sys_myrobot_integration_test')
    yield node
    node.destroy_node()
    rclpy.shutdown()
    os.killpg(proc.pid, signal.SIGINT)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)


def wait_for(node, predicate, timeout):
    end = time.time() + timeout
    while time.time() < end:
        rclpy.spin_once(node, timeout_sec=0.1)
        if predicate():
            return True
    return False


def test_lidar_loss_substituted_through_the_ros_interfaces(system):
    node = system
    states, decisions = [], []
    node.create_subscription(AuthorityState, '/a3sys/authority', states.append, 10)
    node.create_subscription(DecisionRecord, '/a3sys/console/decisions', decisions.append, 10)
    heartbeat = node.create_publisher(Empty, '/a3sys/console/heartbeat', 10)
    assert wait_for(node, lambda: len(states) > 3, 40), 'no authority state'
    level = node.create_client(SetLevel, '/a3sys/set_level')
    fault = node.create_client(InjectFault, '/a3sys_m/inject_fault')
    assert level.wait_for_service(timeout_sec=20) and fault.wait_for_service(timeout_sec=20)
    fut = level.call_async(SetLevel.Request(target_level=5, source=0, confirmed=True, reason='test'))
    assert wait_for(node, fut.done, 10) and fut.result().accepted, fut.result().message
    heartbeat.publish(Empty())
    assert wait_for(node, lambda: states[-1].level == 5, 10)
    fut = fault.call_async(InjectFault.Request(fault_id='lidar_zeros'))
    assert wait_for(node, fut.done, 10) and fut.result().success

    def substituted():
        heartbeat.publish(Empty())
        return any(d.adaptation_id == 'use_camera_scan' and d.state == 'EXECUTED' for d in decisions)
    assert wait_for(node, substituted, 40), [(d.adaptation_id, d.state) for d in decisions]
