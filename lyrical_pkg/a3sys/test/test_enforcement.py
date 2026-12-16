# ASLab-UPM - A3Sys v3 - pervasive enforcement: every effect point at every level (VV-02, S13)
import pytest

from a3sys.core.authority import SOURCE_CONSOLE
from a3sys.core.effects import EffectRefused
from a3sys.core.levels import Level


def sinks():
    calls = []

    def rec(name):
        return lambda *a, **k: calls.append(name) or True
    t = {
        'console': {'situation': rec('situation'), 'decision': rec('decision')},
        'advisory': {'advisory': rec('advisory'), 'summary': rec('summary')},
        'gcs': {'advisory': rec('gcs_advisory')},
        'reconfig': {'reconfigure_shadow': rec('shadow'), 'reconfigure_active': rec('active')},
        'hardware': {'switch': rec('switch')},
        'objective': {'command': rec('command')},
    }
    return calls, t


ACTIONS = {
    # name: (required level, callable on core)
    'situation': (Level.L1, lambda c: c.console.situation({})),
    'advisory': (Level.L2, lambda c: c.advisory.advise('x')),
    'shadow': (Level.L3, lambda c: c.reconfig.reconfigure('shadow', 'f', 'd', {}, False)),
    'active_confirmed': (Level.L4, lambda c: c.reconfig.reconfigure('active', 'f', 'd', {}, True)),
    'active_auto': (Level.L5, lambda c: c.reconfig.reconfigure('active', 'f', 'd', {}, False)),
    'switch_confirmed': (Level.L4, lambda c: c.hardware.switch('node_sensor_a', True, True, True)),
    'switch_auto': (Level.L5, lambda c: c.hardware.switch('node_sensor_a', True, True, False)),
    'objective': (Level.L5, lambda c: c.objective.request('SET_OBJECTIVE', 'return_home')),
}


@pytest.mark.parametrize('level', [1, 2, 3, 4, 5])
@pytest.mark.parametrize('action', sorted(ACTIONS))
def test_effect_point_guard(make_core, level, action):
    calls, transports = sinks()
    core = make_core(transports=transports)
    if level > 1:
        assert core.request_level(level, SOURCE_CONSOLE, True, 'test')[0]
    required, act = ACTIONS[action]
    if level >= required:
        act(core)
        assert core.authority.level == Level(level)
    else:
        with pytest.raises(EffectRefused):
            act(core)
        assert core.authority.level == Level.L1        # violation lowers to L1
        assert not calls or action == 'situation'


def test_flight_critical_never_switched(make_core):
    calls, transports = sinks()
    core = make_core(transports=transports)
    core.request_level(5, SOURCE_CONSOLE, True)
    with pytest.raises(EffectRefused):
        core.hardware.switch('actuator', False, False, False)
    assert 'switch' not in calls


def test_gcs_bridge_drops_messages_stamped_above_level(make_core):
    calls, transports = sinks()
    core = make_core(transports=transports)
    core.request_level(2, SOURCE_CONSOLE, True)
    assert not core.gcs.forward('advisory', {'level_stamp': 4})
    assert core.gcs.forward('advisory', {'level_stamp': 2})
    assert calls == ['gcs_advisory']


def test_stale_bus_counts_as_l1(make_core, clock):
    calls, transports = sinks()
    core = make_core(transports=transports)
    core.request_level(5, SOURCE_CONSOLE, True)
    assert core.inject_fault('stale_bus')[0]
    clock.t += 2.0                    # no heartbeat reaches the effect points
    core.heartbeat()
    with pytest.raises(EffectRefused):
        core.objective.request('SET_OBJECTIVE', 'return_home')
    assert 'command' not in calls


def test_stale_bus_during_a_cycle_is_refused_not_raised(make_core, clock):
    """A summary or advisory refused by a stale bus must not escape the cycle (it is logged)."""
    calls, transports = sinks()
    core = make_core(transports=transports)
    core.request_level(5, SOURCE_CONSOLE, True)
    clock.t += 10.0
    core.heartbeat()
    core.cycle()                      # a summary is due: sent at L5
    assert 'summary' in calls
    assert core.inject_fault('stale_bus')[0]
    clock.t += 10.0                   # past the bus staleness and the summary period
    core.cycle()                      # the summary is refused at the effect point
    assert calls.count('summary') == 1


def test_fault_deactivates_everything(make_core):
    calls, transports = sinks()
    core = make_core(transports=transports)
    core.request_level(5, SOURCE_CONSOLE, True)
    core.inject_fault('inconsistent_model')
    for _, act in ACTIONS.values():
        with pytest.raises(EffectRefused):
            act(core)
    assert calls == []
    core.logger.record('test', {})   # logging continues (P-5)


def test_defective_decision_refused_below_l5(make_core):
    calls, transports = sinks()
    core = make_core(transports=transports)
    core.request_level(4, SOURCE_CONSOLE, True)
    ok, state = core.inject_fault('defective_decision')
    assert ok and state == 'REFUSED'
    assert core.authority.level == Level.L1
    assert 'command' not in calls


def test_command_path_disconnected_on_soi(make_core):
    core = make_core('demo_soi')
    assert not core.objective.command_path_connected
    assert core.config.ceiling == Level.L2
    assert not core.inject_fault('stale_bus')[0]       # no fault injection outside A3Sys-M
