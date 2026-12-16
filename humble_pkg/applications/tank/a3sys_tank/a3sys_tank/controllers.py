# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: the three redundant temperature controllers
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Three alternative temperature controllers and the switch that selects one of them.

All three run every control period (hot standby): each computes its own output from the
measurement, and only the output of the active one reaches the heater. A standby controller
keeps its own state instead of copying the power applied, so that it is ready to take over
from a controller whose output was wrong (a stuck output would otherwise wind it up). Its
state starts from the power applied, and all three regulate the same tank, so a switch
between healthy controllers is smooth (a step of a few per cent of the heater power).

    MpcController  model predictive control: 30 s horizon, heater limits as constraints, a
                   disturbance observer for offset-free tracking. Best performance.
    LqrController  linear-quadratic regulator with integral action, feed-forward of the
                   steady-state power. Good performance, no constraint handling.
    PidController  PID with conditional integration (anti-windup). Robust, slower.

Each controller can be given a fault (inject), which a real controller could suffer:

    exception  every computation raises: the task is alive but produces nothing
    hang       the task stops: no output, no heartbeat
    nan        the output is not a number
    stuck      the output is stuck at full heater power, while the task looks healthy
    overrun    the computation takes longer than the control period (deadline misses)

repair() clears the fault and starts a new generation of the controller.
"""
import math
from collections import deque
from typing import Dict, List, Optional

from .plant import ThermalModel

FAULTS = ('exception', 'hang', 'nan', 'stuck', 'overrun')


def clamp(value: float, low: float, high: float) -> float:
    return min(max(value, low), high)


def may_integrate(u: float, unsaturated: float, push: float) -> bool:
    """Conditional integration (anti-windup): integrate unless the output is saturated and the
    integral would push it further into saturation. push is the sign of the change in output."""
    if u == unsaturated:
        return True
    return push < 0 if unsaturated > u else push > 0


class Controller:
    """Base class: the controller task, its health signals and fault injection."""

    kind = 'controller'
    nominal_exec_s = 0.001

    def __init__(self, name: str, model: ThermalModel, period_s: float = 1.0):
        self.name = name
        self.model = model
        self.period_s = period_s
        self.u_max = model.heater_max_w
        self.fault: Optional[str] = None
        self.generation = 0
        self.output = 0.0
        self.active = False
        self.last_heartbeat = 0.0
        self.errors_total = 0
        self.consecutive_errors = 0
        self.last_error = ''
        self.exec_time_s = self.nominal_exec_s
        self.deadline_misses = deque(maxlen=10)

    # --------------------------------------------------------------------------- the task
    def run(self, now: float, measurement_c: float, setpoint_c: float, applied_w: float) -> None:
        """One control period. applied_w is the heater power applied over the last period."""
        if self.fault == 'hang':
            return
        self.last_heartbeat = now
        try:
            if self.fault == 'exception':
                raise RuntimeError('numerical failure in the control law')
            u = self.compute(measurement_c, setpoint_c, applied_w)
            if self.fault == 'nan':
                u = math.nan
            elif self.fault == 'stuck':
                u = self.u_max
            self.output = u
            self.consecutive_errors = 0
        except Exception as exc:   # noqa: BLE001 - the task survives its own failures
            self.errors_total += 1
            self.consecutive_errors += 1
            self.last_error = str(exc)
        # computation time is simulated: an overrun takes one and a half control periods
        self.exec_time_s = 1.5 * self.period_s if self.fault == 'overrun' else self.nominal_exec_s
        self.deadline_misses.append(self.exec_time_s > self.period_s)

    def compute(self, measurement_c: float, setpoint_c: float, applied_w: float) -> float:
        raise NotImplementedError

    # ------------------------------------------------------------------------------ faults
    def inject(self, fault: str) -> bool:
        if fault not in FAULTS:
            return False
        self.fault = fault
        return True

    def repair(self) -> None:
        """Restart the controller: fault cleared, error counters reset, a new generation."""
        self.fault = None
        self.generation += 1
        self.consecutive_errors = 0
        self.last_error = ''
        self.deadline_misses.clear()
        self.reset()

    def reset(self) -> None:
        """Clear the internal state of the control law (after a restart)."""

    def recent_deadline_misses(self) -> int:
        return sum(self.deadline_misses)


class PidController(Controller):
    kind = 'PID'
    nominal_exec_s = 0.0005

    def __init__(self, name: str, model: ThermalModel, period_s: float = 1.0,
                 kp: float = 500.0, ki: float = 5.0, kd: float = 200.0, derivative_filter_s: float = 4.0):
        super().__init__(name, model, period_s)
        self.kp, self.ki, self.kd = kp, ki, kd
        self.derivative_filter_s = derivative_filter_s
        self.reset()

    def reset(self) -> None:
        self.integral_w: Optional[float] = None      # starts from the power applied (bumpless)
        self.previous_c: Optional[float] = None
        self.derivative = 0.0

    def compute(self, measurement_c: float, setpoint_c: float, applied_w: float) -> float:
        dt = self.period_s
        error = setpoint_c - measurement_c
        if self.previous_c is not None:
            raw = -(measurement_c - self.previous_c) / dt         # derivative on measurement
            alpha = dt / (self.derivative_filter_s + dt)
            self.derivative += alpha * (raw - self.derivative)
        self.previous_c = measurement_c
        if self.integral_w is None:                 # the integral term stays within the heater range
            self.integral_w = clamp(applied_w - self.kp * error - self.kd * self.derivative, 0.0, self.u_max)
        unsaturated = self.kp * error + self.integral_w + self.kd * self.derivative
        u = clamp(unsaturated, 0.0, self.u_max)
        if may_integrate(u, unsaturated, error):    # conditional integration (anti-windup)
            self.integral_w = clamp(self.integral_w + self.ki * error * dt, 0.0, self.u_max)
        return u


class LqrController(Controller):
    """LQR on the deviation from the set point, augmented with the integral of the error."""

    kind = 'LQR'
    nominal_exec_s = 0.002

    def __init__(self, name: str, model: ThermalModel, period_s: float = 1.0,
                 q_error: float = 1.0, q_integral: float = 4e-4, r_power: float = 2e-6):
        super().__init__(name, model, period_s)
        a, b = model.discrete(period_s)
        self.gain = dlqr_gain(a, b, period_s, q_error, q_integral, r_power)
        self.reset()

    def reset(self) -> None:
        self.integral_ks: Optional[float] = None     # starts from the power applied (bumpless)

    def compute(self, measurement_c: float, setpoint_c: float, applied_w: float) -> float:
        k_error, k_integral = self.gain
        x = measurement_c - setpoint_c
        feed_forward = self.model.steady_power(setpoint_c)
        # the integral term only corrects the model error: bounded to +-30 % of the heater power
        limit = 0.3 * self.u_max / k_integral if k_integral else 0.0
        if self.integral_ks is None:
            start = (feed_forward - k_error * x - applied_w) / k_integral if k_integral else 0.0
            self.integral_ks = clamp(start, -limit, limit)
        unsaturated = feed_forward - k_error * x - k_integral * self.integral_ks
        u = clamp(unsaturated, 0.0, self.u_max)
        if may_integrate(u, unsaturated, -x):
            self.integral_ks = clamp(self.integral_ks + self.period_s * x, -limit, limit)
        return u


def dlqr_gain(a: float, b: float, dt: float, q1: float, q2: float, r: float,
              iterations: int = 5000) -> List[float]:
    """Gain K = [k_error, k_integral] of the discrete LQR for
    x[k+1] = a x[k] + b v[k],  z[k+1] = z[k] + dt x[k],  v = -K [x, z],
    from the Riccati difference equation iterated to convergence (2x2, no numpy needed)."""
    A = [[a, 0.0], [dt, 1.0]]
    B = [b, 0.0]
    P = [[q1, 0.0], [0.0, q2]]
    K = [0.0, 0.0]
    for _ in range(iterations):
        PB = [P[0][0] * B[0] + P[0][1] * B[1], P[1][0] * B[0] + P[1][1] * B[1]]
        s = r + B[0] * PB[0] + B[1] * PB[1]
        PA = [[sum(P[i][k] * A[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
        BtPA = [B[0] * PA[0][j] + B[1] * PA[1][j] for j in range(2)]
        K_new = [BtPA[0] / s, BtPA[1] / s]
        AtPA = [[sum(A[k][i] * PA[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
        P_new = [[(q1 if i == j == 0 else q2 if i == j == 1 else 0.0) + AtPA[i][j] - BtPA[i] * BtPA[j] / s
                  for j in range(2)] for i in range(2)]
        converged = max(abs(P_new[i][j] - P[i][j]) for i in range(2) for j in range(2)) < 1e-12 * max(1.0, abs(P[0][0]))
        P, K = P_new, K_new
        if converged:
            break
    return K


class MpcController(Controller):
    """Linear MPC with box constraints on the heater power, solved by accelerated projected
    gradient (FISTA) with the gradient computed by the adjoint recursion: O(N) per iteration,
    pure Python. A disturbance observer estimates the unmodelled heat flow (offset-free)."""

    kind = 'MPC'
    nominal_exec_s = 0.12

    def __init__(self, name: str, model: ThermalModel, period_s: float = 1.0, horizon: int = 30,
                 q_error: float = 1.0, r_power: float = 1e-7, r_move: float = 4e-6,
                 iterations: int = 120, observer_gain: float = 0.3):
        super().__init__(name, model, period_s)
        self.horizon = horizon
        self.q, self.r, self.rd = q_error, r_power, r_move
        self.iterations = iterations
        self.observer_gain = observer_gain
        self.a, self.b = model.discrete(period_s)
        bound = self.b * sum(self.a ** k for k in range(horizon))
        self.step_size = 1.0 / (2.0 * self.q * bound ** 2 + 2.0 * self.r + 8.0 * self.rd)
        self.reset()

    def reset(self) -> None:
        self.disturbance_c = 0.0             # per-step temperature offset estimated by the observer
        self.previous_c: Optional[float] = None
        self.plan: Optional[List[float]] = None       # starts from the power applied (bumpless)
        self.predicted_c: List[float] = []

    def _observe(self, measurement_c: float, applied_w: float) -> None:
        if self.previous_c is not None:
            predicted = self.a * self.previous_c + self.b * applied_w + \
                (1 - self.a) * self.model.ambient_c + self.disturbance_c
            self.disturbance_c += self.observer_gain * (measurement_c - predicted)
        self.previous_c = measurement_c

    def compute(self, measurement_c: float, setpoint_c: float, applied_w: float) -> float:
        self._observe(measurement_c, applied_w)
        a, b, n = self.a, self.b, self.horizon
        c = (1 - a) * self.model.ambient_c + self.disturbance_c
        u_ref = clamp(((1 - a) * setpoint_c - c) / b, 0.0, self.u_max)     # steady power with disturbance
        if self.plan is None:
            self.plan = [applied_w] * n
        u = self.plan[1:] + self.plan[-1:]                                    # warm start (shifted)
        y, t_k = list(u), 1.0
        q, r, rd, step = self.q, self.r, self.rd, self.step_size
        for _ in range(self.iterations):
            temps = [measurement_c]
            for i in range(n):
                temps.append(a * temps[-1] + b * y[i] + c)
            lam = [0.0] * (n + 2)
            for k in range(n, 0, -1):
                lam[k] = 2 * q * (temps[k] - setpoint_c) + a * lam[k + 1]
            new = []
            for i in range(n):
                before = applied_w if i == 0 else y[i - 1]
                g = b * lam[i + 1] + 2 * r * (y[i] - u_ref) + 2 * rd * (y[i] - before)
                if i < n - 1:
                    g -= 2 * rd * (y[i + 1] - y[i])
                new.append(clamp(y[i] - step * g, 0.0, self.u_max))
            t_next = (1 + math.sqrt(1 + 4 * t_k * t_k)) / 2
            y = [new[i] + (t_k - 1) / t_next * (new[i] - u[i]) for i in range(n)]
            u, t_k = new, t_next
        self.plan = u
        temps = [measurement_c]
        for i in range(n):
            temps.append(a * temps[-1] + b * u[i] + c)
        self.predicted_c = temps
        return u[0]


class ControllerSwitch:
    """Selects the controller whose output reaches the heater: the effect point of A3Sys's
    reconfiguration (and of the operator's manual selection).

    If the active controller has no valid, fresh output, the switch commands the heater off:
    the fail-safe action of the switch itself, independent of A3Sys.
    """

    heartbeat_timeout_s = 2.0

    def __init__(self, controllers: Dict[str, Controller], active_design: str, max_w: float):
        self.controllers = controllers
        self.active_design = active_design
        self.max_w = max_w
        self.output_w = 0.0
        self.output_valid = True
        self.fallbacks = 0
        self.last_heartbeat = 0.0
        self._mark_active()

    def _mark_active(self) -> None:
        for design, controller in self.controllers.items():
            controller.active = design == self.active_design

    def select(self, design: str) -> bool:
        if design not in self.controllers:
            return False
        self.active_design = design
        self._mark_active()
        return True

    @property
    def active(self) -> Controller:
        return self.controllers[self.active_design]

    def apply(self, now: float) -> float:
        c = self.active
        fresh = now - c.last_heartbeat <= 2.0 * c.period_s + 1e-9
        valid = fresh and c.consecutive_errors == 0 and math.isfinite(c.output) and 0.0 <= c.output <= self.max_w
        if not valid:
            self.fallbacks += 1
        self.output_valid = valid
        self.output_w = c.output if valid else 0.0
        self.last_heartbeat = now
        return self.output_w
