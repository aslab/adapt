# ASLab-UPM - A3Sys v3 - MyRobot example: the operation console, driven headless (BSD-3-Clause)
import asyncio
import importlib.util

import pytest

# Not pytest.importorskip: under ROS 2 Lyrical the launch_testing pytest plugin imports every
# test module while collecting, and a module-level skip there aborts the collection of the
# whole test folder. A skip mark keeps the other modules collected.
HAVE_TEXTUAL = importlib.util.find_spec('textual') is not None
pytestmark = pytest.mark.skipif(not HAVE_TEXTUAL, reason='textual is not installed')

if HAVE_TEXTUAL:
    from a3sys_myrobot_mockups.console import MyRobotConsole, route_bar
    from a3sys_myrobot_mockups.runtime import INJECTABLE, MyRobotRuntime


def drive(keys_and_pauses, speed=20, **runtime):
    rt = MyRobotRuntime(log=False, **runtime)

    async def main():
        app = MyRobotConsole(rt, speed=speed)
        async with app.run_test(size=(170, 48)) as pilot:
            await pilot.pause(0.3)
            for item in keys_and_pauses:
                if isinstance(item, str):
                    await pilot.press(item)
                else:
                    await pilot.pause(item)
    asyncio.run(main())
    return rt


def executed(rt, adaptation_id):
    return any(d.adaptation_id == adaptation_id and d.state == 'EXECUTED' for d in rt.core.history)


def test_lidar_zeros_at_l5_power_cycles_then_uses_the_camera():
    assert INJECTABLE[0] == 'lidar_zeros'
    rt = drive(['plus'] * 4 + [0.2, 'enter', 1.5])
    assert rt.level == 5
    assert rt.world.lidar_fault == 'zeros'
    assert executed(rt, 'power_cycle_lidar') and executed(rt, 'use_camera_scan')
    assert rt.world.designs['active']['navigation'] == 'nav_camera'
    assert rt.world.speed > 0.0                              # navigating again on the camera scan


def test_l4_confirmation_from_the_console():
    rt = drive(['plus'] * 3 + ['enter', 1.0, 'y', 1.0, 'y', 0.5])
    assert rt.level == 4
    assert executed(rt, 'power_cycle_lidar') and executed(rt, 'use_camera_scan')


def test_l1_only_logs_what_it_would_have_done():
    rt = drive(['enter', 1.5])
    assert rt.level == 1
    assert any(d.adaptation_id == 'use_camera_scan' and d.state == 'WOULD_HAVE' for d in rt.core.history)
    assert rt.world.designs['active']['navigation'] == 'nav_lidar'
    assert not rt.world.effects.switches


def test_scenario_events_mode_and_pause():
    rt = drive(['m', 'space', 0.3], speed=1, scenario='R2')
    assert rt.scenario.id == 'R2'
    assert rt.mode == 'DYNAMIC'
    assert rt.t < 5.0                       # paused before the first scenario event (10 s)
    assert rt.level == 1


def test_r3_link_loss_at_l5_sends_the_robot_to_the_safe_waypoint():
    rt = drive(['plus'] * 4 + [2.0], scenario='R3')          # x20: about 40 s simulated
    assert rt.t > 15.0
    assert not rt.world.healthy['operator_link']
    assert rt.world.objective == 'safe_waypoint'


def test_pre_approve_without_a_scenario_list_and_at_l4():
    rt = drive(['plus'] * 3 + ['a', 'enter', 1.5], scenario='R3')          # R3 names no pre-approvals
    assert 'use_camera_scan' in rt.core.metacontroller.pre_approved
    assert executed(rt, 'use_camera_scan')


def test_no_fault_injection_on_the_robot_in_operation():
    rt = MyRobotRuntime('myrobot_soi', log=False)
    assert not rt.inject('lidar_zeros')
    assert rt.world.lidar_fault is None


def test_route_bar_marks_robot_safe_waypoint_and_goal():
    bar = route_bar(200.0, 100.0, 1500.0, columns=16).plain
    assert len(bar) == 16 and bar.endswith('G') and 'S' in bar and 'R' in bar
    assert bar.index('S') < bar.index('R')


def test_remove_the_highlighted_fault_with_r():
    rt = drive(['enter', 0.5, 'r', 1.5])
    assert rt.active_faults == []
    assert rt.world.lidar_fault is None
    assert rt.core.metacontroller.last.situation.components['lidar'] == 'AVAILABLE'
    assert any(text == 'removed lidar_zeros' for _, text in rt.messages)


def test_remove_a_fault_that_is_not_active():
    rt = drive(['r', 0.2])
    assert any(text == 'lidar_zeros not removed: it is not active' for _, text in rt.messages)
