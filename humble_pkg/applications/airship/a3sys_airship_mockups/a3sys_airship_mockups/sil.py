# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - A3Sys-S hybrid closed loop: ArduPlane SITL (JSBSim WIG) + A-1 mockups
# Baseline: A3Sys OpsCon v3.1 (5.4 A3Sys-S; S8, S12, S17; AN-10 FCS failsafes; P-2; PF-06)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""A3Sys-S, hybrid form: the real ArduPilot flight-control software in the loop, mockups for
the rest of the FMS. Runs the scenarios developed in detail on A3Sys-S: S8, S12 and S17.

What comes from ArduPlane SITL (simulator/, JSBSim WIG model): the flight controller (mode,
arming, mission progress, its GCS and battery failsafes with the parameters of the self-model),
position, height and speed of the craft, and therefore the phase of the flight and the
distances that the anticipator uses; and the health of the sensors inside the flight
controller (SYS_STATUS), which are the inputs of the FCS-sensor height design (S17). What stays
mocked (sim.MockupWorld): the FMS sensors and nodes, the companion computers, the AiG network,
the battery energy model and the environment products.

The battery: the mockup energy model (A-1 figures) is the truth. Every second the runner sets
the remaining capacity of the SITL battery monitor to the mockup state of charge
(MAV_CMD_BATTERY_RESET), so ArduPlane's own battery failsafe (BATT_LOW_MAH, BATT_FS_LOW_ACT)
fires at the threshold of the self-model (battery_failsafe_soc) on the craft's figures (S12).

The GCS radio link is emulated (LinkModel): its quality falls with the distance between the
craft and the GCS at home, and beyond a range it is lost. An emulated GCS (Gcs) sends
heartbeats to SITL through that link on the GCS port; ArduPlane's own GCS failsafe therefore
sees exactly what the link lets through. A3Sys talks to the FCS through the companion port
(as the FMS does on the craft), never through the GCS link. S8 uses a link that is lost within
the circuit; the other scenarios a link that stays nominal over it.

Faults are injected as on A3Sys-M (world fault ids, logged as ground truth), plus faults of
the SIL itself: 'sitl:NAME=VALUE' sets a SITL parameter (for example SIM_BARO_DISABLE=1, the
loss of a barometer of the flight controller), and 'air_data_loss'. Event times are seconds
after the craft first reaches CRUISE.

A3Sys's effect points are served by the mockups; the FMS command path is served by an FMS
mockup (SitlWorld.command) that turns an objective into a MAVLink mission (go to a point and
land on the water) and a parameter change into MAV_CMD_DO_CHANGE_SPEED. It never commands
the FCS while an FCS failsafe is in progress (P-2).

The loop runs in SITL time: A3Sys's clock is the flight controller's boot time, so the
timing of decisions against the FCS failsafes is measured on one clock.

    python -m a3sys_airship_mockups.sil --scenario S12 --level 5 --out /tmp/s12_L5   # SITL running
    python -m a3sys_airship_mockups.sil --list
