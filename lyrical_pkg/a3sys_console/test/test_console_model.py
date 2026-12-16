# ASLab-UPM - A3Sys v3 - console logic (CN-01..CN-08, P-9, P-10, P-11, C-23)
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from a3sys_console.model import (DYNAMIC, FAULT_COLOUR, LEVEL_COLOURS, NOT_VERIFIED, STATIC,  # noqa: E402
                                 STALE_COLOUR, VERIFIED, ConsoleModel)


def test_no_link_until_first_state():
    m = ConsoleModel()
    b = m.banner(0.0)
    assert b.stale and b.colour == STALE_COLOUR and 'NO LINK' in b.text
    assert m.raise_targets() == []


def test_banner_shows_level_ceiling_deployment():
    m = ConsoleModel()
    m.on_authority(3, 5, 'DEPLOY_M', False, False, 'start-up', 0.0)
    b = m.banner(0.5)
    assert b.text.startswith('L3') and 'ceiling L5' in b.detail and 'DEPLOY_M' in b.detail
    assert b.colour == LEVEL_COLOURS[3]


def test_banner_shows_application_name():
    m = ConsoleModel()
    m.on_authority(1, 5, 'DEPLOY_M', False, False, 'start-up', 0.0, application='myrobot')
    assert m.banner(0.5).detail.startswith('myrobot  |  ceiling L5')
    m.on_authority(1, 5, 'DEPLOY_M', True, False, 'fault: x', 1.0, application='myrobot')
    assert m.banner(1.1).detail.startswith('myrobot')


def test_stale_and_fault_are_distinct():
    m = ConsoleModel()
    m.on_authority(4, 5, 'DEPLOY_M', False, False, '', 0.0)
    assert m.banner(5.0).stale and 'STALE' in m.banner(5.0).text
    m.on_authority(4, 5, 'DEPLOY_M', True, False, 'fault: x', 6.0)
    b = m.banner(6.1)
    assert b.fault and b.colour == FAULT_COLOUR and m.raise_targets() == []


def test_every_change_announced_until_acknowledged():
    m = ConsoleModel()
    m.on_authority(1, 5, 'DEPLOY_M', False, False, '', 0.0)
    assert m.pending_announcement() is None
    m.on_authority(4, 5, 'DEPLOY_M', False, False, 'raise', 1.0)
    m.on_authority(1, 5, 'DEPLOY_M', False, False, 'enforcement violation', 2.0)
    assert m.pending_announcement()['to'] == 4
    m.acknowledge()
    assert m.pending_announcement()['to'] == 1
    m.acknowledge()
    assert m.pending_announcement() is None


def test_raise_within_ceiling_lower_targets():
    m = ConsoleModel()
    m.on_authority(1, 2, 'DEPLOY_SOI', False, False, '', 0.0)
    assert m.raise_targets() == [2]
    assert m.lower_targets() == []
    m.on_authority(2, 2, 'DEPLOY_SOI', False, False, '', 1.0)
    assert m.raise_targets() == [] and m.lower_targets() == [1]


def test_pending_decision_expires_when_not_listed():
    m = ConsoleModel()
    m.on_decision({'decision_id': 'D00001', 'state': 'PENDING_CONFIRMATION'})
    assert len(m.pending()) == 1
    m.on_situation({'pending_ids': ['D00001']})
    assert len(m.pending()) == 1
    m.on_situation({'pending_ids': []})
    assert m.pending() == [] and m.decisions['D00001']['state'] == 'EXPIRED'


# ------------------------------------------------------------------------------- v3
def test_banner_shows_mode_highest_mode_and_fault_injection():
    m = ConsoleModel()
    m.on_authority(3, 5, 'DEPLOY_M', False, False, '', 0.0, mode=DYNAMIC, max_mode=DYNAMIC, fault_injection=True)
    b = m.banner(0.1)
    assert b.text.startswith('L3') and b.text.endswith('DYNAMIC') and b.mode == DYNAMIC
    assert 'highest mode DYNAMIC' in b.detail and 'FAULT INJECTION ENABLED' in b.detail and b.fault_injection
    m.on_authority(1, 2, 'DEPLOY_SOI', False, False, '', 1.0)
    b = m.banner(1.1)
    assert b.text.endswith('STATIC') and 'FAULT INJECTION' not in b.detail and not b.fault_injection


