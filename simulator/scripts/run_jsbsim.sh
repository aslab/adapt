#!/usr/bin/env bash
# AIRSHIP simulator - WIG craft on JSBSim flight dynamics with ArduPlane SITL.
#
#   scripts/run_jsbsim.sh [--headless] [extra sim_vehicle.py arguments]
#
# ArduPilot SITL starts JSBSim itself (frame jsbsim:WIG). JSBSim runs in a copy of
# jsbsim/ under $AIRSHIP_SIM_RUN/jsbsim, because SITL writes its start-up scripts there.
# The water is JSBSim's ground at altitude 0; there is no land and no 3D view.
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/setup.bash"

HEADLESS=0
if [[ "${1:-}" == "--headless" ]]; then HEADLESS=1; shift; fi
MAVPROXY_UI=(--console --map)
[[ $HEADLESS -eq 1 ]] && MAVPROXY_UI=()

command -v JSBSim >/dev/null || { echo "JSBSim is not in PATH" >&2; exit 1; }

RUN_DIR="$AIRSHIP_SIM_RUN/jsbsim"
mkdir -p "$RUN_DIR"
rm -rf "$RUN_DIR/aircraft"
cp -r "$AIRSHIP_SIM_DIR/jsbsim/aircraft" "$RUN_DIR/aircraft"

cd "$RUN_DIR"
sim_vehicle.py -v ArduPlane -f jsbsim:WIG -N -w \
  --custom-location="$WIG_HOME" \
  -A "--autotest-dir $RUN_DIR" \
  --add-param-file="$AIRSHIP_SIM_DIR/params/wig-common.parm" \
  --add-param-file="$AIRSHIP_SIM_DIR/params/wig-jsbsim.parm" \
  "${MAVPROXY_UI[@]}" "$@"
