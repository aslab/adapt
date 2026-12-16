# ASLab-UPM - A3Sys v3 - Tank example: the Textual console, driven headless (BSD-3-Clause)
import asyncio
import importlib.util

import pytest

# Not pytest.importorskip: under ROS 2 Lyrical the launch_testing pytest plugin imports every
# test module while collecting, and a module-level skip there aborts the collection of the
# whole test folder. A skip mark keeps the other modules collected.
HAVE_TEXTUAL = importlib.util.find_spec('textual') is not None
pytestmark = pytest.mark.skipif(not HAVE_TEXTUAL, reason='textual is not installed')

if HAVE_TEXTUAL:
    from a3sys_tank.console import TankConsole
    from a3sys_tank.runtime import TankRuntime


def drive(keys_and_pauses, speed=20):
    runtime = TankRuntime(log=False)

    async def main():
        app = TankConsole(runtime, speed=speed)
        async with app.run_test(size=(160, 48)) as pilot:
            await pilot.pause(0.5)
            for item in keys_and_pauses:
                if isinstance(item, str):
                    await pilot.press(item)
                else:
                    await pilot.pause(item)
    asyncio.run(main())
    return runtime


def test_raise_to_l5_and_mpc_failure_switches_to_lqr():
    rt = drive(['plus'] * 4 + ['1', 'e', 1.5])
    assert rt.level == 5
    assert rt.system.active_design == 'control_lqr'
    assert any(d.adaptation_id == 'switch_controller' and d.state == 'EXECUTED' for d in rt.core.history)


def test_l4_confirmation_from_the_console():
    rt = drive(['plus'] * 3 + ['1', 'e', 1.0, 'y', 0.3])
    assert rt.level == 4
    assert rt.system.active_design == 'control_lqr'


def test_manual_selection_and_pause():
    rt = drive(['3', 'u', 'space', 0.3])
    assert rt.system.active_design == 'control_pid'
    t = rt.t
    assert t > 0


def test_repair_from_the_console_is_ground_truth_like_the_injection():
    rt = TankRuntime(log=False)
    logged = []
    rt.core.ground_truth = lambda fault_id, source='world', detail='': logged.append(fault_id)
    assert rt.inject('mpc', 'exception') and rt.inject('mpc', 'repair')
    assert logged == ['mpc:exception', 'mpc:repair']
    assert rt.system.controller('mpc').fault is None
