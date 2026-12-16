# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot: operation console (Textual)
# Baseline: A3Sys OpsCon v3.0 (S13 authority from the console; S14 laptop workflow; C-23)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Terminal operation console of the MyRobot example: watch the robot, its components and
A3Sys, inject faults, set the authority level and the adaptation mode, and confirm decisions.

It runs the mockup world and the A3Sys core in its own process (runtime.py), in simulated
time, without ROS. The ROS 2 A3Sys Control Console (a3sys_console), started by
myrobot_m.launch.py, is the one used with the ROS deployment; this one needs only a terminal.

    python -m a3sys_myrobot_mockups.console [--scenario R2] [--speed 5] [--config myrobot_m] [--no-log]

Keys (also listed at the bottom of the screen):

    up down enter  choose a fault in the list and inject it
    r              remove the chosen fault (marked with a dot while it is active)
    + -            raise (confirmed, from the console) or lower the authority level; 0: down to L1
    m              adaptation mode STATIC / DYNAMIC
    a              pre-approve adaptations for L4 (those of the scenario, or every pre-approvable one)
    y x            confirm or reject the oldest decision waiting for confirmation (L4)
    space          pause;   f  change the speed (x1, x2, x5, x10, x20)
    q              quit
"""
import argparse
import sys

from . import _paths  # noqa: F401  (source-tree fallback, before any a3sys import)

from rich.table import Table  # noqa: E402
from rich.text import Text  # noqa: E402
from textual.app import App, ComposeResult  # noqa: E402
from textual.binding import Binding  # noqa: E402
from textual.containers import Horizontal, Vertical, VerticalScroll  # noqa: E402
from textual.css.query import NoMatches  # noqa: E402
from textual.widgets import DataTable, Footer, Header, OptionList, RichLog, Sparkline, Static  # noqa: E402
from textual.widgets.option_list import Option  # noqa: E402

from a3sys.core.levels import LEVEL_COLOURS, Level, level_label  # noqa: E402

from .harness import SCENARIOS  # noqa: E402
from .runtime import INJECTABLE, MyRobotRuntime  # noqa: E402
from .sim import COMPONENTS, PDU  # noqa: E402

SPEEDS = (1, 2, 5, 10, 20)
TICK_S = 0.1
ROUTE_COLUMNS = 48
STATUS_STYLE = {'AVAILABLE': 'green', 'UNAVAILABLE': 'bold red', 'NOMINAL': 'green', 'DEGRADED': 'yellow',
                'FAILED': 'bold red', 'SATISFIED': 'green', 'VIOLATED': 'bold red', 'UNKNOWN': 'dim',
                'IN_PROGRESS': 'green', 'INACTIVE': 'dim', 'AT_RISK': 'yellow', 'COMPLETED': 'cyan',
                'PREDICTED_UNACHIEVABLE': 'bold red', 'DECREASED': 'yellow', 'PRESERVED': 'green',
                'ONLINE': 'green', 'OK': 'green', 'FAULT': 'bold red', 'UNPOWERED': 'bold magenta'}
DECISION_STYLE = {'EXECUTED': 'bold green', 'SHADOW_EXECUTED': 'green', 'WOULD_HAVE': 'dim',
                  'ADVISED': 'cyan', 'PENDING_CONFIRMATION': 'bold yellow', 'NO_ALTERNATIVE': 'bold red',
                  'REFUSED': 'bold red', 'REJECTED': 'yellow', 'EXPIRED': 'yellow', 'FAILED': 'bold red'}


def styled(value: str, styles: dict = STATUS_STYLE) -> Text:
    return Text(value, style=styles.get(value, ''))


def fault_prompt(fault_id: str, active: bool) -> Text:
    """An entry of the Inject list: a red dot marks a fault that is active."""
    return Text('● ', style='bold red') + Text(fault_id, style='bold') if active else Text('  ' + fault_id)


def route_bar(s: float, safe_waypoint: float, goal: float, columns: int = ROUTE_COLUMNS) -> Text:
    """The route as one line: S the safe waypoint, G the goal, R the robot."""
    scale = (columns - 1) / max(goal, 1.0)
    cells = ['─'] * columns
    cells[min(int(round(safe_waypoint * scale)), columns - 1)] = 'S'
    cells[-1] = 'G'
    robot = min(max(int(round(s * scale)), 0), columns - 1)
    bar = Text()
    for i, c in enumerate(cells):
        if i == robot:
            bar.append('R', style='bold white on blue')
        else:
            bar.append(c, style='bold cyan' if c in 'SG' else 'dim')
    return bar


class MyRobotConsole(App):
    TITLE = 'A3Sys Operation Console - MyRobot (A3Sys-M)'
    CSS = """
    #banner { height: 1; padding: 0 1; color: white; text-style: bold; }
    #top { height: 18; }
    #bottom { height: 1fr; }
    #robot { width: 1fr; border: round $primary; padding: 0 1; }
    #components { width: 1fr; border: round $primary; }
    #selfmodel { width: 1fr; border: round $primary; padding: 0 1; }
    #faults { width: 28; border: round $primary; }
    #log { width: 1fr; border: round $primary; }
    #help { height: 2; padding: 0 1; color: $text-muted; }
    Sparkline { height: 2; margin-bottom: 1; }
    .label { color: $text-muted; }
    """
    BINDINGS = [
        Binding('plus', 'level(1)', 'level+'),
        Binding('minus', 'level(-1)', 'level-'),
        Binding('0', 'level_one', 'L1', show=False),
        Binding('r', 'remove', 'remove fault'),
        Binding('m', 'mode', 'mode'),
        Binding('a', 'pre_approve', 'pre-approve'),
        Binding('y', 'confirm(True)', 'confirm'),
        Binding('x', 'confirm(False)', 'reject'),
        Binding('space', 'pause', 'pause', show=False),
        Binding('f', 'speed', 'speed', show=False),
        Binding('q', 'quit', 'quit'),
    ]

    def __init__(self, runtime: MyRobotRuntime, speed: int = 5):
        super().__init__()
        self.rt = runtime
        self.speed = speed if speed in SPEEDS else 5
        self.paused = False
        self._owed_s = 0.0
        self._timer = None
        self._decisions_seen = 0
        self._messages_seen = 0
        self._faults_shown = None

    # --------------------------------------------------------------------------- layout
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield Static(id='banner')
        with Horizontal(id='top'):
            with Vertical(id='robot'):
                yield Static(id='robot_status')
                yield Static('Battery state of charge, last 2 min', classes='label')
                yield Sparkline([], id='spark_soc')
                yield Static('Speed, last 2 min', classes='label')
                yield Sparkline([], id='spark_speed')
            yield DataTable(id='components', show_cursor=False, zebra_stripes=True)
        with Horizontal(id='bottom'):
            with VerticalScroll(id='selfmodel'):
                yield Static(id='selfmodel_view')
            yield OptionList(*(Option(fault_prompt(f, False), id=f) for f in INJECTABLE), id='faults')
            yield RichLog(id='log', markup=True, wrap=True, max_lines=800)
        yield Static(id='help')
        yield Footer()

    def on_mount(self) -> None:
        self.query_one('#robot').border_title = 'Robot (mockup world)'
        self.query_one('#components').border_title = 'Components: mockup truth and A3Sys view'
        self.query_one('#selfmodel').border_title = 'A3Sys self-model'
        self.query_one('#faults').border_title = 'Inject enter, remove r'
        self.query_one('#log').border_title = 'Decisions and events'
        table = self.query_one('#components', DataTable)
        table.add_columns('Component', 'Mockup', 'A3Sys', 'PDU port')
        self.query_one('#help', Static).update(Text.from_markup(
            '[b]up down enter[/b] inject a fault   [b]r[/b] remove it   [b]+ -[/b] level   [b]0[/b] to L1   '
            '[b]m[/b] STATIC/DYNAMIC   [b]a[/b] pre-approve   [b]y x[/b] confirm reject\n'
            '[b]space[/b] pause   [b]f[/b] speed   [b]q[/b] quit'))
        self.query_one('#faults', OptionList).focus()
        self.refresh_view()
        self._timer = self.set_interval(TICK_S, self.tick)

    # ------------------------------------------------------------------------------ loop
    def tick(self) -> None:
        if not self.paused:
            self._owed_s += TICK_S * self.speed
            steps = int(self._owed_s / self.rt.dt + 1e-9)
            if steps:
                self._owed_s -= steps * self.rt.dt
                self.rt.advance(steps * self.rt.dt)
        try:
            self.refresh_view()
        except NoMatches:          # the widgets are gone: the app is closing
            self._timer.stop()

    def refresh_view(self) -> None:
        self._banner()
        self._robot()
        self._components()
        self._selfmodel()
        self._faults()
        self._log()

    def _faults(self) -> None:
        """Mark the active faults in the Inject list (only when they change)."""
        active = tuple(self.rt.active_faults)
        if active == self._faults_shown:
            return
        self._faults_shown = active
        faults = self.query_one('#faults', OptionList)
        for fault_id in INJECTABLE:
            faults.replace_option_prompt(fault_id, fault_prompt(fault_id, fault_id in active))

    def _banner(self) -> None:
        core = self.rt.core
        level = Level(self.rt.level)
        fault = core.authority.fault
        pending = self.rt.pending()
        scenario = f'   scenario {self.rt.scenario.id}' if self.rt.scenario else ''
        text = (f' {level_label(level)}{"  FAULT" if fault else ""}   ceiling {core.config.ceiling.name}   '
                f'mode {self.rt.mode}   {self.rt.config.name}{scenario}   t = {self.rt.t:7.1f} s   '
                f'x{self.speed}{"  PAUSED" if self.paused else ""}')
        if pending:
            text += f'   {len(pending)} awaiting confirmation (y/x)'
        banner = self.query_one('#banner', Static)
        banner.styles.background = '#000000' if fault else LEVEL_COLOURS[level]
        banner.update(text)

    def _robot(self) -> None:
        w = self.rt.world
        lines = Text()
        lines.append('Phase ', style='dim')
        lines.append(w.phase, style='bold')
        lines.append('   objective ', style='dim')
        lines.append(w.objective, style='bold cyan')
        lines.append('\nRoute ', style='dim')
        lines.append_text(route_bar(w.s, w.safe_waypoint, w.route_length))
        lines.append('\nPosition ', style='dim')
        lines.append(f'{w.s:6.1f} m', style='bold')
        lines.append('   to goal ', style='dim')
        lines.append(f'{abs(w.route_length - w.s):.0f} m')
        lines.append('   to safe waypoint ', style='dim')
        lines.append(f'{abs(w.s - w.safe_waypoint):.0f} m')
        lines.append('\nSpeed ', style='dim')
        lines.append(f'{w.speed:4.2f} m/s', style='bold' if w.speed > 0 or w.phase != 'NAVIGATING' else 'bold red')
        lines.append('   battery ', style='dim')
        lines.append(f'{100 * w.soc:5.1f} %', style='bold red' if w.soc < 0.35 else 'bold')
        lines.append('\nNavigation ', style='dim')
        active = w.designs['active']['navigation']
        shadow = w.designs['shadow']['navigation']
        lines.append(active, style='bold cyan')
        if shadow != active:
            lines.append(f'  (shadow {shadow})', style='magenta')
        cov = w.pose_cov()
        lines.append('   pose covariance ', style='dim')
        lines.append(f'{cov:.2f} m', style='bold red' if cov > 0.5 else '')
        scan = w.lidar_scan()['ranges']
        valid = sum(1 for r in scan if r > 0.0)
        lines.append('\nLiDAR scan ', style='dim')
        lines.append(f'{valid}/{len(scan)} valid readings', style='bold red' if not valid else '')
        lines.append('   operator link ', style='dim')
        lines.append('up' if w.healthy['operator_link'] else 'LOST',
                     style='green' if w.healthy['operator_link'] else 'bold red')
        lines.append('\nActive faults ', style='dim')
        if w.active_faults:
            lines.append(', '.join(w.active_faults), style='bold red')
        else:
            lines.append('none', style='green')
        result = self.rt.core.metacontroller.last
        anticipations = result.anticipations if result else []
        lines.append('\nAnticipation: ', style='dim')
        if not anticipations:
            lines.append('none yet', style='dim')
        for a in anticipations[:3]:
            lines.append(f'{a["detail"]}', style='bold red' if a.get('threat') else 'green')
            if a.get('threat'):
                lines.append('  THREAT', style='bold white on red')
        self.query_one('#robot_status', Static).update(lines)
        window = list(self.rt.history)[-120:]
        self.query_one('#spark_soc', Sparkline).data = [h[1] for h in window] or [0.0]
        self.query_one('#spark_speed', Sparkline).data = [h[2] for h in window] or [0.0]

    def _truth(self, name: str) -> str:
        """What the mockup knows about a component."""
        w = self.rt.world
        if name == 'lidar':
            if not w.pdu[PDU['lidar']]:
                return 'UNPOWERED'
            if w.lidar_fault:
                return f'FAULT {w.lidar_fault}'
        return 'OK' if w.healthy[name] else 'FAULT'

    def _components(self) -> None:
        table = self.query_one('#components', DataTable)
        last = self.rt.core.metacontroller.last
        a3sys = last.situation.components if last else {}
        table.clear()
        for name in COMPONENTS:
            truth = self._truth(name)
            table.add_row(name, Text(truth, style=STATUS_STYLE.get(truth.split()[0], '')),
                          styled(a3sys.get(name, 'UNKNOWN')), PDU.get(name, ''))

    def _selfmodel(self) -> None:
        result = self.rt.core.metacontroller.last
        if result is None:
            return
        sit = result.situation
        configuration = self.rt.core.selfmodel.configuration
        grid = Table.grid(padding=(0, 1))
        grid.add_column(style='dim')
        grid.add_column()
        grid.add_column()
        grid.add_column()
        grid.add_row('system', '', styled(sit.system, {'ONLINE': 'green', 'DEGRADED': 'yellow'}), '')
        for name, status in sit.functions.items():
            active = configuration['active'].get(name, '')
            shadow = configuration['shadow'].get(name, '')
            design = Text(active, style='cyan')
            if shadow != active:
                design.append(f'  (shadow {shadow})', style='magenta')
            grid.add_row('function', name, styled(status), design)
        for title, items in (('requirement', sit.requirements), ('objective', sit.objectives),
                             ('value', sit.values)):
            for name, status in items.items():
                grid.add_row(title, name, styled(status), '')
        metrics = getattr(sit, 'metrics', {}) or {}
        for name in self.rt.core.application.key_metrics():
            if name in metrics:
                grid.add_row('metric', name, Text(f'{float(metrics[name]):.2f}'), '')
        self.query_one('#selfmodel_view', Static).update(grid)

    def _log(self) -> None:
        """New decisions of A3Sys and events of the robot, merged in time order."""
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
    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.rt.inject(event.option.id)
        self.refresh_view()

    def action_remove(self) -> None:
        option = self.query_one('#faults', OptionList).highlighted_option
        if option is not None:
            self.rt.remove(option.id)
            self.refresh_view()

    def action_level(self, step: int) -> None:
        self.rt.set_level(self.rt.level + step)
        self.refresh_view()

    def action_level_one(self) -> None:
        self.rt.set_level(1)
        self.refresh_view()

    def action_mode(self) -> None:
        self.rt.toggle_mode()
        self.refresh_view()

    def action_pre_approve(self) -> None:
        self.rt.pre_approve()
        self.refresh_view()

    def action_confirm(self, approved: bool) -> None:
        self.rt.confirm_oldest(approved)
        self.refresh_view()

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
    parser = argparse.ArgumentParser(description='A3Sys Operation Console of the MyRobot example (mockups)')
    parser.add_argument('--config', default='myrobot_m', help='deployment configuration (myrobot_m, myrobot_soi)')
    parser.add_argument('--scenario', choices=sorted(SCENARIOS), help='load a scenario: initial world and timed events')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--speed', type=int, default=5, choices=SPEEDS, help='simulated seconds per second')
    parser.add_argument('--reasoner', default='python', help='python | pellet | hermit')
    parser.add_argument('--no-log', action='store_true', help='do not write the A3Sys JSONL log')
    args = parser.parse_args(argv)
    runtime = MyRobotRuntime(args.config, seed=args.seed, reasoner=args.reasoner, log=not args.no_log,
                             scenario=args.scenario)
    if not runtime.started:
        print(f'A3Sys did not start: {runtime.start_message}', file=sys.stderr)
        return 1
    MyRobotConsole(runtime, args.speed).run()
    if runtime.recorder is not None:
        print(f'A3Sys log: {runtime.recorder.path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
