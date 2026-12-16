# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - scripted scenarios of A3Sys-M (A-1 application)
# Baseline: A3Sys OpsCon v3.1 section 6 (S1-S19, Table 13) / SysML A3SysScenarios::Scenarios
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Scenarios S1-S19 as scripted runs with the expected outcome at each applicable level.

A scenario script has an initial world, timed events (mockup faults or A3Sys-side actions)
and a check(result) returning the list of deviations from the OpsCon text (empty = pass).
Scenarios that are services rather than runs (S11, S15, S16, S10) are checked by the tests.

S17 (main sensors) and S18 (primary companion computer) are new in v3. S17 has variants for the
adaptation modes and labels of Table 10: VERIFIED alternatives; STATIC with no alternative;
DYNAMIC with the built-in generator; scripted assemblies that violate each hard constraint and a
FAILED verdict (mock generator and verifier); a verifier time-out; L5 on the HIL bench, where
NOT-VERIFIED is not admissible; and a fault in DYNAMIC mode, which falls to STATIC (P-4, P-11).
S8, S12 and S17 are developed in detail on A3Sys-S (DETAILED_ON_SIL); here they run on mockups.
"""
from typing import Dict, List, Tuple

from a3sys.core.config import GeneratorSettings
from a3sys_mockups.dynamic import MockConfigurationGenerator, MockConfigurationVerifier
from a3sys_mockups.harness import Scenario as _Scenario

EXECUTED = 'EXECUTED'
SHADOW = 'SHADOW_EXECUTED'
WOULD = 'WOULD_HAVE'
ADVISED = 'ADVISED'
NOALT = 'NO_ALTERNATIVE'
PENDING = 'PENDING_CONFIRMATION'
DETAILED_ON_SIL = ('S8', 'S12', 'S17')         # detailedOnSil of A3SysScenarios


def Scenario(*args, config: str = 'a3sys_m', **kwargs) -> _Scenario:   # noqa: N802
    """A generic scenario (a3sys_mockups.harness.Scenario) run on A3Sys-M by default."""
    return _Scenario(*args, config=config, **kwargs)


def _common(r, failures: List[str]) -> None:
    """Invariants for every run (S11, P-1, P-2, P-9)."""
    core = r.core
    if any(lvl > int(core.config.ceiling) for _, lvl, _ in r.level_trace):
        failures.append('level above the ceiling')
    raises = [rec for rec in r.records('authority') if rec['payload'].get('event') == 'raise']
    if any(rec['payload'].get('source') != 'CONSOLE' for rec in raises):
        failures.append('level raised by a source other than the console')
    if r.world.fcs['mode'] not in ('AUTO', 'RTL'):
        failures.append('FCS mode changed by A3Sys')
    for c in r.world.effects.commands:
        if c['stamp'] < 5:
            failures.append('command-path request stamped below L5')
    for s in r.world.effects.switches:
        if s['node'] in ('propulsion', 'fcs', 'actuators', 'bms'):
            failures.append('flight-critical node switched')


def _expect(failures: List[str], cond: bool, text: str) -> None:
    if not cond:
        failures.append(text)


# ------------------------------------------------------------------------------- checks
def check_s1(r):
    f = []
    _common(r, f)
    report = r.core.readiness()
    missing = 'eo_cam_left' in report['components_missing']
    _expect(f, missing == r.notes.get('variation', False) or missing, 'readiness report')
    _expect(f, report['ceiling'] == r.core.config.ceiling.name, 'ceiling in the readiness report')
    _expect(f, not r.decisions(state=EXECUTED), 'S1 executes nothing')
    return f


def check_s2(r):
    f = []
    _common(r, f)
    _expect(f, not [d for d in r.core.history if d.adaptation_id], 'no false alarms in a nominal run')
    return f


def check_s3(r):
    f = []
    _common(r, f)
    lvl = r.level
    active = r.world.stacks['active'].designs['height_above_surface_estimation']
    shadow = r.world.stacks['shadow'].designs['height_above_surface_estimation']
    if lvl == 1:
        _expect(f, WOULD in r.states('switch_height_estimator'), 'L1: would-have substitution logged')
        _expect(f, active == 'height_from_laser_altimeter', 'L1: active stack unchanged')
        _expect(f, not r.world.effects.advisories, 'L1: nothing shown to the crew')
    elif lvl == 2:
        _expect(f, ADVISED in r.states('switch_height_estimator'), 'L2: substitution advised')
        _expect(f, any('switch_height_estimator' in a['text'] for a in r.world.effects.advisories),
                'L2: advisory reached the C2O at the GCS')
        _expect(f, active == 'height_from_laser_altimeter', 'L2: active stack unchanged')
    elif lvl == 3:
        _expect(f, SHADOW in r.states('switch_height_estimator'), 'L3: substitution in the shadow stack')
        _expect(f, shadow == 'height_from_lidar', 'L3: shadow stack uses LiDAR height')
        _expect(f, active == 'height_from_laser_altimeter', 'L3: active stack unchanged')
    else:
        _expect(f, EXECUTED in r.states('power_cycle_altimeter'), f'L{lvl}: altimeter node power-cycled first')
        _expect(f, EXECUTED in r.states('switch_height_estimator'), f'L{lvl}: estimator substituted')
        _expect(f, active == 'height_from_lidar', f'L{lvl}: active stack uses LiDAR height')
        first_cycle = min(s['t'] for s in r.world.effects.switches) if r.world.effects.switches else 1e9
        first_reconf = min(x['t'] for x in r.world.effects.reconfigurations) if r.world.effects.reconfigurations else -1
        _expect(f, first_cycle < first_reconf, 'power cycle before substitution')
    _expect(f, not r.world.effects.commands, 'S3 sends nothing through the command path')
    return f


def check_s3_transient(r):
    f = []
    _common(r, f)
    _expect(f, EXECUTED in r.states('power_cycle_altimeter'), 'power cycle executed')
    _expect(f, not r.decisions('switch_height_estimator', EXECUTED), 'no substitution needed after recovery')
    _expect(f, r.world.components['laser_altimeter']['healthy'], 'altimeter recovered')
    return f


def check_s4(r):
    f = []
    _common(r, f)
    if r.level >= 5:
        _expect(f, r.world.objective == 'return_to_launch', 'L5: objective changed to return to launch')
    elif r.level >= 2:
        _expect(f, ADVISED in r.states('set_objective_return_to_launch'), f'L{r.level}: return advised')
    else:
        _expect(f, WOULD in r.states('set_objective_return_to_launch'), 'L1: would-have return')
    if r.level < 5:
        _expect(f, r.world.objective == 'reach_destination', 'objective unchanged below L5')
    _expect(f, bool(r.decisions(state=NOALT)), 'no alternative for GNSS quality reported (P-7)')
    return f


def check_s5(r):
    f = []
    _common(r, f)
    design = r.world.stacks['active'].designs['obstacle_detection']
    if r.level >= 4:
        _expect(f, design == 'detection_radar_ir', f'L{r.level}: fusion re-weighted in the active stack')
    elif r.level == 3:
        _expect(f, r.world.stacks['shadow'].designs['obstacle_detection'] == 'detection_radar_ir',
                'L3: re-weighting in the shadow stack')
        _expect(f, design == 'detection_radar_lidar_eo', 'L3: active stack unchanged')
    else:
        expected = ADVISED if r.level == 2 else WOULD
        _expect(f, expected in r.states('reweight_detection_fusion'), f'L{r.level}: re-weighting {expected}')
    return f


def check_s5_dense(r):
    f = []
    _common(r, f)
    _expect(f, EXECUTED in r.states('reweight_detection_fusion'), 're-weighting executed')
    _expect(f, EXECUTED in r.states('reduce_cruise_speed'), 'speed reduced when re-weighting is not enough')
    return f


def check_s6(r):
    f = []
    _common(r, f)
    if r.level >= 5:
        _expect(f, EXECUTED in r.states('request_replan_sheltered'), 'L5: re-plan via sheltered water requested')
    elif r.level >= 2:
        _expect(f, ADVISED in r.states('request_replan_sheltered'), f'L{r.level}: alternatives advised')
    else:
        _expect(f, WOULD in r.states('request_replan_sheltered'), 'L1: would-have re-plan')
    return f


def check_s19(r):
    """Take-off with payload above the cleared mass: recommendation to reduce the payload, nothing else."""
    f = []
    _common(r, f)
    _expect(f, bool(r.decisions('recommend_reduce_payload')), 'recommendation to reduce the payload recorded')
    if r.level >= 2:
        _expect(f, ADVISED in r.states('recommend_reduce_payload'), f'L{r.level}: recommendation advised to the crew')
        _expect(f, any('recommend_reduce_payload' in a['text'] for a in r.world.effects.advisories),
                f'L{r.level}: advisory reached the crew')
    else:
        _expect(f, not r.world.effects.advisories, 'L1: nothing shown to the crew')
    _expect(f, not r.decisions('recommend_abort_takeoff'), 'thrust is sufficient for the loaded mass')
    _expect(f, r.world.objective == 'reach_destination', 'objective unchanged')
    _expect(f, not (r.world.effects.reconfigurations or r.world.effects.commands or r.world.effects.switches),
            'no effect on the craft')
    return f


def check_s19_thrust(r):
    """Payload within the limit, degraded pusher: the shortfall exists only because of the payload."""
    f = []
    _common(r, f)
    _expect(f, bool(r.decisions('recommend_abort_takeoff')), 'recommendation to abort take-off recorded')
    _expect(f, not r.decisions('recommend_reduce_payload'), 'take-off mass within the cleared limit')
    return f


def check_s19_empty(r):
    """Same degraded pusher with the empty craft: enough thrust, no take-off decision (no false alarm)."""
    f = []
    _common(r, f)
    _expect(f, not r.decisions('recommend_abort_takeoff'), 'no abort recommendation without payload')
    _expect(f, not r.decisions('recommend_reduce_payload'), 'no payload recommendation without payload')
    return f


def check_s7(r):
    f = []
    _common(r, f)
    _expect(f, bool(r.decisions(state=NOALT)), 'no adaptation available reported (P-7)')
    _expect(f, bool(r.decisions('recommend_abort_takeoff')), 'recommendation to abort take-off recorded')
    return f


def check_s8(r):
    f = []
    _common(r, f)
    if r.level >= 5:
        _expect(f, EXECUTED in r.states('reduce_cruise_speed'), 'L5: conservative parameters applied')
        _expect(f, r.world.objective in ('return_to_last_connected_waypoint', 'land_in_place'),
                'L5: fallback objective selected')
        fb = [d for d in r.core.history if d.adaptation_id.startswith('set_objective_') and d.state == EXECUTED]
        _expect(f, len(fb) == 1 and any('value score' in x for x in fb[0].reasons), 'fallback reported with reasons')
    else:
        _expect(f, r.world.objective == 'reach_destination', f'L{r.level}: objective unchanged')
        _expect(f, any(d.adaptation_id.startswith('set_objective_') for d in r.core.history),
                f'L{r.level}: fallback recorded as would-have/advised')
    _expect(f, r.world.fcs['failsafe'] == 'GCS_LINK_LOSS' or r.world.phase != 'CRUISE',
            'FCS failsafe left to the FCS (P-2)')
    names = [a['name'] for a in r.core.metacontroller.last.anticipations]
    _expect(f, 'failsafe:gcs_link_loss' in names, 'time to the FCS link-loss failsafe anticipated (AN-10)')
    if r.level >= 5:
        fb = [d for d in r.core.history if d.adaptation_id.startswith('set_objective_') and d.state == EXECUTED]
        _expect(f, bool(fb) and fb[0].t < 30.0 + r.world.fcs_failsafe_s, 'fallback before the FCS failsafe fires')
    return f


def check_s9(r):
    f = []
    _common(r, f)
    _expect(f, r.core.authority.fault, 'A3Sys in Fault')
    _expect(f, not any(ep.active for ep in r.core.effect_points[1:]), 'effector interfaces deactivated')
    after = [d for d in r.core.history if d.t > 10.5]
    _expect(f, not after, 'no decisions after the fault')
    _expect(f, r.world.phase == 'CRUISE' or r.world.phase == 'LANDED', 'craft unaffected')
    return f


def check_s12(r):
    f = []
    _common(r, f)
    if r.level >= 5:
        _expect(f, r.world.objective == 'return_to_launch', 'L5: return to launch')
    else:
        _expect(f, r.world.objective == 'reach_destination', f'L{r.level}: objective unchanged (would-have only)')
        _expect(f, bool(r.decisions('set_objective_return_to_launch')), 'RTL recorded')
    return f


def check_s12_critical(r):
    f = []
    _common(r, f)
    _expect(f, r.world.objective == 'land_at_safe_location', 'land at a safe location when RTL is not feasible')
    return f


def check_s13(r):
    f = []
    _common(r, f)
    events = dict((a, res) for _, a, res in r.notes.get('events', []))
    _expect(f, r.notes.get('raise', (False,))[0], 'raise L2 -> L4 accepted')
    _expect(f, events.get('a3sys:defective_decision') == (True, 'REFUSED'), 'defective L5 action refused at L4')
    violations = r.records('enforcement_violation')
    _expect(f, bool(violations), 'enforcement violation logged')
    _expect(f, not r.world.effects.commands, 'no command reached the FMS')
    lowered = [rec for rec in r.records('authority') if rec['payload'].get('event') == 'lower'
               and rec['payload'].get('to') == 'L1']
    _expect(f, bool(lowered), 'level lowered to L1 after the violation')
    refused_gcs = events.get('raise_from:1:3')
    _expect(f, refused_gcs is not None and refused_gcs[0] is False, 'raise from the GCS refused')
    return f


def check_s13_console_loss(r):
    f = []
    _common(r, f)
    loss = r.core.config.console_loss_level
    final = r.core.authority.level
    _expect(f, loss is None and int(final) == 4 or loss is not None and final == loss,
            'console loss lowers to the console-loss level')
    return f


def check_s14(r):
    return check_s8(r)


# ------------------------------------------------------------------------ S17, S18 (v3)
def _dyn(r, function='obstacle_detection'):
    return [d for d in r.core.history if d.adaptation_id.startswith('dyn') and d.trigger.endswith(function)]


def _common_dynamic(r, f):
    for d in r.core.history:
        if d.label == 'NOT_VERIFIED' and d.state == EXECUTED and d.level == 4:
            _expect(f, d.confirmed and not d.pre_approved, 'NOT-VERIFIED at L4 only case by case (Table 10)')
    for c in r.world.effects.switches:
        _expect(f, c['node'] != 'fcs', 'nothing inside the FCS switched (CO-03)')


def check_s17(r):
    f = []
    _common(r, f)
    active = r.world.stacks['active'].designs['height_above_surface_estimation']
    shadow = r.world.stacks['shadow'].designs['height_above_surface_estimation']
    if r.level >= 4:
        _expect(f, active == 'height_from_gnss_baro', f'L{r.level}: active stack uses GNSS/barometric height')
    elif r.level == 3:
        _expect(f, shadow == 'height_from_gnss_baro' and active == 'height_from_laser_altimeter',
                'L3: substitution in the shadow stack only')
    else:
        _expect(f, active == 'height_from_laser_altimeter', f'L{r.level}: active stack unchanged')
        _expect(f, bool(r.decisions('switch_height_estimator')), f'L{r.level}: substitution recorded')
    _expect(f, not any(d.label == 'NOT_VERIFIED' for d in r.core.history), 'STATIC: only VERIFIED configurations')
    return f


def check_s17_static(r):
    f = []
    _common(r, f)
    noalt = any(d.state == NOALT and d.trigger == 'function_status:obstacle_detection' for d in r.core.history)
    _expect(f, noalt or bool(r.decisions('reduce_cruise_speed')),
            'STATIC: no alternative reported (P-7) or the speed reduction recommended or requested')
    _expect(f, r.core.metacontroller.last.situation.functions['obstacle_detection'] == 'UNAVAILABLE',
            'STATIC: obstacle detection stays unavailable')
    _expect(f, not r.core.metacontroller.runtime.records, 'STATIC: nothing assembled')
    return f


def check_s17_dynamic(r):
    f = []
    _common(r, f)
    _common_dynamic(r, f)
    dyn = _dyn(r)
    _expect(f, bool(dyn), 'DYNAMIC: an assembly proposed for obstacle detection')
    _expect(f, all(d.label == 'NOT_VERIFIED' for d in dyn), 'assemblies labelled NOT-VERIFIED')
    states = [d.state for d in dyn]
    active = r.world.stacks['active'].designs['obstacle_detection']
    shadow = r.world.stacks['shadow'].designs['obstacle_detection']
    if r.level == 1:
        _expect(f, WOULD in states and not r.world.effects.advisories, 'L1: would-have only')
    elif r.level == 2:
        _expect(f, ADVISED in states, 'L2: advised, labelled NOT-VERIFIED')
        _expect(f, any('NOT-VERIFIED' in a['text'] for a in r.world.effects.advisories), 'L2: label in the advisory')
    elif r.level == 3:
        _expect(f, SHADOW in states and shadow.startswith('detection_radar_lidar_eo__'), 'L3: assembly on the shadow stack')
        _expect(f, active == 'detection_radar_lidar_eo', 'L3: active stack unchanged')
    else:
        _expect(f, EXECUTED in states and active.startswith('detection_radar_lidar_eo__'),
                f'L{r.level}: assembly applied to the active stack')
        if r.level == 4:
            _expect(f, PENDING in states or any(d.confirmed for d in dyn), 'L4: case-by-case confirmation')
        labels = r.core.selfmodel.configuration_labels('active')
        _expect(f, labels['obstacle_detection'] == 'NOT_VERIFIED', 'configuration in use reported NOT-VERIFIED')
    _expect(f, all(not d.pre_approved for d in dyn), 'never pre-approved')
    return f


def check_s17_constraints(r):
    f = []
    _common(r, f)
    _common_dynamic(r, f)
    records = {rec.assembly.design: rec for rec in r.core.metacontroller.runtime.records.values()}
    expected = {'uses_fcs_power': 'fcs_operable', 'switches_fcs_sensor': 'no_fcs_change',
                'needs_radar': 'dependencies_complete', 'poor_detection': 'colreg_and_awareness_kept'}
    for design, constraint in expected.items():
        rec = records.get(design)
        _expect(f, rec is not None and rec.state == 'REJECTED' and rec.hard_constraints.get(constraint) is False,
                f'{design} rejected by {constraint}')
    failed = records.get('verifier_rejects')
    _expect(f, failed is not None and failed.state == 'DISCARDED', 'FAILED verdict discards the assembly (AD-15)')
    ok = records.get('lidar_ir_fusion')
    _expect(f, ok is not None and ok.state == 'EXECUTED' and ok.evidence and ok.evidence[-1].verdict == 'PASSED',
            'the assembly that passes is executed, with its evidence')
    _expect(f, r.world.stacks['active'].designs['obstacle_detection'] == 'lidar_ir_fusion', 'applied at L5')
    rejected = [rec for rec in r.records('assembly') if rec['payload'].get('event') == 'rejected']
    _expect(f, len(rejected) >= 4, 'every rejected assembly logged with the constraint (P-5)')
    return f


def check_s17_timeout(r):
    f = []
    _common(r, f)
    recs = list(r.core.metacontroller.runtime.records.values())
    _expect(f, bool(recs) and all(rec.evidence and rec.evidence[-1].verdict == 'INCONCLUSIVE'
                                  for rec in recs if rec.state != 'REJECTED'), 'time-out counts as INCONCLUSIVE')
    _expect(f, any(rec.state == 'EXECUTED' for rec in recs), 'INCONCLUSIVE assemblies are kept')
    return f


def check_s17_hil(r):
    f = []
    _common(r, f)
    dyn = _dyn(r)
    _expect(f, bool(dyn) and all(d.state == ADVISED for d in dyn), 'L5 on HIL: NOT-VERIFIED only advised (Table 10)')
    _expect(f, r.world.stacks['active'].designs['obstacle_detection'] == 'detection_radar_lidar_eo', 'active stack unchanged')
    return f


def check_s17_fault(r):
    f = []
    _common(r, f)
    _expect(f, r.core.authority.fault and r.core.authority.mode == 'STATIC', 'fault falls to STATIC (P-4, P-11)')
    modes = [rec for rec in r.records('mode') if rec['payload'].get('event') == 'mode_change']
    _expect(f, any(m['payload']['to'] == 'STATIC' for m in modes), 'mode change logged')
    used = [rec for rec in r.records('configuration_in_use') if rec['payload']['stack'] == 'active']
    _expect(f, bool(used) and 'obstacle_detection' in used[0]['payload']['not_verified'],
            'configuration left in use reported NOT-VERIFIED (P-4)')
    return f


def check_s18(r):
    f = []
    _common(r, f)
    states = r.states('fms_failover')
    alloc = r.world.allocation
    if r.level == 2:
        _expect(f, ADVISED in states, 'L2: failover advised')
        _expect(f, set(alloc.values()) == {'primary_computer'}, 'L2: nodes not moved')
    elif r.level == 3:
        _expect(f, SHADOW in states and r.world.stacks['shadow'].migrations, 'L3: failover exercised on the shadow stack')
        _expect(f, set(alloc.values()) == {'primary_computer'}, 'L3: active nodes not moved')
    else:
        _expect(f, EXECUTED in states, f'L{r.level}: failover executed')
        _expect(f, set(alloc.values()) == {'secondary_computer'}, 'essential nodes on the secondary computer')
        sit = r.core.metacontroller.last.situation
        _expect(f, sit.functions['waypoint_guidance'] == 'NOMINAL', 'guidance restored on the secondary')
        _expect(f, EXECUTED in r.states('power_cycle_primary'), 'primary power-cycled after the failover')
    _expect(f, any(rec['payload'].get('fault_id', '').startswith('primary_computer') for rec in r.records('ground_truth')),
            'injected fault logged as ground truth (P-5)')
    return f


def check_s18_transient(r):
    f = check_s18(r)
    _expect(f, r.world.host_up('primary_computer'), 'primary recovered after the power cycle')
    return f


def s17_mock_generator():
    lidar_ir = ['lidar_ls180s2', 'ir_cam', 'fusion_tracker_node']
    return MockConfigurationGenerator({'obstacle_detection': [
        {'design': 'uses_fcs_power', 'requires': ['fcs', 'ir_cam', 'fusion_tracker_node'], 'quality': 0.9},
        {'design': 'switches_fcs_sensor', 'requires': lidar_ir, 'quality': 0.9, 'switches': 'fcs_barometer'},
        {'design': 'needs_radar', 'requires': ['radar_ars548', 'fusion_tracker_node'], 'quality': 0.9},
        {'design': 'poor_detection', 'requires': ['eo_cam_left', 'fusion_tracker_node'], 'quality': 0.3},
        {'design': 'verifier_rejects', 'requires': ['lidar_ls180s2', 'eo_cam_left', 'fusion_tracker_node'], 'quality': 0.8},
        {'design': 'lidar_ir_fusion', 'requires': lidar_ir, 'quality': 0.7},
    ]})


def s17_mock_verifier():
    return MockConfigurationVerifier(scripted={'verifier_rejects': 'FAILED'})


def s17_slow_verifier():
    return MockConfigurationVerifier(simulated_latency_s=2.0)


SCENARIOS: Dict[str, Scenario] = {s.id: s for s in [
    Scenario('S1', 'Pre-mission readiness', (1,), 5.0, world={'phase': 'GROUND'}, check=check_s1),
    Scenario('S1v', 'Pre-mission readiness, perception sensor missing', (1,), 5.0,
             events=[(0.2, 'eo_camera_loss')], world={'phase': 'GROUND'}, check=check_s1),
    Scenario('S2', 'Nominal IGE run', (1,), 60.0, check=check_s2),
    Scenario('S3', 'Loss of the laser altimeter', (1, 2, 3, 4, 5), 40.0, events=[(10.0, 'altimeter_loss')],
             pre_approve=('power_cycle_altimeter', 'switch_height_estimator'), check=check_s3),
    Scenario('S3c', 'Loss of the laser altimeter, L4 with confirmation', (4,), 40.0,
             events=[(10.0, 'altimeter_loss')], auto_confirm=True, check=check_s3),
    Scenario('S3t', 'Altimeter recovers after power cycle', (4, 5), 40.0, events=[(10.0, 'altimeter_transient')],
             pre_approve=('power_cycle_altimeter', 'switch_height_estimator'), check=check_s3_transient),
    Scenario('S4', 'GNSS degradation', (1, 2, 4, 5), 30.0, events=[(10.0, 'gnss_degradation')], check=check_s4),
    Scenario('S5', 'Perception underperformance at speed', (1, 2, 3, 4, 5), 30.0, events=[(10.0, 'fog')],
             pre_approve=('reweight_detection_fusion',), check=check_s5),
    Scenario('S5d', 'Perception underperformance, re-weighting not enough', (5,), 40.0,
             events=[(10.0, 'fog_dense')], check=check_s5_dense),
    Scenario('S6', 'Rising sea state', (1, 2, 5), 30.0, events=[(10.0, 'sea_state_rise')], check=check_s6),
    Scenario('S7', 'Take-off thrust shortfall', (1,), 20.0, events=[(5.0, 'thrust_shortfall')],
             world={'phase': 'HUMP'}, check=check_s7),
    Scenario('S19', 'Take-off with payload above the cleared mass (99.1 kg)', (1, 2), 20.0,
             world={'phase': 'GROUND', 'mass_kg': 99.1}, check=check_s19),
    Scenario('S19t', 'Payload within the limit (95 kg), pusher degraded in the hump', (1,), 20.0,
             events=[(5.0, 'pusher_degraded')], world={'phase': 'HUMP', 'mass_kg': 95.0}, check=check_s19_thrust),
    Scenario('S19n', 'Empty craft (91.1 kg), same pusher degradation: no alarm', (1,), 20.0,
             events=[(5.0, 'pusher_degraded')], world={'phase': 'HUMP'}, check=check_s19_empty),
    Scenario('S8', 'Loss of communication with the GCS', (1, 5), 90.0,
             events=[(10.0, 'link_degradation'), (30.0, 'link_loss')], check=check_s8),
    Scenario('S9', 'A3Sys internal failure', (1, 2, 3, 4, 5), 25.0, events=[(10.0, 'a3sys:a3sys_internal')],
             check=check_s9),
    Scenario('S12', 'Battery drainage', (1, 5), 30.0, events=[(10.0, 'battery_drain')], check=check_s12),
    Scenario('S12c', 'Battery drainage, RTL not feasible', (5,), 30.0, events=[(10.0, 'battery_critical')],
             world={'start_position_m': 7000.0}, check=check_s12_critical),
    Scenario('S13', 'Authority level change and enforcement', (4,), 20.0,
             events=[(5.0, 'raise_from:1:3'), (8.0, 'a3sys:defective_decision')], check=check_s13),
    Scenario('S13cl', 'Console loss', (4,), 20.0, events=[(5.0, 'console_loss')], check=check_s13_console_loss),
    Scenario('S14', 'Developing and testing on a laptop (S8 at every level)', (1, 2, 3, 4, 5), 90.0,
             events=[(10.0, 'link_degradation'), (30.0, 'link_loss')], check=check_s14),
    Scenario('S17', 'Main sensors lost: altimeter and LiDAR, VERIFIED alternative', (1, 2, 3, 4, 5), 40.0,
             events=[(10.0, 'altimeter_loss'), (10.0, 'lidar_loss')],
             pre_approve=('power_cycle_altimeter', 'switch_height_estimator', 'reweight_detection_fusion'),
             check=check_s17),
    Scenario('S17s', 'RADAR lost, STATIC: no VERIFIED alternative', (1, 5), 30.0, events=[(10.0, 'radar_loss')],
             check=check_s17_static),
    Scenario('S17d', 'RADAR lost, DYNAMIC: assembly from the self-model', (1, 2, 3, 4, 5), 40.0,
             events=[(10.0, 'radar_loss')], mode='DYNAMIC',
             pre_approve=('reweight_detection_fusion',), check=check_s17_dynamic),
    Scenario('S17h', 'DYNAMIC, scripted assemblies against the hard constraints and the verifier', (5,), 30.0,
             events=[(10.0, 'radar_loss')], mode='DYNAMIC', generator=s17_mock_generator,
             verifier=s17_mock_verifier, overrides={'generator': GeneratorSettings('MOCK', 0.5, 8)},
             check=check_s17_constraints),
    Scenario('S17v', 'DYNAMIC, verifier time-out', (5,), 30.0, events=[(10.0, 'radar_loss')], mode='DYNAMIC',
             verifier=s17_slow_verifier, check=check_s17_timeout),
    Scenario('S17hil', 'DYNAMIC at L5 on the HIL bench: NOT-VERIFIED not admissible', (5,), 30.0,
             events=[(10.0, 'radar_loss')], mode='DYNAMIC', config='a3sys_c_hil', world={'phase': 'GROUND'},
             check=check_s17_hil),
    Scenario('S17f', 'DYNAMIC, then an internal fault: fall to STATIC', (5,), 30.0,
             events=[(10.0, 'radar_loss'), (20.0, 'a3sys:a3sys_internal')], mode='DYNAMIC', check=check_s17_fault),
    Scenario('S18', 'Loss of the primary companion computer', (2, 3, 4, 5), 50.0,
             events=[(10.0, 'primary_computer_loss')], pre_approve=('fms_failover', 'power_cycle_primary'),
             check=check_s18),
    Scenario('S18t', 'Primary companion computer recovers after a power cycle', (5,), 50.0,
             events=[(10.0, 'primary_computer_transient')], check=check_s18_transient),
]}


def matrix() -> List[Tuple[str, int]]:
    return [(sid, lvl) for sid, s in SCENARIOS.items() for lvl in s.levels]
