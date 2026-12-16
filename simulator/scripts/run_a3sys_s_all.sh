#!/usr/bin/env bash
# AIRSHIP simulator - run every A3Sys-S scenario at each of its levels (S8, S12, S17 and variants).
#
#   scripts/run_a3sys_s_all.sh OUT_ROOT [SCENARIO ...]
#
# One fresh SITL per run (scripts/run_a3sys_s.sh); results in OUT_ROOT/<scenario>_L<level>/,
# a table in OUT_ROOT/results.txt. SITL_SPEEDUP is passed on. Exit status 1 if any run fails.
set -uo pipefail
OUT_ROOT="${1:?output root}"; shift
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="${A3SYS_REPO:-$HOME/airship_a3sys}"
H="$REPO/lyrical_pkg"
export PYTHONPATH="$H/a3sys:$H/a3sys_mockups:$H/applications/airship/a3sys_airship:$H/applications/airship/a3sys_airship_mockups${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p "$OUT_ROOT"
MATRIX=$(python3 -c "
import sys
from a3sys_airship_mockups.sil import matrix
only = set(sys.argv[1:])
for sid, lvl in matrix():
    if not only or sid in only:
        print(sid, lvl)" "$@")
FAILED=0
: > "$OUT_ROOT/results.txt"
while read -r SID LVL; do
  DIR="$OUT_ROOT/${SID}_L${LVL}"
  echo "=== $SID L$LVL -> $DIR"
  if "$HERE/run_a3sys_s.sh" "$LVL" "$DIR" --scenario "$SID" > "$DIR.out" 2>&1; then R=PASS; else R=FAIL; FAILED=1; fi
  echo "$SID L$LVL $R" | tee -a "$OUT_ROOT/results.txt"
done <<< "$MATRIX"
exit $FAILED
