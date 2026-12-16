# ASLab-UPM - A3Sys v3 - generic mockup harness on the neutral demo system (BSD-3-Clause)
"""The harness runs any application's world: here a minimal world of the demo system of
a3sys/test/fixtures (sensor_a on a switchable power node, a computer and an actuator)."""
import os

import pytest

from a3sys_mockups import harness

DEMO_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                           'a3sys', 'test', 'fixtures', 'config')
pytestmark = pytest.mark.skipif(not os.path.isdir(DEMO_CONFIG), reason='a3sys source tree not available')


class DemoWorld:
    """Implements harness.World: sensor_a fails on 'sensor_a_transient' until power cycled."""

    def __init__(self, seed=0):
        self.t = 0.0
        self.sensor_a_ok = True
        self.switched = []

    def step(self, dt):
        self.t += dt

    def feed(self, core, now):
        ob = core.selfmodel.observers
        for name in ('computer', 'actuator'):
            ob.component_seen(name, True, now)
        if self.sensor_a_ok:
            ob.component_seen('sensor_a', True, now)
        ob.mission({'objective': 'reach_goal', 'phase': 'MOVING'})

    def switch(self, node, power_on, power_cycle, level_stamp, decision_id=''):
        if level_stamp < 4:
            return False
        self.switched.append((node, power_cycle))
        if power_cycle and node == 'node_sensor_a':
            self.sensor_a_ok = True
        return True

    def transports(self, console_inbox):
        return {'console': {'situation': lambda u: None, 'decision': console_inbox.append},
                'advisory': {'advisory': console_inbox.append, 'summary': lambda s: None},
                'hardware': {'switch': self.switch},
                'reconfig': {}, 'objective': {}}

    def inject(self, fault_id):
        if fault_id == 'sensor_a_transient':
            self.sensor_a_ok = False
            return 'sensor_a silent'
        return f'unknown fault {fault_id}'


SCENARIO = harness.Scenario('D1', 'transient sensor fault', (1, 2, 4), 20.0,
                            events=[(4.0, 'sensor_a_transient')], pre_approve=('power_cycle_sensor_a',),
                            config='demo_m')


def _run(level):
    cfg = harness.load(DEMO_CONFIG, SCENARIO.config)
    return harness.run(SCENARIO, level, DemoWorld, cfg)


def test_load_applies_reasoner_and_overrides():
    cfg = harness.load(DEMO_CONFIG, 'demo_m', reasoner='python', reasoning_period_s=2.0)
    assert cfg.reasoner == 'python' and cfg.reasoning_period_s == 2.0 and cfg.application == ''


def test_package_config_root_prefers_environment(monkeypatch):
    monkeypatch.setenv('A3SYS_CONFIG_ROOT', '/x/config')
    assert harness.package_config_root('any_pkg', '/src') == '/x/config'
    monkeypatch.delenv('A3SYS_CONFIG_ROOT')
    assert harness.package_config_root('no_such_package_a3sys', '/src') == '/src'


def test_power_cycle_executed_at_l4():
    r = _run(4)
    assert r.notes['start'][0]
    assert 'EXECUTED' in r.states('power_cycle_sensor_a')
    assert ('node_sensor_a', True) in r.world.switched
    assert r.level_trace[-1][1] == 4


@pytest.mark.parametrize('level', [1, 2])
def test_no_effect_below_l4(level):
    r = _run(level)
    assert r.world.switched == []
    assert 'EXECUTED' not in r.states('power_cycle_sensor_a')


def test_scripted_a3sys_events():
    r = _run(2)
    assert harness.apply_event(r.core, r.world, 'lower:CONSOLE:1') is not None
    assert r.core.authority.level == 1
    assert harness.apply_event(r.core, r.world, 'console_loss') == 'console closed'
