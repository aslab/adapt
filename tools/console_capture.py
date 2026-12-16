# ASLab-UPM - A3Sys v3 - headless capture of the A3Sys Operator Console (A3Sys-M, A-1) (BSD-3-Clause)
"""Drive the A3Sys Operator Console headless through a scenario and save SVG screenshots at chosen
simulated times (used for the S18 appendix of D7.2). The operator raises the level with the '+' key,
as at the keyboard; the driver owns the simulated clock, so the snapshots are reproducible.

    python tools/console_capture.py OUT LEVEL TIMES [SCENARIO] [pre|nopre] [KEY@T,...]
    python tools/console_capture.py out 5 5,10,14,50 S18
    python tools/console_capture.py out 4 5,10,14,50 S18 nopre y@10,y@14     # confirm at L4

Needs pyyaml and textual. Each SVG can be rendered to PNG with a headless browser, e.g.
    google-chrome --headless=new --window-size=2336,1612 --screenshot=f.png f.html
where f.html wraps the SVG in <body style="margin:0">."""
import asyncio
import json
import os
import sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lyrical_pkg')
sys.path.insert(0, os.path.join(REPO, 'applications/airship/a3sys_airship_mockups'))

from a3sys_airship_mockups import _paths  # noqa: F401,E402
from a3sys_airship_mockups.console import AirShipConsole  # noqa: E402
from a3sys_airship_mockups.runtime import AirShipRuntime  # noqa: E402

OUT = sys.argv[1]
LEVEL = int(sys.argv[2]) if len(sys.argv) > 2 else 5
SHOTS = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [5, 11, 13, 20, 50]
SCEN = sys.argv[4] if len(sys.argv) > 4 else 'S18'
PRE = (sys.argv[5] == 'pre') if len(sys.argv) > 5 else True
KEYS = dict(k.split('@')[::-1] for k in sys.argv[6].split(',')) if len(sys.argv) > 6 else {}   # 'y@11' -> {'11':'y'}
TAG = f'{SCEN.lower()}_L{LEVEL}'
os.makedirs(OUT, exist_ok=True)


async def main():
    rt = AirShipRuntime('a3sys_m', seed=0, scenario=SCEN, log=True)
    assert rt.started, rt.start_message
    app = AirShipConsole(rt, speed=5)
    pilot = None

    async def shoot(name):
        app.refresh_view()
        await pilot.pause()
        app.query_one('#components').scroll_end(animate=False)
        await pilot.pause()
        app.save_screenshot(filename=name, path=OUT)

    async with app.run_test(size=(190, 64)) as p:
        pilot = p
        app._timer.pause()                      # the driver owns the simulated clock
        await pilot.pause()
        for _ in range(LEVEL - 1):
            await pilot.press('plus')
        if LEVEL == 4 and PRE:
            await pilot.press('a')              # pre-approve the scenario's adaptations
        await pilot.pause()
        for t in SHOTS:
            while rt.t + 1e-9 < t:
                rt.advance(rt.dt)
            app.refresh_view()
            await pilot.pause()
            await shoot(f'{TAG}_t{int(t):02d}.svg')
            key = KEYS.get(str(int(t)))
            if key:
                await pilot.press(key)
                app.refresh_view()
                await pilot.pause()
                await shoot(f'{TAG}_t{int(t):02d}_{key}.svg')

    hist = [dict(t=d.t, state=d.state, id=d.adaptation_id or d.kind, design=d.design, objective=d.objective,
                 level=d.level, trigger=d.trigger, values=dict(d.value_changes or {})) for d in rt.core.history]
    sit = rt.core.metacontroller.last.situation
    summary = dict(level=rt.level, t=rt.t, allocation=rt.world.allocation,
                   primary_up=rt.world.host_up('primary_computer'), decisions=hist,
                   messages=list(rt.messages), functions=sit.functions, requirements=sit.requirements,
                   objectives=sit.objectives, values=sit.values, system=sit.system,
                   log=getattr(rt.recorder, 'path', None))
    with open(os.path.join(OUT, f'{TAG}_summary.json'), 'w') as f:
        json.dump(summary, f, indent=1, default=str)
    print(json.dumps(summary, indent=1, default=str))


asyncio.run(main())