def test_mode_change_is_announced():
    m = ConsoleModel()
    m.on_authority(3, 5, 'DEPLOY_M', False, False, '', 0.0, max_mode=DYNAMIC)
    m.on_authority(3, 5, 'DEPLOY_M', False, False, 'operator', 1.0, mode=DYNAMIC, max_mode=DYNAMIC)
    a = m.pending_announcement()
    assert a['to'] == 3 and a['mode_from'] == STATIC and a['mode_to'] == DYNAMIC


def test_mode_targets_within_highest_mode():
    m = ConsoleModel()
    assert m.mode_targets() == []
    m.on_authority(1, 2, 'DEPLOY_SOI', False, False, '', 0.0, max_mode=STATIC)
    assert m.mode_targets() == []                               # A-1: STATIC only (Table 9)
    m.on_authority(1, 5, 'DEPLOY_M', False, False, '', 1.0, max_mode=DYNAMIC)
    assert m.mode_targets() == [DYNAMIC]
    m.on_authority(1, 5, 'DEPLOY_M', False, False, '', 2.0, mode=DYNAMIC, max_mode=DYNAMIC)
    assert m.mode_targets() == [STATIC]                          # STATIC at any time
    m.on_authority(1, 5, 'DEPLOY_M', True, False, 'fault', 3.0, max_mode=DYNAMIC)
    assert m.mode_targets() == []                                # no DYNAMIC in Fault


def test_scenario_panel_only_with_fault_injection():
    m = ConsoleModel()
    m.on_authority(1, 5, 'DEPLOY_SIL', False, False, '', 0.0, fault_injection=True)
    assert m.scenario_panel()
    m.on_authority(1, 5, 'DEPLOY_HIL', False, False, '', 1.0, fault_injection=False)
    assert not m.scenario_panel()
    m.on_authority(1, 2, 'DEPLOY_SOI', False, False, '', 2.0, fault_injection=True)
    assert not m.scenario_panel()                                # never on A-1 (CO-12)


def test_configurations_view_labels_and_verdicts():
    m = ConsoleModel()
    m.on_situation({'labels': {'active/obstacle_detection': NOT_VERIFIED, 'shadow/obstacle_detection': VERIFIED},
                    'alternatives': {'obstacle_detection': [
                        {'design': 'radar_lidar', 'label': VERIFIED, 'quality': 0.9, 'in_use': False,
                         'feasible': False},
                        {'design': 'radar_lidar__camera_for_radar', 'label': NOT_VERIFIED, 'quality': 0.72,
                         'in_use': True, 'state': 'EXECUTED', 'hard_constraints': {'no_fcs_change': True},
                         'verdict': 'INCONCLUSIVE'}]}})
    (c,) = m.configurations()
    assert c['in_use'] == 'radar_lidar__camera_for_radar' and c['label'] == NOT_VERIFIED
    assert c['shadow_label'] == VERIFIED and [a['design'] for a in c['alternatives']] == ['radar_lidar']
    assert m.not_verified_in_use() == ['obstacle_detection']


def test_subsystems_view_hosts_and_failsafes():
    m = ConsoleModel()
    m.on_situation({'hosts': {'primary_computer': {'status': 'UNAVAILABLE', 'nodes': []},
                              'secondary_computer': {'status': 'NOMINAL', 'nodes': ['ekf', 'planner']}},
                    'anticipations': [('failsafe:gcs_link_loss', True, 'in 12 s'), ('energy', False, '')]})
    s = m.subsystems()
    assert s['hosts']['secondary_computer']['nodes'] == ['ekf', 'planner']
    assert s['failsafes'] == [{'name': 'gcs_link_loss', 'threat': True, 'detail': 'in 12 s'}]
