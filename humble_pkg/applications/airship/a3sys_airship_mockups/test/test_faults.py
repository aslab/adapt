# ASLab-UPM - A3Sys v3 - A-1 mockups: injecting and removing faults (BSD-3-Clause)
from a3sys_airship_mockups import harness
from a3sys_airship_mockups.scenarios import Scenario
from a3sys_airship_mockups.sim import AIG_NODES, COMPONENT_FAULTS, FAULTS, ONE_OFF, MockupWorld


def test_every_fault_injected_alone_can_be_removed_except_one_off_events():
    for fault in FAULTS:
        w = MockupWorld()
        before = (dict(w.env), dict(w.link), w.thrust_available, w.radar_ir_range_m,
                  {c: dict(v) for c, v in w.components.items()})
        assert w.inject(fault), fault
        if fault in ONE_OFF:
            assert fault not in w.active_faults and not w.inject('clear:' + fault)
            continue
        assert w.active_faults == [fault], fault
        assert w.inject('clear:' + fault), fault
        assert w.active_faults == [], fault
        after = (dict(w.env), dict(w.link), w.thrust_available, w.radar_ir_range_m,
                 {c: dict(v) for c, v in w.components.items()})
        assert after == before, fault


def test_removing_a_fault_that_is_not_active_fails():
    w = MockupWorld()
    assert not w.clear('fog')
    assert not w.inject('clear:altimeter_loss')
    assert not w.inject('clear:no_such_fault')


def test_exclusive_faults_and_link_restore():
    w = MockupWorld()
    w.inject('fog')
    w.inject('fog_dense')
    assert w.active_faults == ['fog_dense']
    w.inject('link_degradation')
    w.inject('link_loss')
    w.inject('link_restore')
    assert w.active_faults == ['fog_dense']
    w.inject('altimeter_loss')
    w.inject('altimeter_transient')                   # the same component: the last fault holds
    assert w.active_faults == ['altimeter_transient', 'fog_dense']


def test_power_cycle_ends_a_transient_component_fault():
    w = MockupWorld()
    w.inject('altimeter_transient')
    comp = COMPONENT_FAULTS['altimeter_transient'][0]
    assert w.switch(AIG_NODES[comp], True, True, level_stamp=4)
    assert w.active_faults == []


def test_removal_restores_the_values_of_the_scenario_world():
    w = MockupWorld(thrust_available_n=450.0)
    w.inject('thrust_shortfall')
    w.clear('thrust_shortfall')
    assert w.thrust_available == 450.0


def test_scripted_removal_is_ground_truth_and_a3sys_sees_the_altimeter_again():
    scenario = Scenario('Sx', 'altimeter lost, then repaired', (1,), 40.0,
                        events=[(5.0, 'altimeter_loss'), (20.0, 'clear:altimeter_loss')])
    run = harness.run(scenario, 1)
    faults = [rec['payload']['fault_id'] for rec in run.records('ground_truth')]
    assert faults == ['altimeter_loss', 'clear:altimeter_loss']
    assert run.core.metacontroller.last.situation.components['laser_altimeter'] == 'AVAILABLE'
