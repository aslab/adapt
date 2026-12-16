# ASLab-UPM - A3Sys v3 - A-1 mockups: the A3Sys Operator Console, driven headless (BSD-3-Clause)
import asyncio
import importlib.util

import pytest

# Not pytest.importorskip: under ROS 2 Lyrical the launch_testing pytest plugin imports every
# test module while collecting, and a module-level skip there aborts the collection of the
# whole test folder. A skip mark keeps the other modules collected.
HAVE_TEXTUAL = importlib.util.find_spec('textual') is not None
pytestmark = pytest.mark.skipif(not HAVE_TEXTUAL, reason='textual is not installed')

if HAVE_TEXTUAL:
    from a3sys_airship_mockups.console import AirShipConsole
    from a3sys_airship_mockups.runtime import INJECTABLE, AirShipRuntime


def drive(keys_and_pauses, speed=20, **runtime):
    rt = AirShipRuntime(log=False, **runtime)

    async def main():
        app = AirShipConsole(rt, speed=speed)
        async with app.run_test(size=(180, 50)) as pilot:
            await pilot.pause(0.3)
            for item in keys_and_pauses:
                if isinstance(item, str):
                    await pilot.press(item)
                else:
                    await pilot.pause(item)
    asyncio.run(main())
    return rt


def test_altimeter_loss_at_l5_switches_height_estimator():
    assert INJECTABLE[0] == 'altimeter_loss'
    rt = drive(['plus'] * 4 + [0.2, 'enter', 1.5])
    assert rt.level == 5
    assert rt.world.components['laser_altimeter']['fault'] == 'permanent'
    assert any(d.adaptation_id == 'power_cycle_altimeter' and d.state == 'EXECUTED' for d in rt.core.history)
    assert rt.core.selfmodel.configuration['active']['height_above_surface_estimation'] == 'height_from_lidar'


def test_l4_confirmation_from_the_console():
    rt = drive(['plus'] * 3 + ['enter', 1.0, 'y', 0.2, 'y', 1.0, 'y', 0.3])
    assert rt.level == 4
    assert any(d.adaptation_id == 'power_cycle_altimeter' and d.state == 'EXECUTED' for d in rt.core.history)


def test_scenario_events_mode_and_pause():
    rt = drive(['m', 'space', 0.3], speed=1, scenario='S8')
    assert rt.scenario.id == 'S8'
    assert rt.mode == 'DYNAMIC'
    assert rt.t < 5.0                       # paused before the first scenario event (10 s)
    assert rt.level == 1


def test_s8_link_loss_at_l5_changes_the_objective():
    rt = drive(['plus'] * 4 + [3.5], scenario='S8')          # x20: about 70 s simulated
    assert rt.t > 45.0
    assert not rt.world.link['connected']
    assert rt.world.objective in ('return_to_last_connected_waypoint', 'land_in_place')


def test_pre_approve_without_a_scenario_list_and_at_l4():
    rt = drive(['plus'] * 3 + ['a', 'enter', 1.5], scenario='S8')          # S8 names no pre-approvals
    assert 'power_cycle_altimeter' in rt.core.metacontroller.pre_approved
    assert any(d.adaptation_id == 'power_cycle_altimeter' and d.state == 'EXECUTED' for d in rt.core.history)


def test_stale_bus_injected_at_l5_does_not_stop_the_console():
    from a3sys_airship_mockups.runtime import AirShipRuntime
    rt = AirShipRuntime(log=False, scenario='S8')
    rt.set_level(5)
    rt.advance(59.0)                  # a GCS summary falls due while the bus is stale
    assert rt.inject('a3sys:stale_bus')
    rt.advance(30.0)
    assert rt.level == 1              # lowered by the guard, not crashed


def test_remove_the_highlighted_fault_with_r():
    rt = drive(['enter', 0.5, 'r', 1.5])
    assert rt.active_faults == []
    assert rt.world.components['laser_altimeter']['healthy']
    assert rt.core.metacontroller.last.situation.components['laser_altimeter'] == 'AVAILABLE'
    assert any(text == 'removed altimeter_loss' for _, text in rt.messages)


def test_remove_a_fault_that_is_not_active():
    rt = drive(['r', 0.2])
    assert any(text == 'altimeter_loss not removed: it is not active' for _, text in rt.messages)
