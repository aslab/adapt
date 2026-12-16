# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - mockups of A3Sys-M (A-1 application)
# Baseline: A3Sys OpsCon v3.0 (5.4 A3Sys-M; Table 6; DP-03, DP-10; CO-10; C-22; S17, S18)
#           SysML A3SysArchitecture::Mockups::MockupSuite, MockHost, MockFcs
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Mockup world of A3Sys-M: the AIRSHIP systems A3Sys talks to, with scripted behaviour.

Simplified kinematic and energy model of the craft (no flight-dynamics fidelity), sensors and
autonomy-stack diagnostics, AiG network and battery, FCS with failsafes, active and shadow
autonomy stacks, GCS link and environment products, and two companion computers (primary and
secondary, DP-10) that host the FMS nodes. It offers the same interfaces A3Sys uses (the ROS
node in mockup_node.py exposes them as topics and services). Fault injection by id.
"""
import json
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

COMPONENTS = ['laser_altimeter', 'lidar_ls180s2', 'radar_ars548', 'eo_cam_left', 'eo_cam_right', 'ir_cam',
              'gnss_simplertk3b', 'imu_guide730', 'air_data', 'ais_daisy', 'ekf_localisation_node',
              'local_planner_node', 'fusion_tracker_node', 'fcs_sensor_set', 'propulsion',
              'fcs_barometer', 'fcs_imu']
AIG_NODES = {'laser_altimeter': 'aig_node_altimeter', 'lidar_ls180s2': 'aig_node_lidar',
             'radar_ars548': 'aig_node_radar', 'eo_cam_left': 'aig_node_cameras',
             'eo_cam_right': 'aig_node_cameras', 'ir_cam': 'aig_node_ir',
             'primary_computer': 'aig_node_fms_primary', 'secondary_computer': 'aig_node_fms_secondary'}
HOSTS = ('primary_computer', 'secondary_computer')
HOSTED_NODES = ('ekf_localisation_node', 'local_planner_node', 'fusion_tracker_node')
# Sensors used by each design of obstacle detection; assembled designs bring their own list.
DETECTION_SENSORS = {'detection_radar_lidar_eo': ('radar_ars548', 'lidar_ls180s2', 'eo_cam_left', 'eo_cam_right'),
                     'detection_radar_ir': ('radar_ars548', 'ir_cam')}
FLIGHT_CRITICAL_NODES = ('propulsion', 'fcs', 'actuators', 'bms', 'aig_node_propulsion', 'aig_node_fcs')
DEFAULT_DESIGNS = {
    'height_above_surface_estimation': 'height_from_laser_altimeter',
    'global_localisation': 'gnss_ekf',
    'obstacle_detection': 'detection_radar_lidar_eo',
    'target_tracking': 'tracker_fusion_ais',
    'sea_surface_modelling': 'sea_surface_lidar_radar',
    'waypoint_guidance': 'local_planner',
    'local_replanning': 'local_planner_replan',
    'communication_with_gcs': 'radio_433_866',
    'energy_supply': 'battery_bus',
    'take_off_thrust': 'electric_pushers_waterjets',
}
FAULTS = ('altimeter_loss', 'altimeter_transient', 'gnss_degradation', 'fog', 'fog_dense',
          'sea_state_rise', 'thrust_shortfall', 'pusher_degraded', 'link_degradation', 'link_loss', 'link_restore',
          'battery_drain', 'battery_critical', 'eo_camera_loss', 'radar_loss', 'lidar_loss',
          'primary_computer_loss', 'primary_computer_transient')
CLEAR = 'clear:'                 # 'clear:<fault>' removes an injected fault (see MockupWorld.clear)
# Faults of a component: active while the component carries that fault (a power cycle ends a transient one).
COMPONENT_FAULTS = {'altimeter_loss': ('laser_altimeter', 'permanent'),
                    'altimeter_transient': ('laser_altimeter', 'transient'),
                    'eo_camera_loss': ('eo_cam_left', 'permanent'),
                    'radar_loss': ('radar_ars548', 'permanent'),
                    'lidar_loss': ('lidar_ls180s2', 'permanent'),
                    'primary_computer_loss': ('primary_computer', 'permanent'),
                    'primary_computer_transient': ('primary_computer', 'transient')}
# One-off events, nothing to remove: the charge lost stays lost; link_restore removes link faults.
ONE_OFF = ('battery_drain', 'battery_critical', 'link_restore')
EXCLUSIVE = (('fog', 'fog_dense'), ('thrust_shortfall', 'pusher_degraded'))


@dataclass
class StackState:
    name: str
    has_control_authority: bool
    designs: Dict[str, str] = field(default_factory=lambda: dict(DEFAULT_DESIGNS))
    params: Dict[str, object] = field(default_factory=dict)
    assemblies: Dict[str, List[str]] = field(default_factory=dict)   # assembled design -> components
    migrations: List[dict] = field(default_factory=list)


@dataclass
class EffectLog:
    reconfigurations: List[dict] = field(default_factory=list)
    switches: List[dict] = field(default_factory=list)
    commands: List[dict] = field(default_factory=list)
    migrations: List[dict] = field(default_factory=list)
    refused: List[dict] = field(default_factory=list)
    advisories: List[dict] = field(default_factory=list)
    summaries: List[dict] = field(default_factory=list)


class MockupWorld:
    def __init__(self, seed: int = 0, route_length_m: float = 10000.0, start_position_m: float = 2000.0,
                 phase: str = 'CRUISE', cruise_speed_mps: float = 15.0, state_of_charge: float = 0.9,
                 capacity_wh: float = 6000.0, mass_kg: float = 91.1, thrust_available_n: float = 500.0):
        self.rng = random.Random(seed)
        self.t = 0.0
        self.route_length = route_length_m
        self.s = start_position_m
        self.phase = phase
        self.objective = 'reach_destination'
        self.cruise_speed = cruise_speed_mps
        self.speed = cruise_speed_mps if phase == 'CRUISE' else 0.0
        self.soc = state_of_charge
        self.capacity = capacity_wh
        self.mass = mass_kg
        self.thrust_available = thrust_available_n
        self.consumption_factor = 1.0
        self.last_link_s = start_position_m
        self.safe_location_s: Optional[float] = None
        self.components = {c: {'healthy': True, 'fault': None} for c in COMPONENTS + list(HOSTS)}
        self.allocation = {n: 'primary_computer' for n in HOSTED_NODES}      # active-stack nodes
        self.aig = {n: True for n in set(AIG_NODES.values())}
        self.link = {'connected': True, 'rssi': 80.0, 'rtt': 60.0, 'lost_since': None}
        self.env = {'wave_height_m': 0.2, 'wave_height_forecast_destination_m': 0.3, 'wind_speed_mps': 4.0,
                    'visibility_m': 8000.0, 'gnss_hdop': 0.9, 'gnss_satellites': 14, 'gnss_rtk_fixed': True,
                    'tracked_targets': 2}
        self.fcs = {'mode': 'AUTO', 'failsafe': ''}
        self.fcs_failsafe_s = 30.0                    # FS_GCS timeout (application model failsafe gcs_link_loss)
        self.battery_failsafe_soc = 0.15              # battery failsafe threshold (failsafe battery_low)
        self.radar_ir_range_m = 350.0
        self.stacks = {'active': StackState('active', True), 'shadow': StackState('shadow', False)}
        self.effects = EffectLog()
        self.world_faults: List[str] = []          # active faults of the environment, link and thrust
        self.nominal = {'env': dict(self.env), 'link': (self.link['rssi'], self.link['rtt']),
                        'thrust': self.thrust_available, 'radar_ir_range_m': self.radar_ir_range_m}

    # --------------------------------------------------------------------------- physics
    def target_position(self) -> Optional[float]:
        if self.objective == 'reach_destination':
            return self.route_length
        if self.objective == 'return_to_launch':
            return 0.0
        if self.objective == 'return_to_last_connected_waypoint':
            return self.last_link_s
        if self.objective == 'land_at_safe_location':
            if self.safe_location_s is None:
                self.safe_location_s = self.s + 400.0
            return self.safe_location_s
        return None   # land_in_place

    def cruise_power(self, speed: float) -> float:
        return 1500.0 + 2.2 * speed ** 3 + 25.0 * self.env['wind_speed_mps'] ** 2

    def step(self, dt: float) -> None:
        self.t += dt
        factor = float(self.stacks['active'].params.get('cruise_speed_factor', 1.0))
        if self.phase == 'CRUISE':
            target = self.target_position()
            if target is None:
                self.phase = 'LANDING'
                self.speed = 0.0
            else:
                self.speed = self.cruise_speed * factor
                direction = 1.0 if target >= self.s else -1.0
                self.s += direction * self.speed * dt
                if (direction > 0 and self.s >= target) or (direction < 0 and self.s <= target):
                    self.s = target
                    self.phase = 'LANDING'
                    self.speed = 0.0
            self.soc -= self.cruise_power(self.speed) * self.consumption_factor * dt / 3600.0 / self.capacity
        elif self.phase == 'LANDING':
            self.speed = 0.0
            self.soc -= 4000.0 * dt / 3600.0 / self.capacity
            self.phase = 'LANDED'
        self.soc = max(self.soc, 0.0)
        if self.link['connected']:
            self.last_link_s = self.s
            self.link['lost_since'] = None
        elif self.link['lost_since'] is None:
            self.link['lost_since'] = self.t
        if not self.link['connected'] and self.t - self.link['lost_since'] >= self.fcs_failsafe_s \
                and self.phase == 'CRUISE' and not self.fcs['failsafe']:
            self.fcs = {'mode': 'RTL', 'failsafe': 'GCS_LINK_LOSS'}   # FCS failsafe, never touched by A3Sys
        if self.soc < self.battery_failsafe_soc and self.phase == 'CRUISE' and not self.fcs['failsafe']:
            self.fcs = {'mode': 'RTL', 'failsafe': 'BATTERY_LOW'}   # the FCS returns; A3Sys only records it

    # ----------------------------------------------------------------------- observations
    def detection_range(self) -> float:
        stack = self.stacks['active']
        design = stack.designs['obstacle_detection']
        sensors = DETECTION_SENSORS.get(design) or tuple(stack.assemblies.get(design, ()))
        if any(s in sensors and not self.component_publishing(s) for s in COMPONENTS):
            return 0.0                                   # a sensor of the pipeline is lost
        if design == 'detection_radar_ir':
            return self.radar_ir_range_m
        if 'radar_ars548' not in sensors:                # assembled without RADAR: optical and LiDAR range
            return min(250.0, self.env['visibility_m'] * 0.05)
        return min(600.0, self.env['visibility_m'] * 0.08)

    def host_up(self, host: str) -> bool:
        node = AIG_NODES.get(host)
        return self.components[host]['healthy'] and (node is None or self.aig.get(node, True))

    def component_publishing(self, comp: str) -> bool:
        node = AIG_NODES.get(comp)
        if comp in self.allocation and not self.host_up(self.allocation[comp]):
            return False                                 # its companion computer is down (S18)
        return self.components[comp]['healthy'] and (node is None or self.aig.get(node, True))

    def host_status(self) -> List[dict]:
        """Companion-computer status and node allocation (HostStatusPort, IF-16)."""
        return [{'host': h, 'ok': self.host_up(h),
                 'nodes': sorted(n for n, a in self.allocation.items() if a == h) if self.host_up(h) else [],
                 'cpu_load': 0.4 + 0.15 * sum(1 for a in self.allocation.values() if a == h)}
                for h in HOSTS]

    def diagnostics(self) -> List[dict]:
        out = []
        for comp in COMPONENTS + list(HOSTS):
            if not self.component_publishing(comp):
                continue
            values = {}
            if comp == 'fusion_tracker_node':
                values['detection_range_m'] = f'{self.detection_range():.1f}'
            if comp == 'gnss_simplertk3b':
                values['hdop'] = f'{self.env["gnss_hdop"]:.2f}'
            level = 0
            if comp == 'gnss_simplertk3b' and self.env['gnss_hdop'] > 2.5:
                level = 1   # WARN: still available, underperforming
            out.append({'name': comp, 'hardware_id': comp, 'level': level, 'values': values})
        return out

    def fcs_telemetry(self) -> dict:
        noise = self.rng.uniform(-2.0, 2.0)
        connected = self.link['connected']
        return {'mode': self.fcs['mode'], 'rc_connected': connected,
                'rssi_percent': max(self.link['rssi'] + noise, 0.0) if connected else 0.0,
                'rtt_ms': max(self.link['rtt'] + 5 * noise, 1.0) if connected else 0.0,
                'battery_soc': self.soc, 'failsafe': self.fcs['failsafe']}

    def power_monitor(self) -> dict:
        nodes = sorted(self.aig)
        return {'nodes': nodes, 'powered': [self.aig[n] for n in nodes], 'fuse_ok': [True] * len(nodes),
                'current_a': [1.2 if self.aig[n] else 0.0 for n in nodes], 'bus_voltage': 48.0,
                'state_of_charge': self.soc, 'battery_capacity_wh': self.capacity, 'battery_temperature_c': 31.0}

    def environment(self) -> dict:
        env = dict(self.env)
        env['gnss_hdop'] = max(env['gnss_hdop'] + self.rng.uniform(-0.05, 0.05), 0.5)
        return env

    def mission(self) -> dict:
        target = self.target_position()
        to_target = abs(target - self.s) if target is not None else 0.0
        return {'objective': self.objective, 'phase': self.phase,
                'distance_to_destination_m': to_target, 'distance_from_launch_m': self.s,
                'distance_to_last_link_m': abs(self.s - self.last_link_s),
                'speed_mps': self.speed, 'cruise_speed_mps': self.cruise_speed * float(
                    self.stacks['active'].params.get('cruise_speed_factor', 1.0)),
                'mass_kg': self.mass, 'thrust_available_n': self.thrust_available}

    # -------------------------------------------------------------- services (effect sinks)
    def reconfigure(self, stack: str, function: str, design: str, params: dict, level_stamp: int,
                    decision_id: str = '') -> bool:
        """Stack lifecycle/configuration adapter; checks the level stamp at the boundary (AU-07)."""
        required = 3 if stack == 'shadow' else 4
        if level_stamp < required:
            self.effects.refused.append({'t': self.t, 'service': f'{stack}/reconfigure', 'stamp': level_stamp})
            return False
        state = self.stacks[stack]
        params = dict(params or {})
        assembly = params.pop('assembly', None)
        if assembly:                                     # a NOT-VERIFIED assembled design (S17)
            state.assemblies[assembly['design']] = list(assembly.get('requires', []))
        if design:
            state.designs[function] = design
        if params:
            state.params.update(params)
        self.effects.reconfigurations.append({'t': self.t, 'stack': stack, 'function': function,
                                              'design': design, 'params': params, 'stamp': level_stamp,
                                              'decision_id': decision_id})
        return True

    def migrate(self, stack: str, nodes: List[str], host: str, level_stamp: int, decision_id: str = '') -> bool:
        """Node start, stop or move to a companion computer (C-22, S18); checks the stamp (AU-07)."""
        required = 3 if stack == 'shadow' else 4
        if level_stamp < required or host not in HOSTS or not self.host_up(host):
            self.effects.refused.append({'t': self.t, 'service': f'{stack}/migrate', 'host': host,
                                         'stamp': level_stamp})
            return False
        if stack == 'active':
            for n in nodes:
                if n in self.allocation:
                    self.allocation[n] = host
        record = {'t': self.t, 'stack': stack, 'nodes': list(nodes), 'host': host, 'stamp': level_stamp,
                  'decision_id': decision_id}
        self.stacks[stack].migrations.append(record)
        self.effects.migrations.append(record)
        return True

    def switch(self, node: str, power_on: bool, power_cycle: bool, level_stamp: int,
               decision_id: str = '') -> bool:
        if node in FLIGHT_CRITICAL_NODES or node not in self.aig or level_stamp < 4:
            self.effects.refused.append({'t': self.t, 'service': 'aig/switch_load', 'node': node,
                                         'stamp': level_stamp})
            return False
        if power_cycle:
            for comp, aig_node in AIG_NODES.items():
                if aig_node == node and self.components[comp]['fault'] == 'transient':
                    self.components[comp] = {'healthy': True, 'fault': None}
            self.aig[node] = True
        else:
            self.aig[node] = power_on
        self.effects.switches.append({'t': self.t, 'node': node, 'power_on': power_on,
                                      'power_cycle': power_cycle, 'stamp': level_stamp,
                                      'decision_id': decision_id})
        return True

    def command(self, kind: int, argument: str, level_stamp: int, decision_id: str = '') -> bool:
        """FMS command path (objective, parameters, mission, mode, re-plan)."""
        if level_stamp < 5:
            self.effects.refused.append({'t': self.t, 'service': 'fms/command_path', 'stamp': level_stamp})
            return False
        if kind == 0:
            self.objective = argument
            self.safe_location_s = None
            if self.phase == 'LANDED' and argument != 'land_in_place':
                self.phase = 'CRUISE'
        elif kind == 1:
            self.stacks['active'].params.update(json.loads(argument))
        elif kind == 4 and argument == 'sheltered_route':
            self.route_length += 0.1 * (self.route_length - self.s)
            self.env['wave_height_forecast_destination_m'] = min(self.env['wave_height_forecast_destination_m'], 0.4)
        self.effects.commands.append({'t': self.t, 'kind': kind, 'argument': argument, 'stamp': level_stamp,
                                      'decision_id': decision_id})
        return True

    def receive_advisory(self, advisory: dict) -> None:
        self.effects.advisories.append(dict(advisory, t=self.t))

    def receive_summary(self, summary: dict) -> None:
        self.effects.summaries.append(dict(summary, t=self.t))

    # -------------------------------------------------------------------- fault injection
    @property
    def active_faults(self) -> List[str]:
        """Injected faults still in effect: those of the components, then the others."""
        held = [f for f, (comp, kind) in COMPONENT_FAULTS.items() if self.components[comp]['fault'] == kind]
        return held + list(self.world_faults)

    def inject(self, fault_id: str) -> bool:
        """Inject a fault, or remove one with 'clear:<fault>'."""
        if fault_id.startswith(CLEAR):
            return self.clear(fault_id[len(CLEAR):])
        if not self._apply(fault_id):
            return False
        if fault_id == 'link_restore':
            self._forget('link_loss', 'link_degradation')
        elif fault_id not in COMPONENT_FAULTS and fault_id not in ONE_OFF:
            for group in EXCLUSIVE:
                if fault_id in group:
                    self._forget(*group)
            if fault_id not in self.world_faults:
                self.world_faults.append(fault_id)
        return True

    def clear(self, fault_id: str) -> bool:
        """Remove an active fault: the component is healthy again, or the environment, the link
        or the thrust is back to its value at the start. False if the fault is not active."""
        if fault_id not in self.active_faults:
            return False
        nominal = self.nominal
        if fault_id in COMPONENT_FAULTS:
            self.components[COMPONENT_FAULTS[fault_id][0]] = {'healthy': True, 'fault': None}
        elif fault_id == 'gnss_degradation':
            self.env.update({k: nominal['env'][k] for k in ('gnss_hdop', 'gnss_satellites', 'gnss_rtk_fixed')})
        elif fault_id in ('fog', 'fog_dense'):
            self.env['visibility_m'] = nominal['env']['visibility_m']
            self.radar_ir_range_m = nominal['radar_ir_range_m']
        elif fault_id == 'sea_state_rise':
            self.env.update({k: nominal['env'][k] for k in ('wave_height_m', 'wave_height_forecast_destination_m')})
        elif fault_id in ('thrust_shortfall', 'pusher_degraded'):
            self.thrust_available = nominal['thrust']
        elif fault_id == 'link_degradation':
            self.link['rssi'], self.link['rtt'] = nominal['link']
        elif fault_id == 'link_loss':
            self.link['connected'] = True
        self._forget(fault_id)
        return True

    def _forget(self, *fault_ids: str) -> None:
        self.world_faults = [f for f in self.world_faults if f not in fault_ids]

    def _apply(self, fault_id: str) -> bool:
        if fault_id == 'altimeter_loss':
            self.components['laser_altimeter'] = {'healthy': False, 'fault': 'permanent'}
        elif fault_id == 'altimeter_transient':
            self.components['laser_altimeter'] = {'healthy': False, 'fault': 'transient'}
        elif fault_id == 'eo_camera_loss':
            self.components['eo_cam_left'] = {'healthy': False, 'fault': 'permanent'}
        elif fault_id == 'gnss_degradation':
            self.env.update(gnss_hdop=4.0, gnss_satellites=5, gnss_rtk_fixed=False)
        elif fault_id == 'fog':
            self.env['visibility_m'] = 600.0
        elif fault_id == 'fog_dense':
            self.env['visibility_m'] = 300.0
            self.radar_ir_range_m = 90.0
        elif fault_id == 'sea_state_rise':
            self.env.update(wave_height_m=0.35, wave_height_forecast_destination_m=0.9)
        elif fault_id == 'thrust_shortfall':
            self.thrust_available = 240.0   # one of the two pushers lost: about half the 500 N design static thrust (D8.3)
        elif fault_id == 'pusher_degraded':
            self.thrust_available = 310.0   # one pusher at about 30 % of its 240 N: 240 + 70 N (S19t, S19n)
        elif fault_id == 'link_degradation':
            self.link.update(rssi=15.0, rtt=350.0)
        elif fault_id == 'link_loss':
            self.link['connected'] = False
        elif fault_id == 'link_restore':
            self.link.update(connected=True, rssi=80.0, rtt=60.0)
        elif fault_id == 'battery_drain':
            self.soc = min(self.soc, 0.32)
        elif fault_id == 'battery_critical':
            self.soc = min(self.soc, 0.16)
        elif fault_id == 'radar_loss':
            self.components['radar_ars548'] = {'healthy': False, 'fault': 'permanent'}
        elif fault_id == 'lidar_loss':
            self.components['lidar_ls180s2'] = {'healthy': False, 'fault': 'permanent'}
        elif fault_id == 'primary_computer_loss':
            self.components['primary_computer'] = {'healthy': False, 'fault': 'permanent'}
        elif fault_id == 'primary_computer_transient':
            self.components['primary_computer'] = {'healthy': False, 'fault': 'transient'}
        else:
            return False
        return True

    def stack_configuration(self, stack: str) -> dict:
        state = self.stacks[stack]
        return {'stack': stack, 'has_control_authority': state.has_control_authority,
                'designs': dict(state.designs), 'params': dict(state.params)}
