# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot: mockup world (no ROS)
# Baseline: SysSelf article, scenarios Sc1, Sc4 (LiDAR lost) and Sc5 (operator link lost)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""A one-dimensional mockup of a Nav2 mobile robot: enough to verify A3Sys at every level.

The robot drives along a route towards its goal; a safe waypoint lies near the start. It
localises with AMCL on the LiDAR scan (design nav_lidar) or on the scan that the
pointcloud_to_laserscan adaptor derives from the camera (nav_camera). Without a usable scan the
pose covariance grows and the robot stops. The effect-point servers check the level stamp
at the boundary, as the robot's real servers must.
"""
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

COMPONENTS = ('lidar', 'camera', 'pointcloud_to_laserscan', 'amcl', 'nav2', 'base', 'operator_link')
PDU = {'lidar': 'pdu_port_3'}
NOT_SWITCHABLE = ('base',)
FAULTS = ('lidar_zeros', 'lidar_transient', 'camera_loss', 'link_loss', 'link_restore', 'battery_drain')
CLEAR = 'clear:'                 # 'clear:<fault>' removes an injected fault (see RobotWorld.clear)
DRAIN_PER_M = 1.0 / 3000.0       # full battery: 3000 m


@dataclass
class EffectLog:
    reconfigurations: List[dict] = field(default_factory=list)
    switches: List[dict] = field(default_factory=list)
    commands: List[dict] = field(default_factory=list)
    advisories: List[dict] = field(default_factory=list)
    refused: List[dict] = field(default_factory=list)


class RobotWorld:
    def __init__(self, seed: int = 0, route_length_m: float = 1500.0, safe_waypoint_m: float = 100.0,
                 start_position_m: float = 200.0, soc: float = 0.9, phase: str = 'NAVIGATING'):
        self.rng = random.Random(seed)
        self.t = 0.0
        self.s = start_position_m
        self.route_length = route_length_m
        self.safe_waypoint = safe_waypoint_m
        self.cruise_speed = 0.8
        self.speed = 0.0
        self.soc = soc
        self.drain_per_m = DRAIN_PER_M
        self.active_faults: List[str] = []         # injected and not yet removed, in order
        self.objective = 'waypoints_goal'
        self.phase = phase
        self.healthy = {c: True for c in COMPONENTS}
        self.lidar_fault: Optional[str] = None     # None | 'zeros' | 'transient'
        self.pdu = {'pdu_port_3': True}
        self.designs = {'active': {'navigation': 'nav_lidar'}, 'shadow': {'navigation': 'nav_lidar'}}
        self.effects = EffectLog()

    # --------------------------------------------------------------------------- dynamics
    def target(self) -> float:
        return self.safe_waypoint if self.objective == 'safe_waypoint' else self.route_length

    def scan_usable(self, design: str) -> bool:
        if design == 'nav_lidar':
            return self.lidar_fault is None and self.pdu['pdu_port_3'] and self.healthy['lidar']
        return self.healthy['camera'] and self.healthy['pointcloud_to_laserscan']

    def pose_cov(self) -> float:
        design = self.designs['active']['navigation']
        if not self.scan_usable(design):
            return 2.5                                   # AMCL without a scan: the pose drifts
        return 0.1 if design == 'nav_lidar' else 0.3

    def step(self, dt: float) -> None:
        self.t += dt
        if self.phase != 'NAVIGATING':
            self.speed = 0.0
            return
        localised = self.pose_cov() <= 0.5
        self.speed = self.cruise_speed if localised and self.soc > 0.0 else 0.0
        direction = 1.0 if self.target() >= self.s else -1.0
        self.s += direction * self.speed * dt
        self.soc = max(self.soc - self.speed * dt * self.drain_per_m, 0.0)
        if (direction > 0 and self.s >= self.target()) or (direction < 0 and self.s <= self.target()):
            self.s = self.target()
            self.phase = 'ARRIVED'

    # ------------------------------------------------------------------------ observations
    def lidar_scan(self) -> dict:
        """sensor_msgs/LaserScan content: zeros when the LiDAR fails (SysSelf Sc1)."""
        alive = self.pdu['pdu_port_3'] and self.healthy['lidar']
        if not alive or self.lidar_fault is not None:
            ranges = [0.0] * 36
        else:
            ranges = [round(4.0 + self.rng.uniform(-0.2, 0.2), 3) for _ in range(36)]
        return {'ranges': ranges, 'range_min': 0.05, 'range_max': 30.0}

    def diagnostics(self) -> List[dict]:
        """Diagnostics of every component except the LiDAR, whose health is judged from its scan."""
        out = []
        for comp in COMPONENTS:
            if comp == 'lidar' or not self.healthy[comp]:
                continue
            values = {}
            if comp == 'amcl':
                values['pose_cov_m'] = f'{self.pose_cov():.2f}'
            if comp == 'nav2':
                values['distance_to_goal_m'] = f'{abs(self.route_length - self.s):.1f}'
                values['distance_to_safe_waypoint_m'] = f'{abs(self.s - self.safe_waypoint):.1f}'
                values['speed_mps'] = f'{self.speed:.2f}'
            out.append({'name': comp, 'hardware_id': comp, 'level': 0, 'values': values})
        return out

    def battery(self) -> float:
        return self.soc

    def mission(self) -> dict:
        return {'objective': self.objective, 'phase': self.phase}

    def stack_configuration(self, stack: str) -> dict:
        return {'designs': dict(self.designs[stack]), 'params': {}, 'has_control_authority': stack == 'active'}

    # -------------------------------------------------------------- services (effect sinks)
    def reconfigure(self, stack: str, function: str, design: str, params: dict, level_stamp: int,
                    decision_id: str = '') -> bool:
        """Nav2 lifecycle adapter: starts the camera pipeline and the adaptor for nav_camera."""
        required = 3 if stack == 'shadow' else 4
        if level_stamp < required or function not in self.designs[stack]:
            self.effects.refused.append({'t': self.t, 'service': f'{stack}/reconfigure', 'stamp': level_stamp})
            return False
        if design:
            self.designs[stack][function] = design
        self.effects.reconfigurations.append({'t': self.t, 'stack': stack, 'function': function,
                                              'design': design, 'stamp': level_stamp, 'decision_id': decision_id})
        return True

    def switch(self, node: str, power_on: bool, power_cycle: bool, level_stamp: int,
               decision_id: str = '') -> bool:
        if node not in self.pdu or level_stamp < 4:
            self.effects.refused.append({'t': self.t, 'service': 'pdu/switch_load', 'node': node,
                                         'stamp': level_stamp})
            return False
        if power_cycle:
            if self.lidar_fault == 'transient':
                self.lidar_fault = None
                self._forget('lidar_transient')
            self.pdu[node] = True
        else:
            self.pdu[node] = power_on
        self.effects.switches.append({'t': self.t, 'node': node, 'power_on': power_on,
                                      'power_cycle': power_cycle, 'stamp': level_stamp,
                                      'decision_id': decision_id})
        return True

    def command(self, kind: int, argument: str, level_stamp: int, decision_id: str = '') -> bool:
        """Mission manager: kind 0 changes the goal."""
        if level_stamp < 5:
            self.effects.refused.append({'t': self.t, 'service': 'mission/command', 'stamp': level_stamp})
            return False
        if kind == 0:
            self.objective = argument
            if self.phase == 'ARRIVED':
                self.phase = 'NAVIGATING'
        self.effects.commands.append({'t': self.t, 'kind': kind, 'argument': argument,
                                      'stamp': level_stamp, 'decision_id': decision_id})
        return True

    def receive_advisory(self, advisory: dict) -> None:
        self.effects.advisories.append(dict(advisory, t=self.t))

    # -------------------------------------------------------------------- fault injection
    def inject(self, fault_id: str) -> bool:
        """Inject a fault, or remove one with 'clear:<fault>'."""
        if fault_id.startswith(CLEAR):
            return self.clear(fault_id[len(CLEAR):])
        if not self._apply(fault_id):
            return False
        if fault_id == 'link_restore':
            self._forget('link_loss')
        elif fault_id.startswith('lidar_'):
            self._forget('lidar_zeros', 'lidar_transient')       # one LiDAR fault at a time
            self.active_faults.append(fault_id)
        elif fault_id not in self.active_faults:
            self.active_faults.append(fault_id)
        return True

    def clear(self, fault_id: str) -> bool:
        """Remove an active fault: the LiDAR publishes valid ranges again, the camera or the
        operator link returns, the battery consumption is nominal again (the charge already
        lost stays lost). False if the fault is not active."""
        if fault_id not in self.active_faults:
            return False
        if fault_id.startswith('lidar_'):
            self.lidar_fault = None
        elif fault_id == 'camera_loss':
            self.healthy['camera'] = True
        elif fault_id == 'link_loss':
            self.healthy['operator_link'] = True
        elif fault_id == 'battery_drain':
            self.drain_per_m = DRAIN_PER_M
        self._forget(fault_id)
        return True

    def _forget(self, *fault_ids: str) -> None:
        self.active_faults = [f for f in self.active_faults if f not in fault_ids]

    def _apply(self, fault_id: str) -> bool:
        if fault_id == 'lidar_zeros':
            self.lidar_fault = 'zeros'
        elif fault_id == 'lidar_transient':
            self.lidar_fault = 'transient'
        elif fault_id == 'camera_loss':
            self.healthy['camera'] = False
        elif fault_id == 'link_loss':
            self.healthy['operator_link'] = False
        elif fault_id == 'link_restore':
            self.healthy['operator_link'] = True
        elif fault_id == 'battery_drain':
            self.soc = min(self.soc, 0.35)
            self.drain_per_m *= 3.0
        else:
            return False
        return True

    def status(self) -> Dict[str, object]:
        return {'t': round(self.t, 1), 's': round(self.s, 1), 'soc': round(self.soc, 3),
                'objective': self.objective, 'phase': self.phase,
                'design': self.designs['active']['navigation'], 'lidar_fault': self.lidar_fault}
