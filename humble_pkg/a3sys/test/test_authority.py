# ASLab-UPM - A3Sys v3 - authority rules (OpsCon v3.0 5.3.1, P-1, P-4, P-6, P-9; AU-01..AU-08)
from a3sys.core.authority import (SOURCE_AUTOMATIC, SOURCE_CONSOLE, AuthorityManager, lower_admissible,
                                  raise_admissible)
from a3sys.core.levels import AuthorityState, AuthorityView, Level, permits

from a3sys_testutil import config

GCS = 1


def manager(clock, name='demo_m', **kw):
    m = AuthorityManager(config(name, **kw), clock)
    m.start()
    return m


def test_permits_is_monotonic_and_fault_blocks_everything():
    for cur in Level:
        for req in Level:
            assert permits(cur, req) == (cur >= req)
            assert permits(cur, req, fault=True) == (req == Level.L0)


def test_raise_and_lower_admissibility():
    assert raise_admissible(Level.L1, Level.L3, Level.L5, SOURCE_CONSOLE, True)
    assert not raise_admissible(Level.L1, Level.L3, Level.L5, GCS, True)
    assert not raise_admissible(Level.L1, Level.L3, Level.L5, SOURCE_CONSOLE, False)
    assert not raise_admissible(Level.L1, Level.L3, Level.L2, SOURCE_CONSOLE, True)
    assert lower_admissible(Level.L4, Level.L1)
    assert not lower_admissible(Level.L4, Level.L0)
    assert not lower_admissible(Level.L2, Level.L3)


def test_raise_only_from_console_confirmed_within_ceiling(clock):
    m = manager(clock)
    assert m.level == Level.L1
    assert not m.request_raise(3, GCS, True)[0]
    assert not m.request_raise(3, SOURCE_CONSOLE, False)[0]
    assert m.request_raise(3, SOURCE_CONSOLE, True)[0]
    assert m.level == Level.L3
    c = manager(clock, 'demo_soi')
    assert not c.request_raise(3, SOURCE_CONSOLE, True)[0]      # ceiling L2 (P-1)
    assert c.request_raise(2, SOURCE_CONSOLE, True)[0]


def test_lower_by_anyone_never_below_l1(clock):
    m = manager(clock)
    m.request_raise(5, SOURCE_CONSOLE, True)
    assert m.request_lower(2, GCS)[0]
    assert m.level == Level.L2
    assert m.request_lower(0, GCS)[0]
    assert m.level == Level.L1


def test_hooks_activate_before_and_deactivate_before_announcement(clock):
    m = manager(clock)
    order = []
    m.add_interface_hooks(lambda lvl: order.append(('activate', int(lvl))),
                          lambda lvl: order.append(('deactivate', int(lvl))))
    m.add_announce_hook(lambda s: order.append(('announce', int(s.level))))
    m.request_raise(4, SOURCE_CONSOLE, True)
    m.request_lower(1, GCS)
    assert order == [('activate', 4), ('announce', 4), ('deactivate', 1), ('announce', 1)]


def test_violation_lowers_to_l1_and_fault_is_sticky(clock):
    m = manager(clock)
    m.request_raise(5, SOURCE_CONSOLE, True)
    m.report_violation('test', 'detail')
    assert m.level == Level.L1
    m.enter_fault('test')
    assert m.fault
    assert not m.request_raise(2, SOURCE_CONSOLE, True)[0]


def test_raise_only_when_at_rest(clock):
    """P-6 with application synonyms: PARKED is IDLE, ARRIVED is COMPLETED, other phases OPERATING."""
    m = manager(clock, 'demo_hil')
    m.set_phase_roles({'PARKED': 'IDLE', 'ARRIVED': 'COMPLETED'})
    m.set_soi_phase('MOVING')
    ok, why = m.request_raise(2, SOURCE_CONSOLE, True)
    assert not ok and 'P-6' in why
    m.set_soi_phase('PARKED')
    assert m.request_raise(2, SOURCE_CONSOLE, True)[0]
    m.set_soi_phase('ARRIVED')
    assert m.request_raise(3, SOURCE_CONSOLE, True)[0]


def test_raise_with_generic_phase_roles_and_no_synonyms(clock):
    """Any application may report the generic roles directly; an unmapped phase is OPERATING."""
    m = manager(clock, 'demo_hil')
    for phase, allowed in (('OPERATING', False), ('MOORED', False), ('IDLE', True)):
        m.set_soi_phase(phase)
        assert m.request_raise(int(m.level) + 1, SOURCE_CONSOLE, True)[0] is allowed, phase
    m.set_soi_phase('COMPLETED')
    assert m.request_raise(int(m.level) + 1, SOURCE_CONSOLE, True)[0]


def test_console_loss_lowers_to_configured_level(clock):
    m = manager(clock, 'demo_hil')
    m.request_raise(4, SOURCE_CONSOLE, True)
    m.console_heartbeat()
    clock.t = 10.0
    m.check_console()
    assert m.level == Level.L2
    m2 = manager(clock, 'demo_m')
    m2.request_raise(4, SOURCE_CONSOLE, True)
    m2.console_heartbeat()
    clock.t = 30.0
    m2.check_console()
    assert m2.level == Level.L4      # unchanged on mock-ups


def test_view_stale_unknown_and_replay():
    v = AuthorityView(stale_after_s=1.0)
    assert v.effective_level(0.0) == Level.L1
    v.update(AuthorityState(level=Level.L5, heartbeat=1), 0.0)
    assert v.effective_level(0.5) == Level.L5
    assert v.effective_level(2.0) == Level.L1
    v.update(AuthorityState(level=Level.L5, heartbeat=0), 2.0)   # out of order: ignored
    assert v.effective_level(2.0) == Level.L1
    v.update(AuthorityState(level=Level.L5, heartbeat=2, replay=True), 2.0)
    assert v.effective_level(2.0) == Level.L0


def test_automatic_source_cannot_raise(clock):
    m = manager(clock)
    assert not m.request_raise(2, SOURCE_AUTOMATIC, True)[0]