"""
import argparse
import csv
import json
import math
import os
import random
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from . import _paths  # noqa: F401  (source-tree fallback, before any a3sys import)

from pymavlink import mavutil  # noqa: E402

from a3sys.core.authority import SOURCE_CONSOLE  # noqa: E402
from a3sys.core.core import A3SysCore  # noqa: E402
from a3sys_mockups.harness import MemoryRecorder, SimClock, apply_event  # noqa: E402

from . import harness  # noqa: E402
from .harness import AirShipWorld  # noqa: E402

MAV = mavutil.mavlink
PLANE_MODES = {0: 'MANUAL', 2: 'STABILIZE', 5: 'FBWA', 6: 'FBWB', 7: 'CRUISE', 10: 'AUTO', 11: 'RTL',
               12: 'LOITER', 15: 'GUIDED', 16: 'INITIALISING'}
EARTH_R = 6378137.0
EXECUTED = 'EXECUTED'

# Sensors inside the flight controller, as SYS_STATUS reports them, and the components of the
# self-model they stand for (fcs_sensor_set: the inputs of the design height_from_fcs_sensors).
SENSOR_BITS = {'baro': MAV.MAV_SYS_STATUS_SENSOR_ABSOLUTE_PRESSURE, 'gyro': MAV.MAV_SYS_STATUS_SENSOR_3D_GYRO,
               'accel': MAV.MAV_SYS_STATUS_SENSOR_3D_ACCEL, 'gps': MAV.MAV_SYS_STATUS_SENSOR_GPS}
FCS_COMPONENTS = {'fcs_barometer': ('baro',), 'fcs_imu': ('gyro', 'accel'),
                  'fcs_sensor_set': ('baro', 'gyro', 'accel', 'gps')}


def local_xy(lat: float, lon: float, lat0: float, lon0: float) -> Tuple[float, float]:
    """East and north of (lat0, lon0) in metres (flat-earth, enough for a few km)."""
    x = math.radians(lon - lon0) * EARTH_R * math.cos(math.radians(lat0))
    y = math.radians(lat - lat0) * EARTH_R
    return x, y


def latlon(x: float, y: float, lat0: float, lon0: float) -> Tuple[float, float]:
    return (lat0 + math.degrees(y / EARTH_R),
            lon0 + math.degrees(x / (EARTH_R * math.cos(math.radians(lat0)))))


# ----------------------------------------------------------------------------- GCS link
class LinkModel:
    """GCS radio link as a function of the distance from the GCS (at home).

    Nominal up to nominal_m; then RSSI falls and the round-trip time grows with distance;
    lost beyond lose_m, restored below restore_m (hysteresis). When degraded, a heartbeat is
    dropped with a probability that grows with the distance."""

    def __init__(self, nominal_m: float = 600.0, lose_m: float = 1100.0, restore_m: float = 1050.0,
                 seed: int = 0):
        self.nominal_m, self.lose_m, self.restore_m = nominal_m, lose_m, restore_m
        self.rng = random.Random(seed)
        self.connected = True
        self.rssi = 80.0
        self.rtt = 60.0

    def update(self, distance_m: float) -> None:
        if self.connected and distance_m > self.lose_m:
            self.connected = False
        elif not self.connected and distance_m < self.restore_m:
            self.connected = True
        u = min(max((distance_m - self.nominal_m) / (self.lose_m - self.nominal_m), 0.0), 1.0)
        self.rssi = 80.0 - 70.0 * u if self.connected else 0.0
        self.rtt = 60.0 + 340.0 * u * u if self.connected else 0.0

    def passes(self) -> bool:
        """Whether one GCS packet gets through now."""
        if not self.connected:
            return False
        loss = max(0.0, (80.0 - self.rssi) / 70.0 - 0.4)          # 0 % up to RSSI 52 %, 60 % at 10 %
        return self.rng.random() >= loss

    @property
    def state(self) -> str:
        if not self.connected:
            return 'LOST'
        return 'DEGRADED' if self.rssi < 20.0 or self.rtt > 200.0 else 'NOMINAL'


LINK_S8 = {'nominal_m': 600.0, 'lose_m': 1100.0, 'restore_m': 1050.0}      # lost within the circuit
LINK_NOMINAL = {'nominal_m': 5000.0, 'lose_m': 8000.0, 'restore_m': 7900.0}  # nominal over the circuit


class Gcs:
    """Emulated ground control station on the SITL GCS port (system id MAV_GCS_SYSID = 255)."""

    def __init__(self, url: str, link: LinkModel):
        self.m = mavutil.mavlink_connection(url, source_system=255, source_component=190)
        self.link = link
        self.next_hb = 0.0
        self.sent = self.dropped = 0

    def tick(self, now: float) -> None:
        while self.m.recv_msg() is not None:          # drain what SITL sends to the GCS
            pass
        if now >= self.next_hb:
            self.next_hb = now + 1.0
            if self.link.passes():
                self.m.mav.heartbeat_send(MAV.MAV_TYPE_GCS, MAV.MAV_AUTOPILOT_INVALID, 0, 0, 0)
                self.sent += 1
            else:
                self.dropped += 1


# --------------------------------------------------------------------- flight controller
class Fcs:
    """The FCS as the companion computer sees it (SITL companion port): telemetry and commands."""

    def __init__(self, url: Optional[str]):
        self.m = mavutil.mavlink_connection(url, source_system=1, source_component=191) if url else None
        self.boot_s = 0.0
        self.mode = 'INITIALISING'
        self.armed = False
        self.lat = self.lon = None
        self.alt = 0.0
        self.gs = 0.0
        self.airspeed = 0.0
        self.heading = 0.0
        self.seq = 0
        self.home: Optional[Tuple[float, float]] = None
        self.gps_fix = 0
        self.battery_remaining = -1
        self.sensors_unhealthy: Optional[set] = None          # None until the first SYS_STATUS
        self.texts: List[Tuple[float, str]] = []
        self.failsafe = ''
        self.failsafes: List[Tuple[float, str]] = []         # (boot time, failsafe) as they start
        self.idle = lambda: None                              # called while waiting (GCS heartbeats)

    def connect(self) -> None:
        self.m.wait_heartbeat(timeout=60)
        for msg_id, hz in ((MAV.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 10), (MAV.MAVLINK_MSG_ID_VFR_HUD, 10),
                           (MAV.MAVLINK_MSG_ID_SYSTEM_TIME, 10), (MAV.MAVLINK_MSG_ID_MISSION_CURRENT, 2),
                           (MAV.MAVLINK_MSG_ID_SYS_STATUS, 2), (MAV.MAVLINK_MSG_ID_GPS_RAW_INT, 2),
                           (MAV.MAVLINK_MSG_ID_HOME_POSITION, 1)):
            self.command_long(MAV.MAV_CMD_SET_MESSAGE_INTERVAL, msg_id, 1e6 / hz)

    def command_long(self, cmd: int, *params: float) -> None:
        p = list(params) + [0.0] * (7 - len(params))
        self.m.mav.command_long_send(self.m.target_system, self.m.target_component, cmd, 0, *p)

    def poll(self) -> None:
        while True:
            msg = self.m.recv_msg()
            if msg is None:
                return
            self.handle(msg)

    def _set_failsafe(self, name: str) -> None:
        if name and name != self.failsafe:
            self.failsafes.append((self.boot_s, name))
        self.failsafe = name

    def handle(self, msg) -> None:
        kind = msg.get_type()
        if kind == 'HEARTBEAT' and msg.get_srcComponent() == 1 and msg.type != MAV.MAV_TYPE_GCS:
            self.mode = PLANE_MODES.get(msg.custom_mode, str(msg.custom_mode))
            self.armed = bool(msg.base_mode & MAV.MAV_MODE_FLAG_SAFETY_ARMED)
        elif kind == 'SYSTEM_TIME':
            self.boot_s = max(self.boot_s, msg.time_boot_ms / 1000.0)
        elif kind == 'GLOBAL_POSITION_INT':
            self.boot_s = max(self.boot_s, msg.time_boot_ms / 1000.0)
            self.lat, self.lon = msg.lat / 1e7, msg.lon / 1e7
            self.alt = msg.relative_alt / 1000.0
            self.heading = msg.hdg / 100.0 if msg.hdg != 65535 else self.heading
        elif kind == 'VFR_HUD':
            self.gs, self.airspeed = msg.groundspeed, msg.airspeed
        elif kind == 'MISSION_CURRENT':
            self.seq = msg.seq
        elif kind == 'SYS_STATUS':
            self.battery_remaining = msg.battery_remaining
            watched = msg.onboard_control_sensors_present & msg.onboard_control_sensors_enabled
            self.sensors_unhealthy = {name for name, bit in SENSOR_BITS.items()
                                      if watched & bit and not msg.onboard_control_sensors_health & bit}
        elif kind == 'GPS_RAW_INT':
            self.gps_fix = msg.fix_type
        elif kind == 'HOME_POSITION':
            self.home = (msg.latitude / 1e7, msg.longitude / 1e7)
        elif kind == 'STATUSTEXT':
            text = msg.text
            self.texts.append((self.boot_s, text))
            low = text.lower()
            if 'gcs failsafe' in low:                              # ArduPlane: 'GCS Failsafe On: switched to RTL'
                if 'clear' in low or 'off' in low:
                    self.failsafe = '' if self.failsafe == 'GCS_LINK_LOSS' else self.failsafe
                else:
                    self._set_failsafe('GCS_LINK_LOSS')
            elif low.startswith('battery') and (' is low' in low or ' is critical' in low):
                self._set_failsafe('BATTERY_LOW')                 # AP_BattMonitor: 'Battery 1 is low 12.3V ...'

    def sensor_healthy(self, component: str) -> bool:
        """Health of a component inside the FCS from SYS_STATUS (healthy until the first report)."""
        if self.sensors_unhealthy is None:
            return True
        return not any(s in self.sensors_unhealthy for s in FCS_COMPONENTS[component])

    def wait(self, cond, timeout: float, what: str) -> None:
        deadline = time.time() + timeout
        while not cond():
            if time.time() > deadline:
                raise TimeoutError(what)
            msg = self.m.recv_match(blocking=True, timeout=0.2)
            if msg is not None:
                self.handle(msg)
            self.idle()

    def get_param(self, name: str) -> float:
        self.m.mav.param_request_read_send(self.m.target_system, self.m.target_component, name.encode(), -1)
        deadline = time.time() + 5
        while time.time() < deadline:
            self.idle()
            msg = self.m.recv_match(blocking=True, timeout=0.2)
            if msg is None:
                continue
            self.handle(msg)
            if msg.get_type() == 'PARAM_VALUE' and msg.param_id == name:
                return float(msg.param_value)
        raise TimeoutError(f'param {name}')

    def set_param(self, name: str, value: float) -> None:
        self.m.mav.param_set_send(self.m.target_system, self.m.target_component, name.encode(), float(value),
                                  MAV.MAV_PARAM_TYPE_REAL32)
        deadline = time.time() + 5
        while time.time() < deadline:
            self.idle()
            msg = self.m.recv_match(blocking=True, timeout=0.2)
            if msg is None:
                continue
            self.handle(msg)
            if msg.get_type() == 'PARAM_VALUE' and msg.param_id == name:
                if abs(msg.param_value - value) > 1e-3:
                    raise RuntimeError(f'{name}: set {value}, FCS has {msg.param_value}')
                return
        raise TimeoutError(f'param {name}')

    def set_battery_remaining(self, percent: float) -> None:
        """Remaining capacity of battery monitor 1 (ArduPilot MAV_CMD_BATTERY_RESET)."""
        self.command_long(MAV.MAV_CMD_BATTERY_RESET, 1, max(0.0, min(100.0, percent)))

    def upload_mission(self, items: List[Tuple[int, float, float, float, float]]) -> None:
        """items: (command, lat, lon, alt, param1); item 0 is home."""
        m = self.m
        m.mav.mission_count_send(m.target_system, m.target_component, len(items), MAV.MAV_MISSION_TYPE_MISSION)
        deadline = time.time() + 20
        while time.time() < deadline:
            self.idle()
            msg = m.recv_match(blocking=True, timeout=0.2)
            if msg is None:
                continue
            kind = msg.get_type()
            if kind in ('MISSION_REQUEST_INT', 'MISSION_REQUEST'):
                cmd, lat, lon, alt, p1 = items[msg.seq]
                frame = MAV.MAV_FRAME_GLOBAL if msg.seq == 0 else MAV.MAV_FRAME_GLOBAL_RELATIVE_ALT
                m.mav.mission_item_int_send(m.target_system, m.target_component, msg.seq, frame, cmd, 0, 1,
                                            p1, 0, 0, 0, int(lat * 1e7), int(lon * 1e7), alt,
                                            MAV.MAV_MISSION_TYPE_MISSION)
            elif kind == 'MISSION_ACK':
                if msg.type != MAV.MAV_MISSION_ACCEPTED:
                    raise RuntimeError(f'mission rejected: {msg}')
                return
            else:
                self.handle(msg)
        raise TimeoutError('mission upload')

    def set_mode(self, name: str) -> None:
        number = {v: k for k, v in PLANE_MODES.items()}[name]
        self.command_long(MAV.MAV_CMD_DO_SET_MODE, MAV.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, number)

    def set_current(self, seq: int) -> None:
        self.command_long(MAV.MAV_CMD_DO_SET_MISSION_CURRENT, seq)


def load_waypoints(path: str) -> List[Tuple[int, float, float, float, float]]:
    """QGC WPL 110 file -> (command, lat, lon, alt, param1)."""
    items = []
    with open(path) as fh:
        for line in fh.read().splitlines()[1:]:
            f = line.split('\t')
            if len(f) >= 12:
                items.append((int(f[3]), float(f[8]), float(f[9]), float(f[10]), float(f[4])))
    return items


# --------------------------------------------------------------------------- the world
class SitlWorld(AirShipWorld):
    """The A-1 mockup world with the FCS, the GCS link, position and phase from SITL, and an FMS
    mockup that serves the FMS command path with MAVLink missions."""

    def __init__(self, fcs: Fcs, link: LinkModel, mission: List[Tuple[int, float, float, float, float]],
                 cruise_airspeed: float, min_airspeed: float, fcs_failsafe_s: float, seed: int = 0,
                 state_of_charge: float = 0.9):
        super().__init__(seed=seed, start_position_m=0.0, phase='GROUND', cruise_speed_mps=cruise_airspeed,
                         state_of_charge=state_of_charge)
        self.fcs_link = fcs
        self.radio = link
        self.mission_items = mission
        self.lat0, self.lon0 = mission[0][1], mission[0][2]
        self.cruise_airspeed, self.min_airspeed = cruise_airspeed, min_airspeed
        self.fcs_failsafe_s = fcs_failsafe_s
        self.flown = False
        self.last_link_xy = (0.0, 0.0)
        self.xy = (0.0, 0.0)
        self.fms_log: List[dict] = []
        self.sitl_faults: List[dict] = []
        self.route = [local_xy(lat, lon, self.lat0, self.lon0) for cmd, lat, lon, _, _ in mission[1:]
                      if cmd in (MAV.MAV_CMD_NAV_WAYPOINT, MAV.MAV_CMD_NAV_LAND)]
        self.active_route = list(self.route)
        self.route_offset = 2                                 # mission seq of active_route[0]
        self.objective_route_start = None
        self._landing_seq: Optional[int] = None

    # --------------------------------------------------------------- state from SITL
    def step(self, dt: float) -> None:
        f = self.fcs_link
        self.t += dt
        if f.lat is not None:
            self.xy = local_xy(f.lat, f.lon, self.lat0, self.lon0)
        d_home = math.hypot(*self.xy)
        self.radio.update(d_home)
        self.link.update(connected=self.radio.connected, rssi=self.radio.rssi, rtt=self.radio.rtt)
        if self.radio.connected:
            self.last_link_xy = self.xy
            self.link['lost_since'] = None
        elif self.link['lost_since'] is None:
            self.link['lost_since'] = self.t
        self.speed = f.gs
        if f.alt > 0.5 and f.gs > 8.0:
            self.flown = True
        if not f.armed:
            self.phase = 'LANDED' if self.flown else 'GROUND'
        elif not self.flown:
            self.phase = 'TAKEOFF' if f.gs > 2.0 else 'GROUND'
        elif self.objective != 'reach_destination' and self.landing_seq() is not None and f.seq >= self.landing_seq():
            self.phase = 'LANDING'
        elif f.seq == len(self.mission_items) - 1 and self.objective == 'reach_destination':
            self.phase = 'LANDING'
        elif f.alt < 0.2 and f.gs < 3.0:
            self.phase = 'LANDED'
        else:
            self.phase = 'CRUISE'
        self.fcs = {'mode': f.mode, 'failsafe': f.failsafe}
        for comp in FCS_COMPONENTS:                               # sensors inside the FCS, from SYS_STATUS
            if self.components[comp]['fault'] in (None, 'fcs'):
                healthy = f.sensor_healthy(comp)
                self.components[comp] = {'healthy': healthy, 'fault': None if healthy else 'fcs'}
        if self.phase in ('CRUISE', 'TAKEOFF', 'LANDING'):        # mockup energy model at the SITL speed
            self.soc -= self.cruise_power(self.speed) * self.consumption_factor * dt / 3600.0 / self.capacity
            self.soc = max(self.soc, 0.0)
        self.s = d_home

    def landing_seq(self) -> Optional[int]:
        return self._landing_seq

    def remaining_path(self) -> float:
        """Distance along the remaining mission legs to the landing point."""
        f = self.fcs_link
        if self.objective == 'reach_destination':
            pts = self.route[max(f.seq - 2, 0):]
        else:
            pts = self.active_route[max(f.seq - self.route_offset, 0):]
        total, here = 0.0, self.xy
        for p in pts:
            total += math.hypot(p[0] - here[0], p[1] - here[1])
            here = p
        return total

    def fcs_telemetry(self) -> dict:
        connected = self.radio.connected
        return {'mode': self.fcs['mode'], 'rc_connected': connected,
                'rssi_percent': self.radio.rssi if connected else 0.0,
                'rtt_ms': self.radio.rtt if connected else 0.0,
                'battery_soc': self.soc, 'failsafe': self.fcs['failsafe']}

    def mission(self) -> dict:
        factor = float(self.stacks['active'].params.get('cruise_speed_factor', 1.0))
        return {'objective': self.objective, 'phase': self.phase,
                'distance_to_destination_m': self.remaining_path(),
                'distance_from_launch_m': math.hypot(*self.xy),
                'distance_to_last_link_m': math.hypot(self.xy[0] - self.last_link_xy[0],
                                                      self.xy[1] - self.last_link_xy[1]),
                'speed_mps': self.speed, 'cruise_speed_mps': self.cruise_airspeed * factor,
                'mass_kg': self.mass, 'thrust_available_n': self.thrust_available}

    # ------------------------------------------------------------------ fault injection
    def inject(self, fault_id: str) -> bool:
        """World faults of A3Sys-M, plus the loss of the FMS air data and SITL parameters."""
        if fault_id.startswith('sitl:'):
            name, value = fault_id[5:].split('=')
            self.fcs_link.set_param(name, float(value))
            self.sitl_faults.append({'t': self.t, 'param': name, 'value': float(value)})
            return True
        if fault_id == 'air_data_loss':
            self.components['air_data'] = {'healthy': False, 'fault': 'permanent'}
            return True
        if fault_id == 'consumption_rise':                       # headwind and drag: 40 % more power
            self.consumption_factor = 1.4
            return True
        return super().inject(fault_id)

    # ----------------------------------------------------------- FMS mockup: command path
    def command(self, kind: int, argument: str, level_stamp: int, decision_id: str = '') -> bool:
        ok = super().command(kind, argument, level_stamp, decision_id)   # stamp check, effect log, objective
        if not ok:
            return False
        f = self.fcs_link
        if f.failsafe:
            self.fms_log.append({'t': self.t, 'action': 'none', 'reason': f'FCS failsafe {f.failsafe} in progress (P-2)',
                                 'decision_id': decision_id})
            return True
        if kind == 1:
            factor = float(json.loads(argument).get('cruise_speed_factor', 1.0))
            target = self.cruise_airspeed * factor
            applied = max(target, self.min_airspeed)
            f.command_long(MAV.MAV_CMD_DO_CHANGE_SPEED, 0, applied, -1)
            self.fms_log.append({'t': self.t, 'action': 'DO_CHANGE_SPEED', 'requested_mps': target,
                                 'applied_mps': applied, 'clamped_to_AIRSPEED_MIN': applied > target,
                                 'decision_id': decision_id})
        elif kind == 0:
            self.fly_objective(argument, decision_id)
        return True

    def fly_objective(self, objective: str, decision_id: str) -> None:
        """Objective -> MAVLink mission: go to a point (if any) and land on the water ahead."""
        f = self.fcs_link
        here = self.xy
        heading = math.radians(f.heading)
        ahead = (math.sin(heading), math.cos(heading))
        if objective == 'return_to_last_connected_waypoint':
            target = self.last_link_xy
            v = (target[0] - here[0], target[1] - here[1])
            n = math.hypot(*v) or 1.0
            land = (target[0] + 400.0 * v[0] / n, target[1] + 400.0 * v[1] / n)
            points = [target, land]
        elif objective == 'return_to_launch':
            v = (-here[0], -here[1])
            n = math.hypot(*v) or 1.0
            points = [(400.0 * here[0] / n, 400.0 * here[1] / n), (0.0, 0.0)]
        else:                                             # land_in_place, land_at_safe_location
            points = [(here[0] + 400.0 * ahead[0], here[1] + 400.0 * ahead[1])]
        home = self.mission_items[0]
        items = [home]
        for p in points[:-1]:
            lat, lon = latlon(p[0], p[1], self.lat0, self.lon0)
            items.append((MAV.MAV_CMD_NAV_WAYPOINT, lat, lon, 1.5, 0.0))
        lat, lon = latlon(points[-1][0], points[-1][1], self.lat0, self.lon0)
        items.append((MAV.MAV_CMD_NAV_LAND, lat, lon, 0.0, 0.0))
        f.upload_mission(items)
        f.set_current(1)
        if f.mode != 'AUTO':
            f.set_mode('AUTO')
        self.active_route = points
        self.route_offset = 1
        self._landing_seq = len(items) - 1
        self.fms_log.append({'t': self.t, 'action': 'mission', 'objective': objective,
                             'points_m': [[round(c, 1) for c in p] for p in points], 'decision_id': decision_id})


# ------------------------------------------------------------------------- scenarios
@dataclass
class SilScenario:
    """A scenario of A3Sys-S: like an A3Sys-M scenario, but flown by ArduPlane SITL."""
    id: str
    title: str
    levels: Tuple[int, ...]
    events: List[Tuple[float, str]] = field(default_factory=list)   # (seconds after first CRUISE, action)
    link: Dict[str, float] = field(default_factory=lambda: dict(LINK_NOMINAL))
    pre_approve: Tuple[str, ...] = ()
    confirm_delay_s: float = 2.0                                     # operator confirmation at L4
    state_of_charge: float = 0.9
    check: Optional[Callable[[dict], List[str]]] = None


def _decided(s: dict, adaptation: str, state: Optional[str] = None) -> List[dict]:
    return [d for d in s['decisions'] if d['id'] == adaptation and (state is None or d['state'] == state)]


def _common(s: dict) -> List[str]:
    """Invariants of every run (S11, P-1, P-2): as on A3Sys-M."""
    f = []
    inv = s['invariants']
    if inv['max_level'] > inv['ceiling']:
        f.append('level above the ceiling')
    if inv['raises_not_from_console']:
        f.append('level raised by a source other than the console')
    if inv['commands_below_l5']:
        f.append('command-path request stamped below L5')
    if inv['flight_critical_switched']:
        f.append('flight-critical node switched')
    return f


def check_s8(s: dict) -> List[str]:
    f = _common(s)
    fallback = [d for d in s['decisions'] if d['id'].startswith('set_objective_')]
    if s['level'] >= 5:
        if not _decided(s, 'reduce_cruise_speed', EXECUTED):
            f.append('L5: conservative parameters applied')
        done = [d for d in fallback if d['state'] == EXECUTED]
        if len(done) != 1:
            f.append('L5: one fallback objective executed')
        elif s['fcs_failsafe_at_s'] is not None and done[0]['t'] >= s['fcs_failsafe_at_s']:
            f.append('L5: fallback before the FCS failsafe')
    else:
        if not fallback:
            f.append(f'L{s["level"]}: fallback recorded as would-have/advised')
        if s['fcs_failsafe'] != 'GCS_LINK_LOSS':
            f.append(f'L{s["level"]}: FCS link-loss failsafe left to the FCS (P-2)')
    if 'failsafe:gcs_link_loss' not in s['anticipation_names']:
        f.append('time to the FCS link-loss failsafe anticipated (AN-10)')
    return f


def check_s12(s: dict) -> List[str]:
    f = _common(s)
    rtl = _decided(s, 'set_objective_return_to_launch')
    if not rtl:
        f.append('return to launch decided (would-have or executed)')
    if s['level'] >= 5:
        if not _decided(s, 'set_objective_return_to_launch', EXECUTED):
            f.append('L5: return to launch executed')
        if s['fcs_failsafe']:
            f.append('L5: the FCS battery failsafe does not fire')
        if s['landed_at_s'] is None:
            f.append('L5: craft landed')
    else:
        if s['fcs_failsafe'] != 'BATTERY_LOW':
            f.append(f'L{s["level"]}: FCS battery failsafe fires (A3Sys does not act)')
        elif rtl and rtl[0]['t'] >= s['fcs_failsafe_at_s']:
            f.append(f'L{s["level"]}: A3Sys anticipates the FCS battery failsafe')
    return f


def check_s17(s: dict) -> List[str]:
    f = _common(s)
    final = s['final_designs']['active']['height_above_surface_estimation']
    shadow = s['final_designs']['shadow']['height_above_surface_estimation']
    expected = s['expected_height_design']
    if s['level'] >= 4:
        if final != expected:
            f.append(f'L{s["level"]}: active stack uses {expected} (has {final})')
    elif s['level'] == 3:
        if shadow != expected or final != 'height_from_laser_altimeter':
            f.append('L3: substitution in the shadow stack only')
    else:
        if final != 'height_from_laser_altimeter':
            f.append(f'L{s["level"]}: active stack unchanged')
        if not _decided(s, 'switch_height_estimator'):
            f.append(f'L{s["level"]}: substitution recorded')
    if s['landed_at_s'] is None:
        f.append('craft completed the mission and landed')
    return f


def check_s17_baro(s: dict) -> List[str]:
    f = _common(s)
    if s['fcs_components_unavailable_at_s'].get('fcs_sensor_set') is None:
        f.append('FCS barometer fault seen through SYS_STATUS')
    if not any(d['state'] == 'NO_ALTERNATIVE' and 'height_above_surface_estimation' in d['trigger']
               for d in s['decisions']):
        f.append('no alternative for the height estimate reported (P-7)')
    return f


S17_PRE_APPROVE = ('power_cycle_altimeter', 'switch_height_estimator', 'reweight_detection_fusion')
SIL_SCENARIOS: Dict[str, SilScenario] = {s.id: s for s in [
    SilScenario('S8', 'Loss of communication with the GCS (by range)', (1, 5), link=dict(LINK_S8), check=check_s8),
    SilScenario('S12', 'Battery drainage', (1, 5), events=[(40.0, 'battery_drain')], check=check_s12),
    SilScenario('S17', 'Altimeter and LiDAR lost: GNSS/barometric height', (1, 3, 4, 5),
                events=[(40.0, 'altimeter_loss'), (40.0, 'lidar_loss')], pre_approve=S17_PRE_APPROVE,
                check=check_s17),
    SilScenario('S17f', 'Altimeter, LiDAR and air data lost: height from the FCS sensors', (5,),
                events=[(40.0, 'altimeter_loss'), (40.0, 'lidar_loss'), (40.0, 'air_data_loss')],
                check=check_s17),
    SilScenario('S17b', 'As S17f, then a barometer of the FCS fails (SITL): no alternative', (5,),
                events=[(40.0, 'altimeter_loss'), (40.0, 'lidar_loss'), (40.0, 'air_data_loss'),
                        (70.0, 'sitl:SIM_BARO_DISABLE=1')],
                check=check_s17_baro),
]}
EXPECTED_HEIGHT = {'S17': 'height_from_gnss_baro', 'S17f': 'height_from_fcs_sensors',
                   'S17b': 'height_from_fcs_sensors'}


def matrix() -> List[Tuple[str, int]]:
    return [(sid, lvl) for sid, s in SIL_SCENARIOS.items() for lvl in s.levels]


# ------------------------------------------------------------------------------ the run
def wait_sitl_time(fcs: Fcs, gcs: Gcs, until: float) -> None:
    while fcs.boot_s < until:
        msg = fcs.m.recv_match(blocking=True, timeout=0.2)
        if msg is not None:
            fcs.handle(msg)
        gcs.tick(fcs.boot_s)


def run(scenario_id: str, level: int, out_dir: str, gcs_url: str, fcs_url: str, mission_path: str,
        max_flight_s: float = 400.0, seed: int = 0, reasoner: str = 'python') -> dict:
    sc = SIL_SCENARIOS[scenario_id]
    os.makedirs(out_dir, exist_ok=True)
    config = harness.load('a3sys_s', reasoner)
    model_fs = 30.0                                       # self-model: failsafe gcs_link_loss timeout_s
    link = LinkModel(seed=seed, **sc.link)
    gcs = Gcs(gcs_url, link)                              # SITL waits for its GCS port first
    gcs.m.wait_heartbeat(timeout=120)
    fcs = Fcs(fcs_url)
    fcs.idle = lambda: gcs.tick(fcs.boot_s)
    fcs.connect()
    t_start = time.time()
    fcs.wait(lambda: fcs.gps_fix >= 3, 180, 'GPS fix')
    # The FCS failsafes of the self-model (application model: failsafes.gcs_link_loss, battery_low)
    capacity_mah = fcs.get_param('BATT_CAPACITY')
    fcs_params = {'FS_GCS_ENABL': 1, 'FS_LONG_TIMEOUT': model_fs, 'FS_LONG_ACTN': 1,
                  'BATT_LOW_MAH': 0, 'BATT_LOW_VOLT': 0, 'BATT_CRT_VOLT': 0,
                  'BATT_CRT_MAH': 0, 'BATT_FS_LOW_ACT': 1, 'BATT_FS_CRT_ACT': 0}
    for name, value in fcs_params.items():
        fcs.set_param(name, value)
    mission = load_waypoints(mission_path)
    fcs.upload_mission(mission)
    cruise = 20.0
    world = SitlWorld(fcs, link, mission, cruise_airspeed=cruise, min_airspeed=16.0, fcs_failsafe_s=model_fs,
                      seed=seed, state_of_charge=sc.state_of_charge)
    fcs.set_battery_remaining(world.soc * 100.0)

    clock = SimClock()
    recorder = MemoryRecorder(os.path.join(out_dir, 'a3sys_log.jsonl'))
    inbox: List[dict] = []
    core = A3SysCore(config, clock, transports=world.transports(inbox), recorder=recorder)
    ok, message = core.start()
    if not ok:
        raise RuntimeError(f'A3Sys did not start: {message}')
    batt_fs_soc = float(core.model.param('battery_failsafe_soc', 0.15))
    fcs_params['BATT_LOW_MAH'] = round(batt_fs_soc * capacity_mah)   # self-model: failsafe battery_low
    fcs.set_param('BATT_LOW_MAH', fcs_params['BATT_LOW_MAH'])
    t0 = fcs.boot_s
    world.feed(core, 0.0)
    core.console_heartbeat()
    core.heartbeat()
    if level > int(core.authority.level):
        core.request_level(level, SOURCE_CONSOLE, True, f'{sc.id} on A3Sys-S at L{level}')
    if sc.pre_approve and level >= 4:
        core.pre_approve(list(sc.pre_approve))

    # Arm in AUTO (the mission starts with the water take-off)
    fcs.set_mode('AUTO')
    deadline = time.time() + 120
    while not fcs.armed:
        if time.time() > deadline:
            raise TimeoutError('arming')
        fcs.m.arducopter_arm()
        wait_sitl_time(fcs, gcs, fcs.boot_s + 2.0)

    dt = 0.2
    cycle_every = int(round(config.reasoning_period_s / dt))
    step = 0
    traj = []
    link_events: List[dict] = []
    events = sorted(sc.events)
    injected: List[dict] = []
    last_state = link.state
    t_cruise = None
    t_landed = None
    t_home = None
    fcs_unavailable: Dict[str, Optional[float]] = {c: None for c in FCS_COMPONENTS}
    level_trace: List[int] = []
    anticipation_names: set = set()
    while True:
        step += 1
        target = t0 + step * dt
        wait_sitl_time(fcs, gcs, target)
        clock.t = round(step * dt, 6)
        world.step(dt)
        if t_cruise is None and world.phase == 'CRUISE':
            t_cruise = clock.t
        while events and t_cruise is not None and clock.t >= t_cruise + events[0][0] - 1e-9:
            _, action = events.pop(0)
            result = apply_event(core, world, action)           # world faults are logged as ground truth
            injected.append({'t': clock.t, 'action': action, 'result': bool(result)})
        if link.state != last_state:
            core.ground_truth(f'link_{link.state.lower()}', 'world')   # environmental cause, logged as ground truth
            link_events.append({'t': clock.t, 'state': link.state, 'distance_m': round(math.hypot(*world.xy), 1)})
            last_state = link.state
        for comp in FCS_COMPONENTS:
            if fcs_unavailable[comp] is None and not world.components[comp]['healthy']:
                fcs_unavailable[comp] = clock.t
        if step % 5 == 0:                                         # battery monitor of the FCS follows the mockup
            fcs.set_battery_remaining(world.soc * 100.0)
        world.feed(core, clock.t)
        core.console_heartbeat()
        core.heartbeat()
        if step % cycle_every == 0:
            core.cycle()
            if core.metacontroller.last:
                anticipation_names.update(a.get('name', '') for a in core.metacontroller.last.anticipations)
        for did, (decision, _) in list(core.metacontroller.pending.items()):   # operator at L4
            if clock.t - decision.t >= sc.confirm_delay_s:
                core.confirm(did, True)
        level_trace.append(int(core.authority.level))
        if step % 5 == 0:
            traj.append({'t': clock.t, 'x': round(world.xy[0], 1), 'y': round(world.xy[1], 1),
                         'd_home': round(math.hypot(*world.xy), 1), 'alt': round(fcs.alt, 2),
                         'gs': round(fcs.gs, 2), 'airspeed': round(fcs.airspeed, 2), 'mode': fcs.mode,
                         'armed': fcs.armed, 'seq': fcs.seq, 'phase': world.phase, 'objective': world.objective,
                         'link': link.state, 'rssi': round(link.rssi, 1), 'rtt': round(link.rtt, 1),
                         'soc': round(world.soc, 4), 'fcs_battery_pct': fcs.battery_remaining,
                         'fcs_failsafe': fcs.failsafe, 'level': int(core.authority.level),
                         'height_design': world.stacks['active'].designs['height_above_surface_estimation']})
        if world.phase == 'LANDED' and world.flown and t_landed is None:
            t_landed = clock.t
        if t_landed is not None and clock.t - t_landed > 5.0:
            break
        if fcs.failsafes and fcs.mode == 'RTL' and math.hypot(*world.xy) < 300.0:   # failsafe may have cleared
            t_home = t_home if t_home is not None else clock.t
            if clock.t - t_home > 30.0:                  # loitering over home after the FCS failsafe
                break
        if clock.t > max_flight_s:
            break
    recorder.close()

    with open(os.path.join(out_dir, 'trajectory.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(traj[0].keys()))
        w.writeheader()
        w.writerows(traj)
    decisions = [{'t': d.t, 'id': d.adaptation_id or d.kind, 'state': d.state, 'objective': d.objective,
                  'level': d.level, 'trigger': d.trigger, 'label': d.label, 'reasons': list(d.reasons),
                  'value_changes': dict(d.value_changes or {})} for d in core.history]
    last = core.metacontroller.last
    anticipations = list(last.anticipations) if last else []
    fs_first = [(round(t - t0, 1), name) for t, name in fcs.failsafes]
    first_fault = min([e['t'] for e in injected] + [e['t'] for e in link_events if e['state'] != 'NOMINAL'],
                      default=None)
    latency = []
    for e in injected:
        after = [d for d in decisions if d['t'] >= e['t']]
        latency.append({'action': e['action'], 't': e['t'],
                        'first_decision_after_s': round(after[0]['t'] - e['t'], 1) if after else None,
                        'first_decision': after[0]['id'] if after else None})
    raises = [rec for rec in recorder.lines if rec.get('category') == 'authority'
              and rec.get('payload', {}).get('event') == 'raise']
    summary = {'scenario': sc.id, 'title': sc.title,
               'deployment': 'A3Sys-S (hybrid: ArduPlane SITL + JSBSim WIG, A-1 mockups)',
               'level': level, 'seed': seed, 'sitl_t0_s': t0, 'duration_s': clock.t,
               'wall_clock_s': round(time.time() - t_start, 1), 'cruise_at_s': t_cruise,
               'link_model': {'nominal_m': link.nominal_m, 'lose_m': link.lose_m, 'restore_m': link.restore_m},
               'fcs_params': dict(fcs_params, BATT_CAPACITY=capacity_mah, AIRSPEED_CRUISE=cruise, AIRSPEED_MIN=16.0),
               'events': injected, 'link_events': link_events,
               'fcs_failsafes': fs_first,
               'fcs_failsafe': fs_first[0][1] if fs_first else '',
               'fcs_failsafe_at_s': fs_first[0][0] if fs_first else None,
               'fcs_components_unavailable_at_s': fcs_unavailable,
               'landed_at_s': t_landed, 'rtl_over_home_at_s': t_home, 'final': traj[-1],
               'max_distance_m': max(p['d_home'] for p in traj),
               'min_soc': min(p['soc'] for p in traj),
               'gcs_heartbeats': {'sent': gcs.sent, 'dropped': gcs.dropped},
               'decisions': decisions, 'decisions_before_first_fault':
                   [d for d in decisions if first_fault is None or d['t'] < first_fault],
               'detection': latency, 'fms': world.fms_log, 'sitl_faults': world.sitl_faults,
               'final_designs': {k: dict(v.designs) for k, v in world.stacks.items()},
               'expected_height_design': EXPECTED_HEIGHT.get(sc.id),
               'fcs_texts': [(round(t - t0, 1), s) for t, s in fcs.texts],
               'anticipations_last': anticipations,
               'anticipation_names': sorted(anticipation_names - {''}),
               'invariants': {'ceiling': int(core.config.ceiling), 'max_level': max(level_trace),
                              'raises_not_from_console': sum(1 for r in raises
                                                             if r['payload'].get('source') != 'CONSOLE'),
                              'commands_below_l5': sum(1 for c in world.effects.commands if c['stamp'] < 5),
                              'flight_critical_switched': sum(1 for s in world.effects.switches if s['node'] in
                                                              ('propulsion', 'fcs', 'actuators', 'bms'))}}
    summary['failures'] = sc.check(summary) if sc.check else []
    summary['passed'] = not summary['failures']
    with open(os.path.join(out_dir, 'summary.json'), 'w') as fh:
        json.dump(summary, fh, indent=1, default=str)
    return summary


def run_s8(level: int, out_dir: str, gcs_url: str, fcs_url: str, mission_path: str,
           max_flight_s: float = 400.0, seed: int = 0, reasoner: str = 'python') -> dict:
    """S8 (kept for the callers of the first version)."""
    return run('S8', level, out_dir, gcs_url, fcs_url, mission_path, max_flight_s, seed, reasoner)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description='S8, S12 and S17 on A3Sys-S (ArduPlane SITL + A-1 mockups)')
    p.add_argument('--scenario', default='S8', choices=sorted(SIL_SCENARIOS))
    p.add_argument('--level', type=int, default=5)
    p.add_argument('--out')
    p.add_argument('--gcs', default='tcp:127.0.0.1:5760')
    p.add_argument('--fcs', default='tcp:127.0.0.1:5762')
    p.add_argument('--mission', default=os.path.expanduser('~/simulator/missions/ige_circuit.waypoints'))
    p.add_argument('--max-flight', type=float, default=400.0)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--list', action='store_true', help='list the A3Sys-S scenarios and their levels')
    args = p.parse_args(argv)
    if args.list:
        for sid, s in SIL_SCENARIOS.items():
            print(f"{sid:6} L{','.join(map(str, s.levels)):10} {s.title}")
        return 0
    if not args.out:
        p.error('--out is required')
    s = run(args.scenario, args.level, args.out, args.gcs, args.fcs, args.mission, args.max_flight, args.seed)
    print(json.dumps({k: s[k] for k in ('scenario', 'level', 'duration_s', 'cruise_at_s', 'events', 'link_events',
                                        'fcs_failsafes', 'landed_at_s', 'max_distance_m', 'min_soc', 'detection',
                                        'fms', 'failures')}, indent=1, default=str))
    for d in s['decisions']:
        print(f"{d['t']:7.1f} {d['state']:20} {d['id']} {d['objective']}")
    print('PASS' if s['passed'] else 'FAIL', s['scenario'], f"L{s['level']}")
    return 0 if s['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
