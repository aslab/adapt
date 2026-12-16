# ===========================================================================================
# AIRSHIP simulator - environment for ArduPilot SITL + Gazebo Jetty + JSBSim.
# Source it: `source simulator/setup.bash` (the airship-sim image does it in ~/.bashrc).
# Override any of these variables before sourcing to use other locations.
# ===========================================================================================
# ROS 2 Lyrical carries Gazebo Jetty (ros-lyrical-ros-gz, the gz_*_vendor packages): sourcing
# ROS puts `gz` on PATH and gz-sim on CMAKE_PREFIX_PATH. Source it here unless a ROS environment
# is already active. ROS's setup.bash does not tolerate `set -u`, so lift it while sourcing.
if [ -z "${AMENT_PREFIX_PATH:-}" ] && [ -f "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash" ]; then
  case $- in *u*) _airship_had_u=1; set +u ;; *) _airship_had_u=0 ;; esac
  source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
  [ "$_airship_had_u" = 1 ] && set -u
  unset _airship_had_u
fi

export AIRSHIP_SIM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ARDUPILOT_DIR="${ARDUPILOT_DIR:-$HOME/fms/src/ardupilot}"
export ARDUPILOT_GAZEBO_DIR="${ARDUPILOT_GAZEBO_DIR:-$HOME/sim/ardupilot_gazebo}"
export AIRSHIP_SIM_BUILD="${AIRSHIP_SIM_BUILD:-$HOME/sim/build}"
export AIRSHIP_SIM_RUN="${AIRSHIP_SIM_RUN:-$HOME/sim/run}"
export GZ_VERSION="${GZ_VERSION:-jetty}"   # Gazebo paired with ROS 2 Lyrical; harmonic also works

# Home of the craft = origin of the Gazebo world: lat,lon,alt(m),heading(deg).
# Keep it equal to <spherical_coordinates> in gazebo/worlds/wig_land_water_air.sdf.
export WIG_HOME="${WIG_HOME:-43.5,-3.8,0,90}"

_airship_prepend() {  # _airship_prepend VAR DIR
  local var="$1" dir="$2"
  case ":${!var:-}:" in *":$dir:"*) ;; *) export "$var"="$dir${!var:+:${!var}}" ;; esac
}
_airship_prepend GZ_SIM_SYSTEM_PLUGIN_PATH "$ARDUPILOT_GAZEBO_DIR/build"
_airship_prepend GZ_SIM_SYSTEM_PLUGIN_PATH "$AIRSHIP_SIM_BUILD/plugins"
_airship_prepend GZ_SIM_RESOURCE_PATH "$ARDUPILOT_GAZEBO_DIR/models:$ARDUPILOT_GAZEBO_DIR/worlds"
_airship_prepend GZ_SIM_RESOURCE_PATH "$AIRSHIP_SIM_DIR/gazebo/models:$AIRSHIP_SIM_DIR/gazebo/worlds"
_airship_prepend PATH "$ARDUPILOT_DIR/Tools/autotest"
# ArduPilot's Python venv (made by install-prereqs-ubuntu.sh on Ubuntu 24.04 and later): it holds
# MAVProxy, pymavlink and waf's dependencies. It sees the system and ROS packages
# (--system-site-packages), so putting it first on PATH works for the simulator and A3Sys-S.
export ARDUPILOT_VENV="${ARDUPILOT_VENV:-$HOME/venv-ardupilot}"
[ -d "$ARDUPILOT_VENV/bin" ] && _airship_prepend PATH "$ARDUPILOT_VENV/bin"
unset -f _airship_prepend
