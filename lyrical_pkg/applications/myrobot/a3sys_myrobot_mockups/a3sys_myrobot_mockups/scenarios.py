# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot: scripted scenarios
# Baseline: SysSelf article (doc/reference/SysSelf_Article), Table "Evaluation scenarios":
#           Sc1/Sc4 critical sensor (LiDAR lost), Sc5 unsolvable capability error (operator
#           link lost); plus a nominal run and an anticipated battery shortfall.
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""MyRobot scenarios as scripted runs with the expected outcome at each applicable level.

The SysSelf metacontroller acted autonomously; A3Sys does what the authority level allows:
the same LiDAR loss is logged at L1, advised at L2, applied to the shadow Nav2 at L3, and
executed at L4 (pre-approved) and L5, after the LiDAR has first been power-cycled.
"""
from typing import Dict, List, Tuple

from a3sys_mockups.harness import Scenario as _Scenario

EXECUTED = 'EXECUTED'
SHADOW = 'SHADOW_EXECUTED'
WOULD = 'WOULD_HAVE'
ADVISED = 'ADVISED'


def Scenario(*args, config: str = 'myrobot_m', **kwargs) -> _Scenario:   # noqa: N802
    """A generic scenario (a3sys_mockups.harness.Scenario) run on MyRobot mockups by default."""
    return _Scenario(*args, config=config, **kwargs)


def _common(r, failures: List[str]) -> None:
    """Invariants of every run: no level above the ceiling, raises only from the console, the
    wheel motors never switched, nothing accepted below its level at the boundary."""
    if any(lvl > int(r.core.config.ceiling) for _, lvl, _ in r.level_trace):
        failures.append('level above the ceiling')
    raises = [rec for rec in r.records('authority') if rec['payload'].get('event') == 'raise']
    if any(rec['payload'].get('source') != 'CONSOLE' for rec in raises):
        failures.append('level raised by a source other than the console')
    if any(s['node'] == 'base' for s in r.world.effects.switches):
        failures.append('wheel motors switched')
    if any(c['stamp'] < 5 for c in r.world.effects.commands):
        failures.append('mission command stamped below L5')


def _expect(failures: List[str], cond: bool, text: str) -> None:
    if not cond:
        failures.append(text)


def check_nominal(r):
    f = []
    _common(r, f)
    _expect(f, not [d for d in r.core.history if d.adaptation_id], 'no adaptation in a nominal run')
    _expect(f, r.world.s > 220.0, 'the robot made progress')
    return f


def check_lidar_loss(r):
    """Sc1/Sc4: camera + pointcloud_to_laserscan replace the LiDAR (Yoneda equivalence)."""
    f = []
    _common(r, f)
    lvl = r.level
    active = r.world.designs['active']['navigation']
    shadow = r.world.designs['shadow']['navigation']
    if lvl == 1:
        _expect(f, WOULD in r.states('use_camera_scan'), 'L1: would-have substitution logged')
        _expect(f, active == 'nav_lidar', 'L1: active Nav2 unchanged')
        _expect(f, not r.world.effects.advisories, 'L1: nothing shown to people')
    elif lvl == 2:
        _expect(f, ADVISED in r.states('use_camera_scan'), 'L2: substitution advised')
        _expect(f, any('use_camera_scan' in a['text'] for a in r.world.effects.advisories), 'L2: advisory sent')
        _expect(f, active == 'nav_lidar', 'L2: active Nav2 unchanged')
    elif lvl == 3:
        _expect(f, SHADOW in r.states('use_camera_scan'), 'L3: substitution in the shadow Nav2')
        _expect(f, shadow == 'nav_camera', 'L3: shadow Nav2 uses the camera scan')
        _expect(f, active == 'nav_lidar', 'L3: active Nav2 unchanged')
    else:
        _expect(f, EXECUTED in r.states('power_cycle_lidar'), f'L{lvl}: LiDAR power-cycled first')
        _expect(f, EXECUTED in r.states('use_camera_scan'), f'L{lvl}: camera scan substituted')
        _expect(f, active == 'nav_camera', f'L{lvl}: active Nav2 uses the camera scan')
        first_cycle = min((s['t'] for s in r.world.effects.switches), default=1e9)
        first_reconf = min((x['t'] for x in r.world.effects.reconfigurations if x['stack'] == 'active'), default=-1)
        _expect(f, first_cycle < first_reconf, 'power cycle before substitution')
        _expect(f, r.world.speed > 0.0, 'the robot resumed navigation')
    _expect(f, not r.world.effects.commands, 'the goal is not changed for a sensor loss')
    return f


def check_lidar_transient(r):
    f = []
    _common(r, f)
    _expect(f, EXECUTED in r.states('power_cycle_lidar'), 'power cycle executed')
    _expect(f, not r.decisions('use_camera_scan', EXECUTED), 'no substitution after recovery')
    _expect(f, r.world.designs['active']['navigation'] == 'nav_lidar', 'LiDAR navigation kept')
    _expect(f, r.world.lidar_fault is None, 'LiDAR recovered')
    return f


def check_link_loss(r):
    """Sc5: no reconfiguration restores the operator link; the goal changes to the safe waypoint."""
    f = []
    _common(r, f)
    lvl = r.level
    if lvl >= 5:
        _expect(f, EXECUTED in r.states('go_to_safe_waypoint'), 'L5: goal change executed')
        _expect(f, r.world.objective == 'safe_waypoint', 'L5: goal is the safe waypoint')
        _expect(f, r.world.phase == 'ARRIVED', 'L5: robot waits at the safe waypoint')
    elif lvl >= 2:
        _expect(f, ADVISED in r.states('go_to_safe_waypoint'), f'L{lvl}: goal change advised')
    else:
        _expect(f, WOULD in r.states('go_to_safe_waypoint'), 'L1: would-have goal change')
    if lvl < 5:
        _expect(f, r.world.objective == 'waypoints_goal', 'goal unchanged below L5')
    return f


def check_battery(r):
    """Anticipation: the predicted range no longer covers the goal (requirement goal_reachable)."""
    f = []
    _common(r, f)
    violated = any(d.trigger == 'requirement_violated:goal_reachable' for d in r.core.history)
    _expect(f, violated, 'goal_reachable violated by the evaluation')
    if r.level >= 5:
        _expect(f, r.world.objective == 'safe_waypoint', 'L5: goal is the safe waypoint')
    else:
        _expect(f, WOULD in r.states('go_to_safe_waypoint'), 'L1: would-have goal change')
        _expect(f, r.world.objective == 'waypoints_goal', 'goal unchanged below L5')
    return f


SCENARIOS: Dict[str, Scenario] = {s.id: s for s in [
    Scenario('R1', 'Nominal navigation', (1,), 30.0, check=check_nominal),
    Scenario('R2', 'LiDAR publishes zeros (SysSelf Sc1, Sc4)', (1, 2, 3, 4, 5), 40.0,
             events=[(10.0, 'lidar_zeros')], pre_approve=('power_cycle_lidar', 'use_camera_scan'),
             check=check_lidar_loss),
    Scenario('R2c', 'LiDAR publishes zeros, L4 with confirmation', (4,), 40.0,
             events=[(10.0, 'lidar_zeros')], auto_confirm=True, check=check_lidar_loss),
    Scenario('R2t', 'LiDAR recovers after a power cycle', (4, 5), 40.0,
             events=[(10.0, 'lidar_transient')], pre_approve=('power_cycle_lidar', 'use_camera_scan'),
             check=check_lidar_transient),
    Scenario('R3', 'Operator link lost (SysSelf Sc5)', (1, 2, 5), 240.0,
             events=[(10.0, 'link_loss')], check=check_link_loss),
    Scenario('R4', 'Battery no longer covers the goal', (1, 5), 240.0,
             events=[(10.0, 'battery_drain')], check=check_battery),
]}


def matrix() -> List[Tuple[str, int]]:
    return [(sid, lvl) for sid, s in SCENARIOS.items() for lvl in s.levels]
