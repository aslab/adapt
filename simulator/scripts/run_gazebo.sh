#!/usr/bin/env bash
# AIRSHIP simulator - a WIG craft in a Gazebo world, flown by ArduPlane SITL.
#
#   scripts/run_gazebo.sh [--headless] [--aircraft NAME] [--world NAME] [--no-cameras]
#                         [--software-gl] [--gui-engine ogre|ogre2]
#                         [extra sim_vehicle.py arguments]
#
#   --aircraft   wig_ship (default in wig_land_water_air) or A-1 (default in valle_gran_rey;
#                a1 is accepted too)
#   --world      wig_land_water_air (default) or valle_gran_rey
#   --headless   no Gazebo window, no MAVProxy console or map
#   --no-cameras leave out the aircraft's cameras (lidars stay): much faster without a GPU
#   --software-gl render with Mesa's llvmpipe (OpenGL 4.5 in software) and Qt on X11: for
#                a VM or a GPU driver without OpenGL 3.3, where the Gazebo window crashes
#   --gui-engine render engine of the Gazebo window: ogre2 (default) or ogre (Ogre 1, older
#                OpenGL); combine with --software-gl if it still fails
#
# Starts Gazebo with the world (running, in the background), then ArduPlane SITL with the
# JSON backend and MAVProxy in the foreground. Quitting MAVProxy (Ctrl-C) stops Gazebo too.
# With no options it runs wig_ship in wig_land_water_air, as before.
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/setup.bash"

usage() { sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

HEADLESS=0
AIRCRAFT=""
WORLD="wig_land_water_air"
NO_CAMERAS=0
SOFTWARE_GL=0
GUI_ENGINE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --headless)   HEADLESS=1; shift ;;
    --aircraft)   AIRCRAFT="${2:?--aircraft needs a name}"; shift 2 ;;
    --aircraft=*) AIRCRAFT="${1#*=}"; shift ;;
    --world)      WORLD="${2:?--world needs a name}"; shift 2 ;;
    --world=*)    WORLD="${1#*=}"; shift ;;
    --no-cameras) NO_CAMERAS=1; shift ;;
    --software-gl) SOFTWARE_GL=1; shift ;;
    --gui-engine) GUI_ENGINE="${2:?--gui-engine needs ogre or ogre2}"; shift 2 ;;
    --gui-engine=*) GUI_ENGINE="${1#*=}"; shift ;;
    -h|--help)    usage ;;
    *)            break ;;   # the rest goes to sim_vehicle.py
  esac
done

# --- Worlds: SDF file, SITL home (lat,lon,alt,heading) = world origin, default aircraft,
#     and where the aircraft starts (yaw in rad, about z)
case "$WORLD" in
  wig_land_water_air)
    HOME_LOCATION="$WIG_HOME"; DEFAULT_AIRCRAFT=wig_ship; SPAWN_YAW=0 ;;
  valle_gran_rey)
    # Origin of A-1/Miguel/1762250678559_super.sdf; heading west, out to sea
    HOME_LOCATION="${VGR_HOME:-28.076978404946438,-17.328357696533203,0,270}"
    DEFAULT_AIRCRAFT=A-1; SPAWN_YAW=3.14159265 ;;
  *) echo "Unknown world '$WORLD' (wig_land_water_air, valle_gran_rey)" >&2; exit 2 ;;
esac
AIRCRAFT="${AIRCRAFT:-$DEFAULT_AIRCRAFT}"
[[ "$AIRCRAFT" == a1 ]] && AIRCRAFT=A-1   # the AIRSHIP craft is the A-1; a1 is an alias

# --- Aircraft: ArduPlane parameter files, height of the origin above the water when
#     floating, and whether it carries rendering sensors (cameras, lidars)
case "$AIRCRAFT" in
  wig_ship) PARAM_FILES=(wig-common wig-gazebo);           SPAWN_Z=0.26; RENDER_SENSORS=0 ;;
  A-1)      PARAM_FILES=(wig-common wig-gazebo A-1-gazebo); SPAWN_Z=0.26; RENDER_SENSORS=1 ;;
  *) echo "Unknown aircraft '$AIRCRAFT' (wig_ship, A-1)" >&2; exit 2 ;;
esac

# Build the plugin the first time, and again whenever its sources have changed
PLUGIN_SO="$AIRSHIP_SIM_BUILD/plugins/libWigDynamics.so"
if [[ ! -f "$PLUGIN_SO" ]] ||
   [[ -n "$(find "$AIRSHIP_SIM_DIR/gazebo/plugins" -type f -newer "$PLUGIN_SO" -print -quit)" ]]; then
  "$AIRSHIP_SIM_DIR/scripts/build_plugins.sh"
fi

# Meshes and textures of the Valle Gran Rey port and the ocean, generated from the data in
# gazebo/models/vgr_port/data the first time, and again whenever the data or generator change
if [[ "$WORLD" == valle_gran_rey ]]; then
  python3 "$AIRSHIP_SIM_DIR/scripts/build_world_models.py"
