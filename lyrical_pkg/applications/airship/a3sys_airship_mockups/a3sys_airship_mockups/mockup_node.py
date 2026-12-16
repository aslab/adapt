# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - mockup suite of A3Sys-M, A-1 application (ROS 2 node a3sys_airship_mockups)
# Baseline: A3Sys OpsCon v3.0 (5.4 A3Sys-M; DP-03; CO-10) / SysML A3SysArchitecture::Mockups
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Mockups of the AIRSHIP systems with the interfaces A3Sys uses, plus scenario runner and
fault injector (A3Sys-M only).

Publishes  /diagnostics, /a3sys/in/{fcs_telemetry,power,environment,mission,craft_state,stack_configuration,
           host_status}
Serves     /stack/{active,shadow}/a3sys_reconfigure, /stack/{active,shadow}/a3sys_migrate (C-22, S18),
           /aig/switch_load, /fms/command_path,
           /a3sys_m/select_scenario, /a3sys_m/inject_fault
Mock GCS   subscribes /gcs/a3sys/{summary,advisory}; may publish /a3sys/lower_request
"""
import json
import sys

import rclpy
from a3sys_airship_interfaces.msg import CraftState, EnvironmentState, FcsTelemetry, PowerMonitor
from a3sys_interfaces.msg import (A3SysSummary, Advisory, HostStatus, LevelChange, MissionState,
                                  StackConfiguration)
from a3sys_interfaces.srv import (CommandPath, InjectFault, MigrateNodes, Reconfigure, SelectScenario,
                                  SwitchLoad)
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from rclpy.node import Node

from .scenarios import SCENARIOS
from .sim import CLEAR, FAULTS, MockupWorld


class MockupSuite(Node):
    def __init__(self):
        super().__init__('a3sys_airship_mockups')
        self.declare_parameter('scenario', '')
        self.declare_parameter('seed', 0)
        self.declare_parameter('step_s', 0.1)
        self.world = MockupWorld(seed=int(self.get_parameter('seed').value))
        self.events = []
        self.t0 = self.now()
        self.pub_diag = self.create_publisher(DiagnosticArray, '/diagnostics', 10)
        self.pub_fcs = self.create_publisher(FcsTelemetry, '/a3sys/in/fcs_telemetry', 10)
        self.pub_power = self.create_publisher(PowerMonitor, '/a3sys/in/power', 10)
        self.pub_env = self.create_publisher(EnvironmentState, '/a3sys/in/environment', 10)
        self.pub_mission = self.create_publisher(MissionState, '/a3sys/in/mission', 10)
        self.pub_craft = self.create_publisher(CraftState, '/a3sys/in/craft_state', 10)
        self.pub_stack = self.create_publisher(StackConfiguration, '/a3sys/in/stack_configuration', 10)
        self.pub_lower = self.create_publisher(LevelChange, '/a3sys/lower_request', 10)
        self.pub_host = self.create_publisher(HostStatus, '/a3sys/in/host_status', 10)
        self.create_service(Reconfigure, '/stack/active/a3sys_reconfigure', lambda q, r: self._reconfigure('active', q, r))
        self.create_service(Reconfigure, '/stack/shadow/a3sys_reconfigure', lambda q, r: self._reconfigure('shadow', q, r))
        self.create_service(MigrateNodes, '/stack/active/a3sys_migrate', lambda q, r: self._migrate('active', q, r))
        self.create_service(MigrateNodes, '/stack/shadow/a3sys_migrate', lambda q, r: self._migrate('shadow', q, r))
        self.create_service(SwitchLoad, '/aig/switch_load', self._switch)
        self.create_service(CommandPath, '/fms/command_path', self._command)
        self.create_service(SelectScenario, '/a3sys_m/select_scenario', self._select)
        self.create_service(InjectFault, '/a3sys_m/inject_fault', self._inject)
        self.a3sys_fault = self.create_client(InjectFault, '/a3sys/inject_fault')
        self.create_subscription(A3SysSummary, '/gcs/a3sys/summary',
                                 lambda m: self.world.receive_summary({'text': m.text, 'level_stamp': m.level_stamp}), 10)
        self.create_subscription(Advisory, '/gcs/a3sys/advisory',
                                 lambda m: self.world.receive_advisory({'text': m.text, 'level_stamp': m.level_stamp}), 10)
        step = float(self.get_parameter('step_s').value)
        self.create_timer(step, lambda: self._step(step))
        self.create_timer(0.2, self._publish)
        scenario = self.get_parameter('scenario').value
        if scenario:
            self._start_scenario(scenario, int(self.get_parameter('seed').value))
        self.get_logger().info('A3Sys-M mockups running (no network, hardware or simulator needed)')

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    # ------------------------------------------------------------------------- scenarios
    def _start_scenario(self, scenario_id: str, seed: int) -> str:
        scenario = SCENARIOS.get(scenario_id)
        if scenario is None:
            return f'unknown scenario {scenario_id}; known: {", ".join(SCENARIOS)}'
        self.world = MockupWorld(seed=seed, **scenario.world)
        self.t0 = self.now()
        self.events = sorted(scenario.events)
        self.get_logger().info(f'scenario {scenario_id} ({scenario.title}) seed {seed}')
        return f'{scenario_id}: {scenario.title}'

    def _select(self, req, res):
        res.message = self._start_scenario(req.scenario_id, req.seed)
        res.success = req.scenario_id in SCENARIOS
        return res

    def _apply(self, action: str) -> str:
        if action.startswith('a3sys:'):
            if self.a3sys_fault.service_is_ready():
                self.a3sys_fault.call_async(InjectFault.Request(fault_id=action.split(':', 1)[1]))
                return 'forwarded to A3Sys'
            return 'A3Sys fault-injection service not available'
        if action.startswith('lower:'):
            _, _, target = action.split(':')
            self.pub_lower.publish(LevelChange(target_level=int(target), source=LevelChange.SOURCE_GCS,
                                               reason='mock GCS (C2O) lower request'))
            return 'lower requested by the mock GCS'
        if action in FAULTS:
            return 'injected' if self.world.inject(action) else 'not injected'
        if action.startswith(CLEAR) and action[len(CLEAR):] in FAULTS:
            return 'removed' if self.world.inject(action) else 'not removed: the fault is not active'
        return f'action {action} is performed by the console'

    def _inject(self, req, res):
        res.message = self._apply(req.fault_id)
        res.success = not res.message.startswith(('not', 'A3Sys fault-injection service not', 'action'))
        return res

    # ---------------------------------------------------------------------------- world
    def _step(self, dt: float) -> None:
        self.world.step(dt)
        elapsed = self.now() - self.t0
        while self.events and self.events[0][0] <= elapsed:
            _, action = self.events.pop(0)
            self.get_logger().info(f'event {action}: {self._apply(action)}')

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
        f = self.world.fcs_telemetry()
        self.pub_fcs.publish(FcsTelemetry(stamp=stamp, mode=f['mode'], rc_connected=f['rc_connected'],
                                          rssi_percent=f['rssi_percent'], rtt_ms=f['rtt_ms'],
                                          battery_soc=f['battery_soc'], failsafe=f['failsafe']))
        p = self.world.power_monitor()
        self.pub_power.publish(PowerMonitor(stamp=stamp, nodes=p['nodes'], powered=p['powered'],
                                            current_a=p['current_a'], fuse_ok=p['fuse_ok'],
                                            bus_voltage=p['bus_voltage'], state_of_charge=p['state_of_charge'],
                                            battery_capacity_wh=p['battery_capacity_wh'],
                                            battery_temperature_c=p['battery_temperature_c']))
        e = self.world.environment()
        self.pub_env.publish(EnvironmentState(stamp=stamp, wave_height_m=e['wave_height_m'],
                                              wave_height_forecast_destination_m=e['wave_height_forecast_destination_m'],
                                              wind_speed_mps=e['wind_speed_mps'], visibility_m=e['visibility_m'],
                                              gnss_hdop=e['gnss_hdop'], gnss_satellites=int(e['gnss_satellites']),
                                              gnss_rtk_fixed=bool(e['gnss_rtk_fixed']),
                                              tracked_targets=int(e['tracked_targets'])))
        m = self.world.mission()
        self.pub_craft.publish(CraftState(stamp=stamp, distance_to_destination_m=m['distance_to_destination_m'],
                                          distance_from_launch_m=m['distance_from_launch_m'],
                                          distance_to_last_link_m=m['distance_to_last_link_m'],
                                          speed_mps=m['speed_mps'], cruise_speed_mps=m['cruise_speed_mps'],
                                          mass_kg=m['mass_kg'], thrust_available_n=m['thrust_available_n']))
        self.pub_mission.publish(MissionState(stamp=stamp, objective=m['objective'], phase=m['phase']))
        for h in self.world.host_status():
            self.pub_host.publish(HostStatus(stamp=stamp, host=h['host'], ok=bool(h['ok']), nodes=list(h['nodes']),
                                             metric_names=[f'{h["host"]}_cpu_load'],
                                             metric_values=[float(h['cpu_load'])]))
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
        res.message = f'{stack} stack {req.function} -> {req.design or params}' if res.success else 'refused at the boundary'
        self.get_logger().info(f'[{stack} stack] {res.message} (stamp L{req.level_stamp})')
        return res

    def _migrate(self, stack, req, res):
        res.success = self.world.migrate(stack, list(req.nodes), req.host, req.level_stamp, req.decision_id)
        res.message = f'{stack} stack nodes {", ".join(req.nodes)} -> {req.host}' if res.success \
            else 'refused (host down or unknown, or stamped below the level of the stack)'
        self.get_logger().info(f'[{stack} stack] {res.message} (stamp L{req.level_stamp})')
        return res

    def _switch(self, req, res):
        res.success = self.world.switch(req.node, req.power_on, req.power_cycle, req.level_stamp, req.decision_id)
        res.message = f'{req.node} {"power-cycled" if req.power_cycle else ("on" if req.power_on else "off")}' \
            if res.success else 'refused (flight critical, unknown or stamped below L4)'
        self.get_logger().info(f'[AiG] {res.message}')
        return res

    def _command(self, req, res):
        res.success = self.world.command(req.kind, req.argument, req.level_stamp, req.decision_id)
        res.message = f'command {req.kind} {req.argument}' if res.success else 'refused (stamped below L5)'
        self.get_logger().info(f'[FMS command path] {res.message}')
        return res


def main(args=None) -> int:
    rclpy.init(args=args)
    node = MockupSuite()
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
