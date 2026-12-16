# ===========================================================================================
# ASLab-UPM - A3Sys v3 - FCS bridge of the A-1 application (BSD-3-Clause)
# Baseline: A3Sys OpsCon v3.0 5.3.3 (FCS via ArduPilot ROS 2 interface and MAVROS; SA-06;
#           read only; CO-03) - used in A3Sys-S and A3Sys-C
# ===========================================================================================
"""Read-only bridge from the ArduPilot ROS 2 interface / MAVROS to /a3sys/in/fcs_telemetry.

Subscribes /ap/rc (ardupilot_msgs/Rc), /mavros/timesync_status (mavros_msgs/TimesyncStatus),
/mavros/state (mavros_msgs/State) and /mavros/battery (sensor_msgs/BatteryState). It never
publishes to the FCS. ardupilot_msgs and mavros_msgs are not dependencies of the a3sys_airship package
(A3Sys-M needs neither, CO-10); install them where this bridge runs (A3Sys-S, A3Sys-C).
"""
import sys

import rclpy
from a3sys_airship_interfaces.msg import FcsTelemetry
from rclpy.node import Node


class FcsBridge(Node):
    def __init__(self):
        super().__init__('a3sys_fcs_bridge')
        self.state = {'mode': '', 'rc_connected': False, 'rssi_percent': 0.0, 'rtt_ms': 0.0,
                      'battery_soc': -1.0, 'failsafe': ''}
        self.pub = self.create_publisher(FcsTelemetry, '/a3sys/in/fcs_telemetry', 10)
        missing = []
        try:
            from ardupilot_msgs.msg import Rc
            self.create_subscription(Rc, '/ap/rc', self._on_rc, 10)
        except ImportError:
            missing.append('ardupilot_msgs')
        try:
            from mavros_msgs.msg import State, TimesyncStatus
            self.create_subscription(TimesyncStatus, '/mavros/timesync_status', self._on_timesync, 10)
            self.create_subscription(State, '/mavros/state', self._on_state, 10)
        except ImportError:
            missing.append('mavros_msgs')
        try:
            from sensor_msgs.msg import BatteryState
            self.create_subscription(BatteryState, '/mavros/battery', self._on_battery, 10)
        except ImportError:
            missing.append('sensor_msgs')
        if missing:
            self.get_logger().warning(f'FCS interfaces not installed: {missing}; bridge partially inactive')
        self.create_timer(0.2, self._publish)

    def _on_rc(self, msg) -> None:
        self.state['rc_connected'] = bool(msg.is_connected)
        self.state['rssi_percent'] = float(msg.receiver_rssi)

    def _on_timesync(self, msg) -> None:
        self.state['rtt_ms'] = float(msg.round_trip_time_ms)

    def _on_state(self, msg) -> None:
        self.state['mode'] = msg.mode
        self.state['failsafe'] = '' if msg.connected else 'FCU_DISCONNECTED'

    def _on_battery(self, msg) -> None:
        self.state['battery_soc'] = float(msg.percentage)

    def _publish(self) -> None:
        msg = FcsTelemetry(**self.state)
        msg.stamp = self.get_clock().now().to_msg()
        self.pub.publish(msg)


def main(args=None) -> int:
    rclpy.init(args=args)
    node = FcsBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
