# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot in Gazebo: the robot's own software (no ROS)
# Baseline: a3sys_myrobot_mockups.sim (the same interfaces, on a simulated Pioneer 2-AT)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""What the software of the Pioneer 2-AT does around Nav2, without ROS, so it can be tested.

The mock-up (a3sys_myrobot_mockups.sim) simulates the whole robot in one dimension. In Gazebo
the robot, its sensors and Nav2 are real; this class keeps only what a real robot would add
for A3Sys, and the fault injection of the mock-up:

- the power distribution unit (PDU): port 3 powers the LiDAR. Switched off, the LiDAR publishes
  nothing; a power cycle keeps it off for `power_cycle_s` and ends a transient fault;
- the LiDAR faults: `lidar_zeros` (until removed) and `lidar_transient` (until a power cycle)
  make the LiDAR publish zeros, as in SysSelf Sc1;
- the navigation designs of the active and shadow stacks: `nav_lidar` puts the LiDAR scan on
  /scan, `nav_camera` the camera scan of pointcloud_to_laserscan. The shadow stack is not run:
  its configuration is only recorded, and published, as on the mock-up;
- the battery: the state of charge falls with the distance driven (full battery: 3000 m, the
  figure of the self-model); `battery_drain` caps it and multiplies the consumption;
- the mission: a patrol of waypoints (objective waypoints_goal) or the safe waypoint;
- the operator link: present unless `link_loss`;
- the level stamp checks of the effect points, as the robot's real servers must make them:
  shadow Nav2 L3, active Nav2 and PDU L4, mission manager L5.
