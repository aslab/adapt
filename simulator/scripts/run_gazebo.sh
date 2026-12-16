#!/usr/bin/env bash
# SAS simulator - open a world in Gazebo Jetty.
#
#   scripts/run_gazebo.sh [--world NAME|FILE] [--headless] [--paused]
#                         [--software-gl] [--gui-engine ogre|ogre2] [extra gz sim arguments]
#
#   --world      a world of gazebo/worlds (NAME or NAME.sdf), a path to an SDF file, or a world
#                installed with Gazebo; default: empty.sdf
#   --headless   server only, no Gazebo window
#   --paused     start with the simulation paused (default: running)
#   --software-gl render with Mesa's llvmpipe (OpenGL 4.5 in software) and Qt on X11: for
#                a VM or a GPU driver without OpenGL 3.3, where the Gazebo window crashes
#   --gui-engine render engine of the Gazebo window: ogre2 (default) or ogre (Ogre 1, older
#                OpenGL); combine with --software-gl if it still fails
#
# Gazebo runs in the foreground; its log is also written to $SAS_SIM_RUN/gazebo/gazebo.log.
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/setup.bash"

usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

WORLD="empty.sdf"
HEADLESS=0
RUNNING=1
SOFTWARE_GL=0
GUI_ENGINE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --world)      WORLD="${2:?--world needs a name or file}"; shift 2 ;;
    --world=*)    WORLD="${1#*=}"; shift ;;
    --headless)   HEADLESS=1; shift ;;
    --paused)     RUNNING=0; shift ;;
    --software-gl) SOFTWARE_GL=1; shift ;;
    --gui-engine) GUI_ENGINE="${2:?--gui-engine needs ogre or ogre2}"; shift 2 ;;
    --gui-engine=*) GUI_ENGINE="${1#*=}"; shift ;;
    -h|--help)    usage ;;
    *)            break ;;   # the rest goes to gz sim
  esac
done

# A world of this repository is found by name; anything else is passed to gz sim as it is.
WORLD_SDF="$WORLD"
for candidate in "$SAS_SIM_DIR/gazebo/worlds/$WORLD" "$SAS_SIM_DIR/gazebo/worlds/$WORLD.sdf"; do
  [[ -f "$candidate" ]] && { WORLD_SDF="$candidate"; break; }
done

GZ_ARGS=(-v 3)
[[ $RUNNING -eq 1 ]] && GZ_ARGS+=(-r)
[[ $HEADLESS -eq 1 ]] && GZ_ARGS+=(-s)
[[ -n "$GUI_ENGINE" ]] && GZ_ARGS+=(--render-engine-gui "$GUI_ENGINE")
if [[ $SOFTWARE_GL -eq 1 ]]; then
  # Ogre2 needs OpenGL 3.3; llvmpipe gives 4.5 on any machine, at a CPU cost.
  export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe QT_QPA_PLATFORM=xcb
fi

RUN_DIR="$SAS_SIM_RUN/gazebo"
mkdir -p "$RUN_DIR"
echo "Gazebo $GZ_VERSION: $WORLD_SDF (log $RUN_DIR/gazebo.log)"
gz sim "${GZ_ARGS[@]}" "$@" "$WORLD_SDF" 2>&1 | tee "$RUN_DIR/gazebo.log"
