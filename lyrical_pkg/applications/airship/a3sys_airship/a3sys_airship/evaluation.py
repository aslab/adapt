# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3 b anticipator; S4-S7, S12, S15, S16; AN-01..AN-09)
#           SysML A3SysArchitecture::Core::Anticipator, PowerDemandEstimator, TrajectoryValidator
# Part of : a3sys_airship, the A-1 application of A3Sys (evaluation)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""A-1 evaluation: projects craft and environment states against thresholds (T7.3).

Application-specific: the power model of the WIG craft, stopping distance, take-off thrust,
GNSS drift, the predicates of the A-1 catalogue and trajectory validation. The metric and
predicate names are those of the A-1 application model (model/airship/A3SysAirShip.sysml).
"""
import math
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from a3sys.core.phases import COMPLETED, phase_role
from a3sys.core.selfmodel import AVAILABLE, ApplicationModel, Situation

PHASES = ('TAKEOFF', 'CRUISE', 'LANDING', 'AVOIDANCE', 'STRONG_WIND')


@dataclass
class PowerEstimate:
    phase: str
    power_w: float
    duration_s: float
    energy_wh: float
    assumptions: str


class PowerDemandEstimator:
    """Power demand of WIG mission phases (T7.3.2, AN-08); used on line and off line (S16)."""

    def __init__(self, model: ApplicationModel):
        self.p = model.parameters

    def cruise_power(self, speed_mps: float, wind_mps: float = 0.0, mass_kg: float = 0.0) -> float:
        mass = mass_kg or float(self.p.get('craft_mass_kg', 91.1))
        mass_factor = mass / float(self.p.get('craft_mass_kg', 91.1))
        return (float(self.p.get('power_p0_w', 1500.0))
                + float(self.p.get('power_k_drag', 2.2)) * mass_factor * max(speed_mps, 0.0) ** 3
                + float(self.p.get('power_k_wind', 25.0)) * wind_mps ** 2)

    def estimate(self, phase: str, mass_kg: float, speed_mps: float, wind_mps: float) -> PowerEstimate:
        phase = phase.upper()
        if phase not in PHASES:
            raise ValueError(f'unknown phase {phase}; one of {PHASES}')
        mass_factor = (mass_kg or float(self.p.get('craft_mass_kg', 91.1))) / float(self.p.get('craft_mass_kg', 91.1))
        if phase == 'TAKEOFF':
            power = float(self.p.get('takeoff_power_w')) * mass_factor * (1 + 0.02 * wind_mps)
            duration = float(self.p.get('takeoff_duration_s'))
        elif phase == 'LANDING':
            power = float(self.p.get('landing_power_w')) * mass_factor
            duration = float(self.p.get('landing_duration_s'))
        elif phase == 'AVOIDANCE':
            power = self.cruise_power(speed_mps, wind_mps, mass_kg) * float(self.p.get('avoidance_power_factor'))
            duration = float(self.p.get('avoidance_duration_s'))
        elif phase == 'STRONG_WIND':
            power = self.cruise_power(speed_mps, max(wind_mps, 12.0), mass_kg)
            duration = 60.0
        else:
            power = self.cruise_power(speed_mps, wind_mps, mass_kg)
            duration = 60.0
        energy = power * duration / 3600.0
        return PowerEstimate(phase, power, duration, energy,
                             'illustrative parametric model (application model parameters, TBD-07); '
                             f'mass {mass_kg:.0f} kg, speed {speed_mps:.1f} m/s, wind {wind_mps:.1f} m/s')

    def energy_for_distance(self, distance_m: float, speed_mps: float, wind_mps: float = 0.0,
                            mass_kg: float = 0.0, landing: bool = True) -> float:
        speed = max(speed_mps, 1.0)
        energy = self.cruise_power(speed, wind_mps, mass_kg) * (max(distance_m, 0.0) / speed) / 3600.0
        if landing:
            energy += float(self.p.get('landing_power_w')) * float(self.p.get('landing_duration_s')) / 3600.0
        return energy


class Anticipator:
    """Derived (predicted) metrics and the predicates used by the catalogue (AN-01..AN-07)."""

    def __init__(self, model: ApplicationModel):
        self.model = model
        self.p = model.parameters
        self.power = PowerDemandEstimator(model)

    def stopping_distance(self, speed_mps: float) -> float:
        decel = float(self.p.get('deceleration_mps2', 1.5))
        return speed_mps ** 2 / (2 * decel) + speed_mps * float(self.p.get('reaction_time_s', 2.0))

    def project(self, metrics: Dict[str, float], mission: Dict[str, object],
                environment: Dict[str, float]) -> Tuple[Dict[str, float], Dict[str, bool], List[dict]]:
        """Return derived metrics, predicates and anticipation records."""
        derived: Dict[str, float] = {}
        anticipations: List[dict] = []
        capacity = float(metrics.get('battery_capacity_wh', self.p.get('battery_capacity_wh', 6000.0)))
        soc = float(metrics.get('state_of_charge', 1.0))
        available = soc * capacity
        reserve = float(self.p.get('energy_reserve_fraction', 0.2)) * capacity
        speed = float(mission.get('speed_mps', 0.0) or 0.0)
        cruise = float(mission.get('cruise_speed_mps', speed) or speed or 10.0)
        travel_speed = speed if speed > 1.0 else cruise
        wind = float(environment.get('wind_speed_mps', 0.0))
        mass = float(mission.get('mass_kg', self.p.get('craft_mass_kg', 91.1)) or 91.1)
        to_dest = float(mission.get('distance_to_destination_m', 0.0) or 0.0)
        from_launch = float(mission.get('distance_from_launch_m', 0.0) or 0.0)
        to_last_link = float(mission.get('distance_to_last_link_m', 0.0) or 0.0)
        phase = str(mission.get('phase', 'UNKNOWN'))
        moving = phase_role(phase, self.model.phase_roles) != COMPLETED

        # Energy at destination (AN-02, S12)
        need_dest = self.power.energy_for_distance(to_dest, travel_speed, wind, mass) if moving else 0.0
        margin = available - need_dest - reserve
        derived['energy_needed_destination_wh'] = need_dest
        derived['energy_margin_wh'] = margin
        anticipations.append({'name': 'energy_at_destination', 'subject': 'reach_destination',
                              'predicted': available - need_dest, 'threshold': reserve,
                              'horizon_s': to_dest / max(travel_speed, 1.0), 'threat': margin < 0,
                              'detail': f'{available - need_dest:.0f} Wh at destination vs reserve {reserve:.0f} Wh'})
        need_launch = self.power.energy_for_distance(from_launch, travel_speed, wind, mass)
        need_last_link = self.power.energy_for_distance(to_last_link, travel_speed, wind, mass)

        # Sea state at destination vs IGE landing envelope (AN-03, S6)
        forecast = float(environment.get('wave_height_forecast_destination_m',
                                         environment.get('wave_height_m', 0.0)))
        limit = float(self.p.get('ige_landing_wave_limit_m', 0.5))
        derived['predicted_wave_height_destination_m'] = forecast
        anticipations.append({'name': 'sea_state_at_destination', 'subject': 'reach_destination',
                              'predicted': forecast, 'threshold': limit,
                              'horizon_s': to_dest / max(travel_speed, 1.0), 'threat': forecast > limit,
                              'detail': f'forecast {forecast:.2f} m vs IGE/landing limit {limit:.2f} m'})

        # Detection range vs stopping distance (AN-04, S5)
        if 'detection_range_m' in metrics:
            stop = self.stopping_distance(speed)
            derived['stopping_distance_m'] = stop
            derived['detection_margin_m'] = float(metrics['detection_range_m']) - stop
            anticipations.append({'name': 'detection_vs_stopping', 'subject': 'avoid_collision',
                                  'predicted': float(metrics['detection_range_m']), 'threshold': stop,
                                  'horizon_s': 0.0, 'threat': derived['detection_margin_m'] < 0,
                                  'detail': f'detection {metrics["detection_range_m"]:.0f} m vs stopping {stop:.0f} m at {speed:.1f} m/s'})

        # GNSS integrity and dead-reckoning drift over the remaining leg (AN-05, S4)
        hdop = float(environment.get('gnss_hdop', metrics.get('gnss_hdop', 1.0)))
        sats = int(environment.get('gnss_satellites', 12))
        degraded_gnss = hdop > float(self.model.requirements.get('gnss_quality', {}).get('threshold', 2.5)) or sats < 6
        remaining_s = to_dest / max(travel_speed, 1.0) if moving else 0.0
        drift = float(self.p.get('gnss_drift_rate_mps', 0.15)) * remaining_s if degraded_gnss else 0.0
        derived['predicted_drift_m'] = drift
        anticipations.append({'name': 'gnss_drift', 'subject': 'reach_destination', 'predicted': drift,
                              'threshold': float(self.model.requirements.get('gnss_drift', {}).get('threshold', 25.0)),
                              'horizon_s': remaining_s, 'threat': drift > float(self.model.requirements.get('gnss_drift', {}).get('threshold', 25.0)),
                              'detail': f'HDOP {hdop:.1f}, {sats} satellites'})

        # Take-off feasibility (AN-07, S7)
        if 'thrust_available_n' in mission:
            required = float(self.p.get('takeoff_thrust_per_kg_n', 3.3)) * mass
            derived['thrust_margin_n'] = float(mission['thrust_available_n']) - required
            anticipations.append({'name': 'takeoff_thrust', 'subject': 'take_off',
                                  'predicted': float(mission['thrust_available_n']), 'threshold': required,
                                  'horizon_s': 0.0, 'threat': derived['thrust_margin_n'] < 0,
                                  'detail': f'available {mission["thrust_available_n"]:.0f} N vs required {required:.0f} N'})

        # Take-off mass against the cleared limit, with payload (AN-07, S19)
        if 'max_takeoff_mass_kg' in self.p:
            max_mass = float(self.p['max_takeoff_mass_kg'])
            derived['takeoff_mass_margin_kg'] = max_mass - mass
            anticipations.append({'name': 'takeoff_mass', 'subject': 'take_off', 'predicted': mass,
                                  'threshold': max_mass, 'horizon_s': 0.0, 'threat': mass > max_mass,
                                  'detail': f'take-off mass {mass:.1f} kg vs cleared limit {max_mass:.1f} kg'})

        wave_now = float(environment.get('wave_height_m', 0.0))
        rtl_feasible = need_launch <= available - 0.5 * reserve
        last_link_feasible = (to_last_link <= float(self.p.get('max_return_distance_m', 3000.0))
                              and need_last_link <= available - 0.5 * reserve)
        last_link_preferred = (last_link_feasible and to_last_link <= 0.5 * float(self.p.get('max_return_distance_m', 3000.0))
                               and available - need_last_link >= reserve)
        predicates = {
            'rtl_feasible': rtl_feasible,
            'return_last_link_feasible': last_link_feasible,
            'return_last_link_preferred': last_link_preferred,
            'land_in_place_preferred': not last_link_preferred,
            'landing_sea_state_ok': wave_now <= limit,
            'sheltered_route_available': bool(self.p.get('sheltered_route_available', False)),
        }
        return derived, predicates, anticipations


class TrajectoryValidator:
    """Trajectory and mission validation service for guidance (T7.1 c, AN-09, S15). Informative."""

    REQUIRED_FUNCTIONS = ('global_localisation', 'obstacle_detection', 'height_above_surface_estimation')

    def __init__(self, model: ApplicationModel, anticipator: Anticipator):
        self.model = model
        self.anticipator = anticipator

    def validate(self, xs: Sequence[float], ys: Sequence[float], speed_mps: float,
                 situation: Situation, metrics: Dict[str, float],
                 environment: Dict[str, float]) -> Tuple[bool, str, List[str]]:
        reasons: List[str] = []
        binding = ''
        if len(xs) != len(ys) or len(xs) < 2:
            return False, 'malformed_trajectory', ['at least two waypoints with x and y are required']
        length = sum(math.hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i]) for i in range(len(xs) - 1))
        for function in self.REQUIRED_FUNCTIONS:
            status = situation.functions.get(function)
            if status is not None and status != 'NOMINAL':
                reasons.append(f'function {function} is {status}')
                binding = binding or f'function:{function}'
        if 'detection_range_m' in metrics:
            stop = self.anticipator.stopping_distance(speed_mps)
            if float(metrics['detection_range_m']) < stop:
                reasons.append(f'detection range {metrics["detection_range_m"]:.0f} m < stopping distance '
                               f'{stop:.0f} m at {speed_mps:.1f} m/s')
                binding = binding or 'detection_vs_stopping'
        limit = float(self.model.param('ige_landing_wave_limit_m', 0.5))
        worst = max(float(environment.get('wave_height_m', 0.0)),
                    float(environment.get('wave_height_forecast_destination_m', 0.0)))
        if worst > limit:
            reasons.append(f'sea state {worst:.2f} m along the route exceeds the IGE envelope {limit:.2f} m')
            binding = binding or 'sea_state'
        capacity = float(metrics.get('battery_capacity_wh', self.model.param('battery_capacity_wh', 6000.0)))
        available = float(metrics.get('state_of_charge', 1.0)) * capacity
        reserve = float(self.model.param('energy_reserve_fraction', 0.2)) * capacity
        need = self.anticipator.power.energy_for_distance(length, speed_mps,
                                                          float(environment.get('wind_speed_mps', 0.0)))
        if available - need < reserve:
            reasons.append(f'energy after the trajectory {available - need:.0f} Wh < reserve {reserve:.0f} Wh')
            binding = binding or 'energy_reserve'
        if not reasons:
            reasons.append(f'length {length:.0f} m; energy {need:.0f} Wh; capabilities available; sea state within envelope')
        return (binding == ''), binding, reasons


def components_available(situation: Situation, names: Sequence[str]) -> bool:
    return all(situation.components.get(n) == AVAILABLE for n in names)
