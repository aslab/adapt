# ASLab-UPM - A3Sys v3 - ROS 2 integration of A3Sys-M: core, effect-point nodes and mockups (S14)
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

from a3sys_interfaces.msg import AuthorityState  # noqa: E402
from a3sys_interfaces.srv import SetLevel  # noqa: E402
from std_msgs.msg import Empty  # noqa: E402


@pytest.fixture(scope='module')
def system():
    env = dict(os.environ, ROS_DOMAIN_ID='73', ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST')
    proc = subprocess.Popen(['ros2', 'launch', 'a3sys_airship_mockups', 'a3sys_m.launch.py', 'console:=false',
                             'scenario:=S8'], env=env, start_new_session=True)
    os.environ['ROS_DOMAIN_ID'] = '73'
    os.environ['ROS_AUTOMATIC_DISCOVERY_RANGE'] = 'LOCALHOST'
    rclpy.init()
    node = rclpy.create_node('a3sys_integration_test')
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


def test_authority_published_and_raise_from_console(system):
    node = system
    states = []
    node.create_subscription(AuthorityState, '/a3sys/authority', states.append, 10)
    heartbeat = node.create_publisher(Empty, '/a3sys/console/heartbeat', 10)
    assert wait_for(node, lambda: len(states) > 3, 40), 'no authority state'
    assert states[-1].deployment == 'DEPLOY_M' and states[-1].level == 1
    client = node.create_client(SetLevel, '/a3sys/set_level')
    assert client.wait_for_service(timeout_sec=20)
    # a raise from the GCS is refused (P-9)
    fut = client.call_async(SetLevel.Request(target_level=3, source=1, confirmed=True, reason='test'))
    assert wait_for(node, fut.done, 10) and not fut.result().accepted
    fut = client.call_async(SetLevel.Request(target_level=3, source=0, confirmed=True, reason='test'))
    assert wait_for(node, fut.done, 10) and fut.result().accepted, fut.result().message
    heartbeat.publish(Empty())
    assert wait_for(node, lambda: states[-1].level == 3, 10)
    fut = client.call_async(SetLevel.Request(target_level=1, source=1, confirmed=False, reason='GCS lower'))
    assert wait_for(node, fut.done, 10) and fut.result().accepted
    assert wait_for(node, lambda: states[-1].level == 1, 10)
