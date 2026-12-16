#!/usr/bin/env python3
# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487)
# System  : AIRSHIP simulator - fly a mission with the WIG craft and log the flight
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Upload a mission, arm the craft in AUTO and print the flight once a second.

Works with either simulator (scripts/run_gazebo.sh or scripts/run_jsbsim.sh). Connect to a
MAVProxy output or straight to SITL:

    scripts/fly_mission.py                                  # udp:127.0.0.1:14551
    scripts/fly_mission.py --connect tcp:127.0.0.1:5760     # SITL, no MAVProxy
    scripts/fly_mission.py --mission missions/ige_circuit.waypoints --timeout 600

Exit status 0 when the mission ends with the craft disarmed on the water, 1 otherwise.
"""
import argparse
import math
import sys
import time
from pathlib import Path

from pymavlink import mavutil, mavwp

SIM_DIR = Path(__file__).resolve().parent.parent


def load_mission(path):
    """Read a QGC WPL 110 file with pymavlink's loader."""
    loader = mavwp.MAVWPLoader()
    if loader.load(str(path)) == 0:
        raise ValueError(f"{path}: no mission items")
    return loader


def upload_mission(master, loader):
    """Mission protocol: MISSION_COUNT, then the item asked for by each request."""
    mav = master.mav
    mav.mission_clear_all_send(master.target_system, master.target_component)
    master.recv_match(type="MISSION_ACK", blocking=True, timeout=5)  # ack of the clear
    mav.mission_count_send(master.target_system, master.target_component, loader.count())
    deadline = time.time() + 30
    while time.time() < deadline:
        msg = master.recv_match(type=["MISSION_REQUEST_INT", "MISSION_REQUEST", "MISSION_ACK",
                                      "STATUSTEXT"], blocking=True, timeout=5)
        if msg is None:
            continue
        kind = msg.get_type()
        if kind == "STATUSTEXT":
            print("  FCS:", msg.text)
        elif kind == "MISSION_ACK":
            if msg.type == mavutil.mavlink.MAV_MISSION_ACCEPTED:
                return
            raise RuntimeError(f"mission rejected: {msg}")
        else:
            item = loader.wp(msg.seq)
            item.target_system = master.target_system
            item.target_component = master.target_component
            master.mav.send(item)
    raise RuntimeError("mission upload timed out")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--connect", default="udp:127.0.0.1:14551")
    parser.add_argument("--mission", default=str(SIM_DIR / "missions" / "ige_circuit.waypoints"))
    parser.add_argument("--timeout", type=float, default=900.0, help="seconds of flight")
    args = parser.parse_args()

    master = mavutil.mavlink_connection(args.connect, source_system=250)
    master.wait_heartbeat(timeout=120)
    print(f"Connected to system {master.target_system}")
    master.mav.request_data_stream_send(master.target_system, master.target_component,
                                        mavutil.mavlink.MAV_DATA_STREAM_ALL, 5, 1)

    # Wait for the FCS to finish booting: a 3D GPS fix is a good sign it is ready.
    deadline = time.time() + 180
    while True:
        msg = master.recv_match(type=["GPS_RAW_INT", "STATUSTEXT"], blocking=True, timeout=5)
        if msg is not None and msg.get_type() == "STATUSTEXT":
            print("  FCS:", msg.text)
        elif msg is not None and msg.fix_type >= 3:
            break
        if time.time() > deadline:
            print("No GPS fix")
            return 1
    print("GPS fix")

    mission = load_mission(args.mission)
    upload_mission(master, mission)
    print(f"Mission uploaded: {args.mission}")

    # Arm in AUTO; retry until the EKF and the arming checks are happy.
    master.set_mode("AUTO")
    deadline = time.time() + 180
    while not master.motors_armed():
        if time.time() > deadline:
            print("Could not arm")
            return 1
        master.arducopter_arm()
        master.recv_match(type="HEARTBEAT", blocking=True, timeout=3)
        for msg in iter(lambda: master.recv_match(type="STATUSTEXT", blocking=False), None):
            print("  FCS:", msg.text)
    print("Armed in AUTO")

    state = {"alt": math.nan, "rng": math.nan, "gs": math.nan, "thr": 0, "seq": 0,
             "pitch": math.nan, "roll": math.nan, "max_alt": 0.0, "max_gs": 0.0}
    t0 = time.time()
    last = 0.0
    n_items = mission.count()
    while time.time() - t0 < args.timeout:
        msg = master.recv_match(blocking=True, timeout=1)
        if msg is None:
            continue
        kind = msg.get_type()
        if kind == "GLOBAL_POSITION_INT":
            state["alt"] = msg.relative_alt / 1000.0
            state["max_alt"] = max(state["max_alt"], state["alt"])
        elif kind == "VFR_HUD":
            state["gs"], state["thr"] = msg.groundspeed, msg.throttle
            state["max_gs"] = max(state["max_gs"], msg.groundspeed)
        elif kind == "ATTITUDE":
            state["pitch"], state["roll"] = math.degrees(msg.pitch), math.degrees(msg.roll)
        elif kind in ("RANGEFINDER", "DISTANCE_SENSOR"):
            state["rng"] = msg.distance if kind == "RANGEFINDER" else msg.current_distance / 100
        elif kind == "MISSION_CURRENT":
            state["seq"] = msg.seq
        elif kind == "STATUSTEXT":
            print(f"  FCS: {msg.text}")
        now = time.time()
        if now - last >= 1.0:
            last = now
            print(f"t={now - t0:6.1f}s wp={state['seq']:2d} alt={state['alt']:6.2f} m "
                  f"rng={state['rng']:5.2f} m gs={state['gs']:5.1f} m/s thr={state['thr']:3d}% "
                  f"pitch={state['pitch']:5.1f} roll={state['roll']:5.1f}")
        if state["seq"] >= n_items - 1 and not master.motors_armed() and state["max_alt"] > 1:
            print(f"Mission complete: max height {state['max_alt']:.2f} m, "
                  f"max ground speed {state['max_gs']:.1f} m/s")
            return 0
    print(f"Timeout: max height {state['max_alt']:.2f} m, "
          f"max ground speed {state['max_gs']:.1f} m/s, reached item {state['seq']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
