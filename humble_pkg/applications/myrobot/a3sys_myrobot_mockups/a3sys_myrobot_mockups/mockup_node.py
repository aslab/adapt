# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot: mockup node (A3Sys-M)
# Baseline: SysSelf article (Sc1, Sc4, Sc5); A3Sys 09 (worked example)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Mockup of the robot with the interfaces A3Sys uses, plus scenario runner and fault injector.

Publishes  /diagnostics, /lidar/scan (LaserScan), /battery_state (BatteryState),
           /a3sys/in/mission, /a3sys/in/stack_configuration
Serves     /nav2/a3sys_reconfigure, /nav2_shadow/a3sys_reconfigure, /pdu/switch_load,
           /mission/a3sys_command (names of the effectors key of myrobot_m.yaml),
           /a3sys_m/select_scenario, /a3sys_m/inject_fault
"""
import json
import sys

import rclpy
from a3sys_interfaces.msg import MissionState, StackConfiguration
from a3sys_interfaces.srv import CommandPath, InjectFault, Reconfigure, SelectScenario, SwitchLoad
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from rclpy.node import Node
from sensor_msgs.msg import BatteryState, LaserScan

from .scenarios import SCENARIOS
from .sim import CLEAR, FAULTS, RobotWorld


class RobotMockup(Node):
    def __init__(self):
        super().__init__('a3sys_myrobot_mockups')
        self.declare_parameter('scenario', '')
        self.declare_parameter('seed', 0)
        self.declare_parameter('step_s', 0.1)
        self.world = RobotWorld(seed=int(self.get_parameter('seed').value))
        self.events = []
        self.t0 = self.now()
        self.pub_diag = self.create_publisher(DiagnosticArray, '/diagnostics', 10)
        self.pub_scan = self.create_publisher(LaserScan, '/lidar/scan', 10)
        self.pub_battery = self.create_publisher(BatteryState, '/battery_state', 10)
        self.pub_mission = self.create_publisher(MissionState, '/a3sys/in/mission', 10)
        self.pub_stack = self.create_publisher(StackConfiguration, '/a3sys/in/stack_configuration', 10)
        self.create_service(Reconfigure, '/nav2/a3sys_reconfigure', lambda q, r: self._reconfigure('active', q, r))
        self.create_service(Reconfigure, '/nav2_shadow/a3sys_reconfigure', lambda q, r: self._reconfigure('shadow', q, r))
        self.create_service(SwitchLoad, '/pdu/switch_load', self._switch)
        self.create_service(CommandPath, '/mission/a3sys_command', self._command)
        self.create_service(SelectScenario, '/a3sys_m/select_scenario', self._select)
        self.create_service(InjectFault, '/a3sys_m/inject_fault', self._inject)
        step = float(self.get_parameter('step_s').value)
        self.create_timer(step, lambda: self._step(step))
        self.create_timer(0.2, self._publish)
        scenario = self.get_parameter('scenario').value
        if scenario:
            self._start_scenario(scenario, int(self.get_parameter('seed').value))
        self.get_logger().info('MyRobot mockup running')

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    # ------------------------------------------------------------------------- scenarios
    def _start_scenario(self, scenario_id: str, seed: int) -> str:
        scenario = SCENARIOS.get(scenario_id)
        if scenario is None:
            return f'unknown scenario {scenario_id}; known: {", ".join(SCENARIOS)}'
        self.world = RobotWorld(seed=seed, **scenario.world)
        self.t0 = self.now()
        self.events = sorted(e for e in scenario.events if e[1] in FAULTS)
        self.get_logger().info(f'scenario {scenario_id} ({scenario.title}) seed {seed}')
        return f'{scenario_id}: {scenario.title}'

    def _select(self, req, res):
        res.message = self._start_scenario(req.scenario_id, req.seed)
        res.success = req.scenario_id in SCENARIOS
        return res

    def _inject(self, req, res):
        known = req.fault_id in FAULTS or (req.fault_id.startswith(CLEAR) and req.fault_id[len(CLEAR):] in FAULTS)
        res.success = known and self.world.inject(req.fault_id)
        if res.success:
            res.message = 'removed' if req.fault_id.startswith(CLEAR) else 'injected'
        elif known:
            res.message = 'not active, nothing to remove'
        else:
            res.message = f'unknown fault; known: {", ".join(FAULTS)}, and clear:<fault> to remove one'
        return res

    # ---------------------------------------------------------------------------- world
    def _step(self, dt: float) -> None:
        self.world.step(dt)
        elapsed = self.now() - self.t0
        while self.events and self.events[0][0] <= elapsed:
            _, fault = self.events.pop(0)
            self.world.inject(fault)
            self.get_logger().info(f'event {fault}')

    def _publish(self) -> None:
        stamp = self.get_clock().now().to_msg()
        diag = DiagnosticArray()
        diag.header.stamp = stamp
        for d in self.world.diagnostics():
            status = DiagnosticStatus(name=d['name'], hardware_id=d['hardware_id'], message='mock')
            status.level = bytes([d['level']]) if isinstance(DiagnosticStatus().level, bytes) else d['level']
            status.values = [KeyValue(key=k, value=v) for k, v in d['values'].items()]
            diag.status.append(status)
        self.pub_diag.publish(diag)
        scan = self.world.lidar_scan()
        msg = LaserScan(range_min=scan['range_min'], range_max=scan['range_max'], ranges=scan['ranges'])
        msg.header.stamp = stamp
        msg.header.frame_id = 'laser'
        self.pub_scan.publish(msg)
        battery = BatteryState(percentage=float(self.world.battery()))
        battery.header.stamp = stamp
        self.pub_battery.publish(battery)
        m = self.world.mission()
        self.pub_mission.publish(MissionState(stamp=stamp, objective=m['objective'], phase=m['phase']))
        for stack in ('active', 'shadow'):
            cfg = self.world.stack_configuration(stack)
            self.pub_stack.publish(StackConfiguration(
                stack=stack, has_control_authority=cfg['has_control_authority'],
                functions=list(cfg['designs'].keys()), designs=list(cfg['designs'].values()),
                params_json=json.dumps(cfg['params'])))

    # ------------------------------------------------------------------------- services
    def _reconfigure(self, stack, req, res):
        params = json.loads(req.params_json) if req.params_json else {}
        res.success = self.world.reconfigure(stack, req.function, req.design, params, req.level_stamp, req.decision_id)
        res.message = f'{stack} Nav2 {req.function} -> {req.design}' if res.success else 'refused at the boundary'
        self.get_logger().info(f'[Nav2 {stack}] {res.message} (stamp L{req.level_stamp})')
        return res

    def _switch(self, req, res):
        res.success = self.world.switch(req.node, req.power_on, req.power_cycle, req.level_stamp, req.decision_id)
        res.message = f'{req.node} {"power-cycled" if req.power_cycle else ("on" if req.power_on else "off")}' \
            if res.success else 'refused (unknown node or stamped below L4)'
        self.get_logger().info(f'[PDU] {res.message}')
        return res

    def _command(self, req, res):
        res.success = self.world.command(req.kind, req.argument, req.level_stamp, req.decision_id)
        res.message = f'goal {req.argument}' if res.success else 'refused (stamped below L5)'
        self.get_logger().info(f'[mission] {res.message}')
        return res


def main(args=None) -> int:
    rclpy.init(args=args)
    node = RobotMockup()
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
