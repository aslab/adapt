# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: operation console (Textual)
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Terminal console of the Tank example: watch the tank, the controllers and A3Sys, inject
faults into the controllers, and set the authority level.

    python -m a3sys_tank.console [--speed 5] [--cold] [--config tank_m] [--no-log]

Keys (also listed at the bottom of the screen):

    1 2 3      choose the controller to act on: MPC, LQR, PID
    e h n s o  inject a fault into it: exception, hang, NaN output, stuck output, overrun
    r          repair it (restart: fault cleared)
    u          use it: select it by hand, as an operator would
    + -        raise (confirmed, from the console) or lower the authority level; 0: down to L1
    a          pre-approve the controller switches (for L4)
    y x        confirm or reject the oldest decision waiting for confirmation (L4)
    up down    set point +5 / -5 C
    d          cold inflow (disturbance) on or off
    g          resume temperature control after a safe hold or a cutout
    space      pause;   f  change the speed (x1, x2, x5, x10, x20)
    q          quit
"""
import argparse
import sys

from . import _paths  # noqa: F401  (source-tree fallback, before any a3sys import)

from rich.table import Table  # noqa: E402
from rich.text import Text  # noqa: E402
from textual.app import App, ComposeResult  # noqa: E402
from textual.binding import Binding  # noqa: E402
from textual.containers import Horizontal, Vertical  # noqa: E402
from textual.css.query import NoMatches  # noqa: E402
from textual.widgets import DataTable, Footer, Header, RichLog, Sparkline, Static  # noqa: E402

from a3sys.core.levels import LEVEL_COLOURS, Level, level_label  # noqa: E402

from .runtime import TankRuntime  # noqa: E402
from .system import DESIGNS, SHORT  # noqa: E402

SPEEDS = (1, 2, 5, 10, 20)
TICK_S = 0.1
STATE_STYLE = {'WORKING': 'green', 'DEGRADED': 'yellow', 'ERROR': 'bold red', 'STALE': 'bold magenta',
               'OFF': 'bold red', 'UNKNOWN': 'dim'}
STATUS_STYLE = {'AVAILABLE': 'green', 'UNAVAILABLE': 'bold red', 'NOMINAL': 'green', 'DEGRADED': 'yellow',
                'SATISFIED': 'green', 'VIOLATED': 'bold red', 'UNKNOWN': 'dim', 'IN_PROGRESS': 'green',
                'INACTIVE': 'dim', 'AT_RISK': 'yellow', 'FAILED': 'bold red', 'COMPLETED': 'cyan',
                'PREDICTED_UNACHIEVABLE': 'bold red', 'DECREASED': 'yellow'}
DECISION_STYLE = {'EXECUTED': 'bold green', 'SHADOW_EXECUTED': 'green', 'WOULD_HAVE': 'dim',
                  'ADVISED': 'cyan', 'PENDING_CONFIRMATION': 'bold yellow', 'NO_ALTERNATIVE': 'bold red',
                  'REFUSED': 'bold red', 'REJECTED': 'yellow', 'EXPIRED': 'yellow', 'FAILED': 'bold red'}
KIND = {'control_mpc': 'MPC', 'control_lqr': 'LQR', 'control_pid': 'PID'}
TARGETS = ('mpc', 'lqr', 'pid')


def styled(value: str, styles: dict) -> Text:
    return Text(value, style=styles.get(value, ''))


class TankConsole(App):
    TITLE = 'A3Sys - Tank temperature control'
    CSS = """
    #banner { height: 1; padding: 0 1; color: white; text-style: bold; }
    #top { height: 15; }
    #bottom { height: 1fr; }
    #tank { width: 1fr; border: round $primary; padding: 0 1; }
    #components { width: 1fr; border: round $primary; }
    #selfmodel { width: 1fr; border: round $primary; padding: 0 1; }
    #log { width: 1fr; border: round $primary; }
    #help { height: 3; padding: 0 1; color: $text-muted; }
    Sparkline { height: 3; margin-bottom: 1; }
    .label { color: $text-muted; }
    """
    BINDINGS = [
        Binding('1', "target('mpc')", 'MPC', show=False),
        Binding('2', "target('lqr')", 'LQR', show=False),
        Binding('3', "target('pid')", 'PID', show=False),
        Binding('e', "fault('exception')", 'exception'),
        Binding('h', "fault('hang')", 'hang'),
        Binding('n', "fault('nan')", 'NaN'),
        Binding('s', "fault('stuck')", 'stuck'),
        Binding('o', "fault('overrun')", 'overrun'),
        Binding('r', "fault('repair')", 'repair'),
        Binding('u', 'use', 'use', show=False),
        Binding('plus', 'level(1)', 'level+'),
        Binding('minus', 'level(-1)', 'level-'),
        Binding('0', 'level_one', 'L1', show=False),
        Binding('a', 'pre_approve', 'pre-approve', show=False),
        Binding('y', 'confirm(True)', 'confirm', show=False),
        Binding('x', 'confirm(False)', 'reject', show=False),
        Binding('up', 'setpoint(5)', 'SP+', show=False),
        Binding('down', 'setpoint(-5)', 'SP-', show=False),
        Binding('d', 'disturbance', 'inflow', show=False),
        Binding('g', 'resume', 'resume', show=False),
        Binding('space', 'pause', 'pause', show=False),
        Binding('f', 'speed', 'speed', show=False),
        Binding('q', 'quit', 'quit'),
    ]

    def __init__(self, runtime: TankRuntime, speed: int = 5):
        super().__init__()
        self.rt = runtime
        self.speed = speed if speed in SPEEDS else 5
        self.paused = False
        self.target_key = 'mpc'
        self._timer = None
        self._decisions_seen = 0
        self._messages_seen = 0

    # --------------------------------------------------------------------------- layout
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield Static(id='banner')
        with Horizontal(id='top'):
            with Vertical(id='tank'):
                yield Static(id='tank_status')
                yield Static('Temperature, last 2 min', classes='label')
                yield Sparkline([], id='spark_temperature')
                yield Static('Heater power, last 2 min', classes='label')
                yield Sparkline([], id='spark_power')
            yield DataTable(id='components', show_cursor=False, zebra_stripes=True)
        with Horizontal(id='bottom'):
            yield Static(id='selfmodel')
            yield RichLog(id='log', markup=True, wrap=True, max_lines=500)
        yield Static(id='help')
        yield Footer()

    def on_mount(self) -> None:
        self.query_one('#tank').border_title = 'Tank'
        self.query_one('#components').border_title = 'Components: observe_state() and A3Sys view'
        self.query_one('#selfmodel').border_title = 'A3Sys self-model'
        self.query_one('#log').border_title = 'Decisions and events'
        table = self.query_one('#components', DataTable)
        table.add_columns('', 'Component', 'observe_state', 'A3Sys', 'Injected', 'Detail')
        self.query_one('#help', Static).update(Text.from_markup(
            '[b]1 2 3[/b] choose controller   [b]e h n s o[/b] exception hang NaN stuck overrun   '
            '[b]r[/b] repair   [b]u[/b] use it by hand\n'
            '[b]+ -[/b] level   [b]0[/b] to L1   [b]a[/b] pre-approve   [b]y x[/b] confirm reject   '
            '[b]up down[/b] set point   [b]d[/b] cold inflow   [b]g[/b] resume\n'
            '[b]space[/b] pause   [b]f[/b] speed   [b]q[/b] quit'))
        self.refresh_view()
        self._timer = self.set_interval(TICK_S, self.tick)

    # ------------------------------------------------------------------------------ loop
    def tick(self) -> None:
        if not self.paused:
            self.rt.advance(TICK_S * self.speed)
        try:
            self.refresh_view()
        except NoMatches:          # the widgets are gone: the app is closing
            self._timer.stop()

    def refresh_view(self) -> None:
        self._banner()
        self._tank()
        self._components()
        self._selfmodel()
        self._log()

    def _banner(self) -> None:
        core = self.rt.core
        level = Level(self.rt.level)
        fault = core.authority.fault
        pending = self.rt.pending()
        text = (f' {level_label(level)}{"  FAULT" if fault else ""}   ceiling '
                f'{core.config.ceiling.name}   t = {self.rt.t:7.1f} s   x{self.speed}'
                f'{"  PAUSED" if self.paused else ""}   phase {self.rt.system.phase}   '
                f'objective {self.rt.system.objective}')
        if pending:
            text += f'   {len(pending)} awaiting confirmation (y/x)'
        banner = self.query_one('#banner', Static)
        banner.styles.background = '#000000' if fault else LEVEL_COLOURS[level]
        banner.update(text)

    def _tank(self) -> None:
        sys_ = self.rt.system
        error = sys_.measured_c - sys_.setpoint_c
        lines = Text()
        lines.append('Temperature ', style='dim')
        lines.append(f'{sys_.measured_c:6.2f} C', style='bold')
        lines.append('   set point ', style='dim')
        lines.append(f'{sys_.setpoint_c:.1f} C')
        lines.append('   error ', style='dim')
        lines.append(f'{error:+.2f} C', style='bold red' if abs(error) > 3 else 'green')
        lines.append('\nHeater ', style='dim')
        lines.append(f'{sys_.heater.power_w:5.0f} W', style='bold')
        lines.append('   controller ', style='dim')
        lines.append(KIND[sys_.active_design], style='bold cyan')
        if not sys_.switch.output_valid:
            lines.append('  (no valid output: heater off)', style='bold red')
        if sys_.heater.cutout:
            lines.append('   CUTOUT TRIPPED', style='bold white on red')
        if sys_.disturbance_w:
            lines.append(f'   cold inflow {sys_.disturbance_w:.0f} W', style='yellow')
        result = self.rt.core.metacontroller.last
        if result is not None:
            for a in result.anticipations:
                lines.append(f'\nAnticipation: {a["detail"]}', style='bold red' if a.get('threat') else 'dim')
        self.query_one('#tank_status', Static).update(lines)
        window = list(self.rt.history)[-120:]
        self.query_one('#spark_temperature', Sparkline).data = [h[1] for h in window] or [0.0]
        self.query_one('#spark_power', Sparkline).data = [h[3] for h in window] or [0.0]

    def _components(self) -> None:
        table = self.query_one('#components', DataTable)
        app = self.rt.core.application
        situation = self.rt.core.metacontroller.last.situation if self.rt.core.metacontroller.last else None
        active = DESIGNS[self.rt.system.active_design]
        target = DESIGNS[SHORT[self.target_key]]
        table.clear()
        for name, report in app.states.items():
            mark = ('>' if name == active else ' ') + ('*' if name == target else ' ')
            a3sys = situation.components.get(name, 'UNKNOWN') if situation else 'UNKNOWN'
            detail = ('demoted, suspect output; ' if name in app.demoted else '') + report.detail
            fault = getattr(self.rt.system.components()[name], 'fault', None) or ''
            table.add_row(mark, name, styled(report.state.value, STATE_STYLE), styled(a3sys, STATUS_STYLE),
                          Text(fault, style='bold red'), detail)

    def _selfmodel(self) -> None:
        result = self.rt.core.metacontroller.last
        if result is None:
            return
        sit = result.situation
        grid = Table.grid(padding=(0, 1))
        grid.add_column(style='dim')
        grid.add_column()
        grid.add_column()
        for title, items in (('function', sit.functions), ('requirement', sit.requirements),
                             ('objective', sit.objectives), ('value', sit.values)):
            for name, status in items.items():
                grid.add_row(title, name, styled(status, STATUS_STYLE))
        grid.add_row('system', '', styled(sit.system, {'ONLINE': 'green', 'DEGRADED': 'yellow'}))
        grid.add_row('design', 'temperature_control',
                     Text(self.rt.core.selfmodel.configuration['active'].get('temperature_control', ''), style='cyan'))
        self.query_one('#selfmodel', Static).update(grid)

    def _log(self) -> None:
        """New decisions of A3Sys and events of the tank, merged in time order."""
        entries = []
        history = self.rt.core.history
        for d in history[self._decisions_seen:]:
            what = d.adaptation_id or d.kind
            target = d.design or d.objective
            line = Text(f'{d.t:7.1f} ', style='dim')
            line.append(f'{d.state:<20} ', style=DECISION_STYLE.get(d.state, ''))
            line.append(f'{what}' + (f' -> {target}' if target else ''), style='bold')
            line.append(f'  L{d.level}  {d.trigger}', style='dim')
            if d.value_changes:
                line.append('  ' + ', '.join(f'{v} {c.lower()}' for v, c in d.value_changes.items()), style='italic')
            entries.append((d.t, 1, line))
        self._decisions_seen = len(history)
        messages = list(self.rt.messages)
        for t, text in messages[self._messages_seen:]:
            entries.append((t, 0, Text(f'{t:7.1f} ', style='dim') + Text(text, style='bright_blue')))
        self._messages_seen = len(messages)
        log = self.query_one('#log', RichLog)
        for _, _, line in sorted(entries, key=lambda e: (e[0], e[1])):
            log.write(line)

    # --------------------------------------------------------------------------- actions
    def action_target(self, key: str) -> None:
        self.target_key = key
        self.refresh_view()

    def action_fault(self, fault: str) -> None:
        self.rt.inject(self.target_key, fault)
        self.refresh_view()

    def action_use(self) -> None:
        self.rt.select_controller(self.target_key)
        self.refresh_view()

    def action_level(self, step: int) -> None:
        self.rt.set_level(self.rt.level + step)
        self.refresh_view()

    def action_level_one(self) -> None:
        self.rt.set_level(1)
        self.refresh_view()

    def action_pre_approve(self) -> None:
        self.rt.pre_approve()

    def action_confirm(self, approved: bool) -> None:
        self.rt.confirm_oldest(approved)
        self.refresh_view()

    def action_setpoint(self, step: float) -> None:
        self.rt.set_setpoint(self.rt.system.setpoint_c + step)

    def action_disturbance(self) -> None:
        self.rt.toggle_disturbance()

    def action_resume(self) -> None:
        self.rt.resume()

    def action_pause(self) -> None:
        self.paused = not self.paused
        self.refresh_view()

    def action_speed(self) -> None:
        self.speed = SPEEDS[(SPEEDS.index(self.speed) + 1) % len(SPEEDS)]
        self.refresh_view()

    def on_unmount(self) -> None:
        if self._timer is not None:
            self._timer.stop()
        self.rt.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='A3Sys Tank example: operation console')
    parser.add_argument('--config', default='tank_m', help='deployment configuration (tank_m, tank_soi)')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--speed', type=int, default=5, choices=SPEEDS, help='simulated seconds per second')
    parser.add_argument('--cold', action='store_true', help='start at 20 C instead of at the set point')
    parser.add_argument('--reasoner', default='python', help='python | pellet | hermit')
    parser.add_argument('--no-log', action='store_true', help='do not write the A3Sys JSONL log')
    args = parser.parse_args(argv)
    world = {'initial_temperature_c': 20.0} if args.cold else {}
    runtime = TankRuntime(args.config, seed=args.seed, reasoner=args.reasoner, log=not args.no_log, **world)
    if not runtime.started:
        print(f'A3Sys did not start: {runtime.start_message}', file=sys.stderr)
        return 1
    TankConsole(runtime, args.speed).run()
    if runtime.recorder is not None:
        print(f'A3Sys log: {runtime.recorder.path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