"""
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

FAULTS = ('lidar_zeros', 'lidar_transient', 'camera_loss', 'link_loss', 'link_restore', 'battery_drain')
CLEAR = 'clear:'
PDU_PORTS = {'pdu_port_3': 'lidar'}
FULL_RANGE_M = 3000.0
NAV_LIDAR, NAV_CAMERA = 'nav_lidar', 'nav_camera'
DESIGNS = (NAV_LIDAR, NAV_CAMERA)
WAYPOINTS_GOAL, SAFE_WAYPOINT = 'waypoints_goal', 'safe_waypoint'
REQUIRED_LEVEL = {'shadow': 3, 'active': 4, 'pdu': 4, 'mission': 5}


@dataclass
class EffectLog:
    reconfigurations: List[dict] = field(default_factory=list)
    switches: List[dict] = field(default_factory=list)
    commands: List[dict] = field(default_factory=list)
    refused: List[dict] = field(default_factory=list)


def pairs(flat: Sequence[float]) -> List[Tuple[float, float]]:
    """[x0, y0, x1, y1, ...] -> [(x0, y0), (x1, y1), ...]"""
    if len(flat) % 2:
        raise ValueError('waypoints need an even number of values: x0, y0, x1, y1, ...')
    return [(float(flat[i]), float(flat[i + 1])) for i in range(0, len(flat), 2)]


class RobotSoftware:
    def __init__(self, waypoints: Sequence[Tuple[float, float]], safe_waypoint: Tuple[float, float],
                 laps: int = 1, soc: float = 0.9, drain_cap_soc: float = 0.15, drain_factor: float = 2.0,
                 power_cycle_s: float = 2.0):
        if not waypoints:
            raise ValueError('the patrol needs at least one waypoint')
        self.plan: List[Tuple[float, float]] = list(waypoints) * max(int(laps), 1)
        self.safe = (float(safe_waypoint[0]), float(safe_waypoint[1]))
        self.soc0 = soc
        self.drain_cap_soc = drain_cap_soc
        self.drain_factor = drain_factor
        self.power_cycle_s = power_cycle_s
        self.reset()

    def reset(self) -> None:
        """Back to the start of the mission: no fault, LiDAR design, charged battery."""
        self.index = 0
        self.objective = WAYPOINTS_GOAL
        self.phase = 'PARKED'
        self.soc = self.soc0
        self.drain_per_m = 1.0 / FULL_RANGE_M
        self.active_faults: List[str] = []
        self.lidar_fault: Optional[str] = None        # None | 'zeros' | 'transient'
        self.camera_ok = True
        self.link_ok = True
        self.pdu: Dict[str, bool] = {p: True for p in PDU_PORTS}
        self.lidar_off_until = -math.inf
        self.designs = {'active': {'navigation': NAV_LIDAR}, 'shadow': {'navigation': NAV_LIDAR}}
        self.effects = EffectLog()

    # ----------------------------------------------------------------------------- sensors
    def lidar_powered(self, now: float) -> bool:
        return self.pdu['pdu_port_3'] and now >= self.lidar_off_until

    def lidar_out(self, ranges: Sequence[float], now: float) -> Optional[List[float]]:
        """The scan the LiDAR driver publishes on /lidar/scan: None (nothing) when the LiDAR has
        no power, zeros under a LiDAR fault, else the scan of the simulated sensor."""
        if not self.lidar_powered(now):
            return None
        if self.lidar_fault is not None:
            return [0.0] * len(ranges)
        return list(ranges)

    def scan_source(self) -> str:
        """Which scan the active stack reads on /scan: 'lidar' or 'camera'."""
        return 'camera' if self.designs['active']['navigation'] == NAV_CAMERA else 'lidar'

    def camera_scan_usable(self) -> bool:
        return self.camera_ok

    # ----------------------------------------------------------------------------- battery
    def drive(self, distance_m: float) -> None:
        self.soc = max(self.soc - abs(distance_m) * self.drain_per_m, 0.0)

    def battery_empty(self) -> bool:
        return self.soc <= 0.0

    # ----------------------------------------------------------------------------- mission
    def start(self) -> None:
        if self.phase == 'PARKED':
            self.phase = 'NAVIGATING'

    def target(self) -> Optional[Tuple[float, float]]:
        """Where Nav2 must drive now, or None when the mission is over."""
        if self.phase != 'NAVIGATING':
            return None
        if self.objective == SAFE_WAYPOINT:
            return self.safe
        return self.plan[self.index] if self.index < len(self.plan) else None

    def next_heading(self) -> float:
        """Yaw at the target: towards the waypoint after it (the patrol goes on smoothly)."""
        target = self.target()
        if target is None:
            return 0.0
        if self.objective == WAYPOINTS_GOAL and self.index + 1 < len(self.plan):
            nx, ny = self.plan[self.index + 1]
        elif self.objective == WAYPOINTS_GOAL and self.index > 0:
            px, py = self.plan[self.index - 1]
            nx, ny = 2 * target[0] - px, 2 * target[1] - py
        else:
            return 0.0
        return math.atan2(ny - target[1], nx - target[0])

    def reached(self) -> None:
        """Nav2 reached the target."""
        if self.objective == SAFE_WAYPOINT:
            self.phase = 'ARRIVED'
            return
        self.index += 1
        if self.index >= len(self.plan):
            self.phase = 'ARRIVED'

    def distance_to_goal(self, x: float, y: float) -> float:
        """Distance still to drive along the patrol: to the next waypoint, then leg by leg."""
        if self.index >= len(self.plan):
            return 0.0
        d = math.hypot(self.plan[self.index][0] - x, self.plan[self.index][1] - y)
        for (x0, y0), (x1, y1) in zip(self.plan[self.index:], self.plan[self.index + 1:]):
            d += math.hypot(x1 - x0, y1 - y0)
        return d

    # ------------------------------------------------------------- effect points (servers)
    def _refuse(self, service: str, stamp: int, now: float, **extra) -> bool:
        self.effects.refused.append(dict(t=now, service=service, stamp=stamp, **extra))
        return False

    def reconfigure(self, stack: str, function: str, design: str, level_stamp: int, now: float = 0.0,
                    decision_id: str = '') -> bool:
        if stack not in self.designs or level_stamp < REQUIRED_LEVEL[stack]:
            return self._refuse(f'{stack}/reconfigure', level_stamp, now)
        if function not in self.designs[stack] or (design and design not in DESIGNS):
            return self._refuse(f'{stack}/reconfigure', level_stamp, now, design=design)
        if design:
            self.designs[stack][function] = design
        self.effects.reconfigurations.append({'t': now, 'stack': stack, 'function': function, 'design': design,
                                              'stamp': level_stamp, 'decision_id': decision_id})
        return True

    def switch(self, node: str, power_on: bool, power_cycle: bool, level_stamp: int, now: float,
               decision_id: str = '') -> bool:
        if node not in self.pdu or level_stamp < REQUIRED_LEVEL['pdu']:
            return self._refuse('pdu/switch_load', level_stamp, now, node=node)
        if power_cycle:
            self.pdu[node] = True
            self.lidar_off_until = now + self.power_cycle_s
            if self.lidar_fault == 'transient':
                self.lidar_fault = None
                self._forget('lidar_transient')
        else:
            self.pdu[node] = power_on
        self.effects.switches.append({'t': now, 'node': node, 'power_on': power_on, 'power_cycle': power_cycle,
                                      'stamp': level_stamp, 'decision_id': decision_id})
        return True

    def command(self, kind: int, argument: str, level_stamp: int, now: float = 0.0, decision_id: str = '') -> bool:
        """Mission manager. kind 0 (SET_OBJECTIVE): waypoints_goal or safe_waypoint."""
        if level_stamp < REQUIRED_LEVEL['mission']:
            return self._refuse('mission/command', level_stamp, now)
        if kind != 0 or argument not in (WAYPOINTS_GOAL, SAFE_WAYPOINT):
            return self._refuse('mission/command', level_stamp, now, kind=kind, argument=argument)
        self.objective = argument
        if self.phase == 'ARRIVED' and self.target_left():
            self.phase = 'NAVIGATING'
        self.effects.commands.append({'t': now, 'kind': kind, 'argument': argument, 'stamp': level_stamp,
                                      'decision_id': decision_id})
        return True

    def target_left(self) -> bool:
        return self.objective == SAFE_WAYPOINT or self.index < len(self.plan)

    # --------------------------------------------------------------------- fault injection
    def inject(self, fault_id: str) -> bool:
        """Inject a fault, or remove one with 'clear:<fault>'."""
        if fault_id.startswith(CLEAR):
            return self.clear(fault_id[len(CLEAR):])
        if fault_id == 'lidar_zeros':
            self.lidar_fault = 'zeros'
        elif fault_id == 'lidar_transient':
            self.lidar_fault = 'transient'
        elif fault_id == 'camera_loss':
            self.camera_ok = False
        elif fault_id in ('link_loss', 'link_restore'):
            self.link_ok = fault_id == 'link_restore'
        elif fault_id == 'battery_drain':
            self.soc = min(self.soc, self.drain_cap_soc)
            self.drain_per_m = self.drain_factor / FULL_RANGE_M
        else:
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
        if fault_id not in self.active_faults:
            return False
        if fault_id.startswith('lidar_'):
            self.lidar_fault = None
        elif fault_id == 'camera_loss':
            self.camera_ok = True
        elif fault_id == 'link_loss':
            self.link_ok = True
        elif fault_id == 'battery_drain':
            self.drain_per_m = 1.0 / FULL_RANGE_M          # the charge already lost stays lost
        self._forget(fault_id)
        return True

    def _forget(self, *fault_ids: str) -> None:
        self.active_faults = [f for f in self.active_faults if f not in fault_ids]

    # ------------------------------------------------------------------------- diagnostics
    def diagnostics(self, fresh: Dict[str, bool], pose_cov_m: Optional[float], distance_to_goal_m: float,
                    distance_to_safe_m: float, speed_mps: float) -> List[dict]:
        """One status per component that is alive, named as in the self-model. A component
        that is not alive is left out, so A3Sys sees it disappear. The LiDAR is never in the
        diagnostics: A3Sys judges it from its scan, as the SysSelf observer did.

        fresh: whether recent data came from 'camera' (camera_info), 'camera_scan'
        (pointcloud_to_laserscan), 'odom' (the base) and 'nav2' (its action server)."""
        out = []

        def add(name, **values):
            out.append({'name': name, 'hardware_id': name, 'level': 0,
                        'values': {k: v for k, v in values.items()}})

        if self.camera_ok and fresh.get('camera', False):
            add('camera')
            if fresh.get('camera_scan', False):
                add('pointcloud_to_laserscan')
        if pose_cov_m is not None:
            add('amcl', pose_cov_m=f'{pose_cov_m:.2f}')
        if fresh.get('nav2', False):
            add('nav2', distance_to_goal_m=f'{distance_to_goal_m:.1f}',
                distance_to_safe_waypoint_m=f'{distance_to_safe_m:.1f}', speed_mps=f'{speed_mps:.2f}')
        if fresh.get('odom', False):
            add('base')
        if self.link_ok:
            add('operator_link')
        return out

    def stack_configuration(self, stack: str) -> dict:
        return {'designs': dict(self.designs[stack]), 'params': {}, 'has_control_authority': stack == 'active'}

    def status(self) -> dict:
        return {'objective': self.objective, 'phase': self.phase, 'index': self.index, 'plan': len(self.plan),
                'soc': round(self.soc, 3), 'design': self.designs['active']['navigation'],
                'faults': list(self.active_faults)}
