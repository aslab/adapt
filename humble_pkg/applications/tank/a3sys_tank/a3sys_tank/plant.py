# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: thermal plant, temperature sensor and heater
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Thermal dynamics of a stirred tank heated by an electric heater.

The tank is a lumped first-order thermal system:

    C dT/dt = P_heater - UA (T - T_ambient) - P_disturbance

C is the heat capacity of the tank and its fluid (J/K), UA the heat loss coefficient to the
ambient (W/K) and P_disturbance an extra heat loss, e.g. an inflow of cold fluid (W).

Two models are kept apart on purpose: NOMINAL_MODEL is what the controllers and A3Sys know
(it is also in the self-model parameters); TRUE_PLANT is what the simulation integrates. The
5-10 % mismatch is the model error every model-based controller must cope with.
"""
import math
import random
from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ThermalModel:
    capacity_j_per_k: float = 8000.0
    ua_w_per_k: float = 30.0
    ambient_c: float = 20.0
    heater_max_w: float = 3000.0

    @property
    def time_constant_s(self) -> float:
        return self.capacity_j_per_k / self.ua_w_per_k

    def discrete(self, dt: float) -> Tuple[float, float]:
        """Exact zero-order-hold discretisation: T[k+1] = a T[k] + b P[k] + (1 - a) T_ambient."""
        a = math.exp(-dt / self.time_constant_s)
        return a, (1.0 - a) / self.ua_w_per_k

    def steady_power(self, temperature_c: float) -> float:
        """Heater power that holds the tank at temperature_c (no disturbance)."""
        return self.ua_w_per_k * (temperature_c - self.ambient_c)

    def predict(self, temperature_c: float, power_w: float, horizon_s: float) -> float:
        """Temperature after horizon_s with constant heater power."""
        final = self.ambient_c + power_w / self.ua_w_per_k
        return final + (temperature_c - final) * math.exp(-horizon_s / self.time_constant_s)

    def time_to_reach(self, temperature_c: float, power_w: float, limit_c: float) -> float:
        """Seconds until the temperature reaches limit_c with constant power (inf if never)."""
        final = self.ambient_c + power_w / self.ua_w_per_k
        if temperature_c >= limit_c:
            return 0.0
        if final <= limit_c:
            return math.inf
        return -self.time_constant_s * math.log((limit_c - final) / (temperature_c - final))


NOMINAL_MODEL = ThermalModel()
TRUE_PLANT = ThermalModel(capacity_j_per_k=8400.0, ua_w_per_k=33.0)


class TankPlant:
    """The simulated tank (TRUE_PLANT dynamics)."""

    def __init__(self, model: ThermalModel = TRUE_PLANT, temperature_c: float = 20.0):
        self.model = model
        self.temperature_c = float(temperature_c)

    def step(self, dt: float, heater_w: float, disturbance_w: float = 0.0) -> None:
        a, b = self.model.discrete(dt)
        self.temperature_c = a * self.temperature_c + b * (heater_w - disturbance_w) + \
            (1.0 - a) * self.model.ambient_c


class TemperatureSensor:
    """Temperature probe with a first-order lag and measurement noise. It publishes a sample at
    every simulation step; its heartbeat is the time of the last sample."""

    heartbeat_timeout_s = 1.0
    range_c = (-20.0, 150.0)

    def __init__(self, rng: random.Random, temperature_c: float, lag_s: float = 2.0, noise_c: float = 0.03):
        self.rng = rng
        self.lag_s = lag_s
        self.noise_c = noise_c
        self.filtered_c = float(temperature_c)
        self.value_c = float(temperature_c)
        self.last_heartbeat = 0.0

    def sample(self, true_temperature_c: float, dt: float, now: float) -> float:
        self.filtered_c += (true_temperature_c - self.filtered_c) * min(dt / self.lag_s, 1.0)
        self.value_c = self.filtered_c + self.rng.gauss(0.0, self.noise_c)
        self.last_heartbeat = now
        return self.value_c


class Heater:
    """Electric heater with an independent hardware safety cutout.

    The cutout is a bimetal thermostat, outside every controller and outside A3Sys: at
    cutout_c it switches the heater off and latches until an operator resets it.
    """

    heartbeat_timeout_s = 1.0
    supply_v = 230.0

    def __init__(self, max_w: float, cutout_c: float = 95.0):
        self.max_w = max_w
        self.cutout_c = cutout_c
        self.command_w = 0.0
        self.power_w = 0.0
        self.current_a = 0.0
        self.cutout = False
        self.last_heartbeat = 0.0

    def command(self, power_w: float) -> None:
        if not math.isfinite(power_w):
            power_w = 0.0
        self.command_w = min(max(power_w, 0.0), self.max_w)

    def update(self, temperature_c: float, now: float) -> None:
        if temperature_c >= self.cutout_c:
            self.cutout = True
        self.power_w = 0.0 if self.cutout else self.command_w
        self.current_a = self.power_w / self.supply_v
        self.last_heartbeat = now

    def reset_cutout(self, temperature_c: float) -> bool:
        """Manual reset: only once the tank has cooled 10 degrees below the cutout."""
        if self.cutout and temperature_c < self.cutout_c - 10.0:
            self.cutout = False
        return not self.cutout