fi

RUN_DIR="$AIRSHIP_SIM_RUN/gazebo"
mkdir -p "$RUN_DIR"

# --- World file. wig_land_water_air.sdf already holds wig_ship and is used as it is. For
#     any other pair, a copy in $RUN_DIR gets the chosen aircraft in place of any craft.
WORLD_SDF="$AIRSHIP_SIM_DIR/gazebo/worlds/$WORLD.sdf"
if [[ "$WORLD" != wig_land_water_air || "$AIRCRAFT" != wig_ship ]]; then
  RUN_WORLD="$RUN_DIR/${WORLD}_${AIRCRAFT}.sdf"
  python3 - "$WORLD_SDF" "$RUN_WORLD" "$AIRCRAFT" "$SPAWN_Z" "$SPAWN_YAW" <<'EOF'
import re, sys
src, dst, aircraft, z, yaw = sys.argv[1:]
sdf = open(src).read()
# Drop the craft the world may hold (an <include> of model://wig_ship or model://A-1)
sdf = re.sub(r'\n[ \t]*<include>(?:(?!</include>).)*?<uri>model://(?:wig_ship|A-1|a1)</uri>.*?</include>',
             '', sdf, flags=re.S)
craft = (f'    <!-- Added by scripts/run_gazebo.sh -->\n    <include>\n'
         f'      <uri>model://{aircraft}</uri>\n      <name>{aircraft}</name>\n'
         f'      <pose>0 0 {z} 0 0 {yaw}</pose>\n    </include>\n  </world>')
sdf = sdf.replace('  </world>', craft, 1)
open(dst, 'w').write(sdf)
EOF
  WORLD_SDF="$RUN_WORLD"
fi

# --- Without cameras: a copy of the aircraft model in $RUN_DIR/models, found first
if [[ $NO_CAMERAS -eq 1 ]]; then
  MODEL_SRC="$AIRSHIP_SIM_DIR/gazebo/models/$AIRCRAFT"
  MODEL_RUN="$RUN_DIR/models/$AIRCRAFT"
  rm -rf "$MODEL_RUN"; mkdir -p "$MODEL_RUN"
  for f in "$MODEL_SRC"/*; do
    [[ "$(basename "$f")" == model.sdf ]] || ln -s "$f" "$MODEL_RUN/"
  done
  python3 - "$MODEL_SRC/model.sdf" "$MODEL_RUN/model.sdf" <<'EOF'
import re, sys
sdf = open(sys.argv[1]).read()
sdf, n = re.subn(r'\n[ \t]*<sensor name="[^"]*" type="camera">.*?</sensor>', '', sdf, flags=re.S)
open(sys.argv[2], 'w').write(sdf)
print(f"--no-cameras: {n} camera(s) left out")
EOF
  export GZ_SIM_RESOURCE_PATH="$RUN_DIR/models:$GZ_SIM_RESOURCE_PATH"
fi

GZ_ARGS=(-r -v 3 "$WORLD_SDF")
MAVPROXY_UI=(--console --map)
if [[ $HEADLESS -eq 1 ]]; then
  GZ_ARGS=(-s "${GZ_ARGS[@]}")
  # Cameras and lidars need a renderer even without a window (EGL)
  [[ $RENDER_SENSORS -eq 1 ]] && GZ_ARGS=(--headless-rendering "${GZ_ARGS[@]}")
  MAVPROXY_UI=()
fi
[[ -n "$GUI_ENGINE" ]] && GZ_ARGS=(--render-engine-gui "$GUI_ENGINE" "${GZ_ARGS[@]}")
if [[ $SOFTWARE_GL -eq 1 ]]; then
  # Ogre2 needs OpenGL 3.3; llvmpipe gives 4.5 on any machine, at a CPU cost.
  export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe QT_QPA_PLATFORM=xcb
fi

# Start from $RUN_DIR: gz sim also resolves model://NAME against the working directory,
# so started from simulator/ it would take the A-1/ folder (no model.config) for model://A-1
cd "$RUN_DIR"
gz sim "${GZ_ARGS[@]}" > "$RUN_DIR/gazebo.log" 2>&1 &
GZ_PID=$!
trap 'kill $GZ_PID 2>/dev/null || true; wait $GZ_PID 2>/dev/null || true' EXIT
echo "Gazebo started: $AIRCRAFT in $WORLD (pid $GZ_PID, log $RUN_DIR/gazebo.log)"

PARAM_ARGS=()
for p in "${PARAM_FILES[@]}"; do PARAM_ARGS+=(--add-param-file="$AIRSHIP_SIM_DIR/params/$p.parm"); done

sim_vehicle.py -v ArduPlane -f plane --model JSON -N -w \
  --custom-location="$HOME_LOCATION" \
  "${PARAM_ARGS[@]}" \
  "${MAVPROXY_UI[@]}" "$@"
