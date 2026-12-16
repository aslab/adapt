#!/usr/bin/env bash
# AIRSHIP simulator - run an A3Sys-S scenario (hybrid: ArduPlane SITL on JSBSim + A-1 mockups).
#
#   scripts/run_a3sys_s.sh LEVEL OUT_DIR [extra arguments of a3sys_airship_mockups.sil]
#   scripts/run_a3sys_s.sh 5 ~/runs/s12_L5 --scenario S12
#
# Starts a fresh ArduPlane SITL (JSBSim WIG, parameters wiped, no MAVProxy: the A3Sys-S runner
# is the GCS on port 5760 and the companion computer on port 5762), runs the scenario (S8 by
# default; --scenario S8|S12|S17|S17f|S17b) at LEVEL and stops SITL. Every run starts from a
# fresh SITL, so the runs are independent. SITL_SPEEDUP=N runs SITL N times faster than real
# time (A3Sys runs on the SITL clock, so the results do not depend on it). Needs the
# repository at ~/airship_a3sys (or A3SYS_REPO).
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/setup.bash"
LEVEL="${1:?level}"; OUT="${2:?output directory}"; shift 2
REPO="${A3SYS_REPO:-$HOME/airship_a3sys}"
SPEEDUP="${SITL_SPEEDUP:-1}"
mkdir -p "$OUT"

pkill -f 'bin/arduplane' 2>/dev/null || true
pkill -f 'JSBSim' 2>/dev/null || true
sleep 1
"$(dirname "$0")/run_jsbsim.sh" --headless --no-mavproxy --speedup "$SPEEDUP" > "$OUT/sitl_console.log" 2>&1 &
SITL_PID=$!
trap 'pkill -P $SITL_PID 2>/dev/null; kill $SITL_PID 2>/dev/null; pkill -f bin/arduplane 2>/dev/null; pkill -f JSBSim 2>/dev/null; true' EXIT
sleep 5

H="$REPO/lyrical_pkg"
export PYTHONPATH="$H/a3sys:$H/a3sys_mockups:$H/applications/airship/a3sys_airship:$H/applications/airship/a3sys_airship_mockups${PYTHONPATH:+:$PYTHONPATH}"
STATUS=0
python3 -m a3sys_airship_mockups.sil --level "$LEVEL" --out "$OUT" "$@" 2>&1 | tee "$OUT/runner.log" || STATUS=$?
cp /tmp/ArduPlane.log "$OUT/arduplane_stdout.log" 2>/dev/null || true
exit $STATUS
