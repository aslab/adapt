# ===========================================================================================
# SAS simulator - environment for Gazebo Jetty on ROS 2 Lyrical.
# Source it: `source simulator/setup.bash` (the sas-sim image does it in ~/.bashrc).
# Override any of these variables before sourcing to use other locations.
# ===========================================================================================
# ROS 2 Lyrical carries Gazebo Jetty (ros-lyrical-ros-gz, the gz_*_vendor packages): sourcing
# ROS puts `gz` on PATH and gz-sim on CMAKE_PREFIX_PATH. Source it here unless a ROS environment
# is already active. ROS's setup.bash does not tolerate `set -u`, so lift it while sourcing.
if [ -z "${AMENT_PREFIX_PATH:-}" ] && [ -f "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash" ]; then
  case $- in *u*) _sas_had_u=1; set +u ;; *) _sas_had_u=0 ;; esac
  source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
  [ "$_sas_had_u" = 1 ] && set -u
  unset _sas_had_u
fi

export SAS_SIM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SAS_SIM_BUILD="${SAS_SIM_BUILD:-$HOME/sim/build}"   # Gazebo plugins built from gazebo/plugins
export SAS_SIM_RUN="${SAS_SIM_RUN:-$HOME/sim/run}"         # logs and generated files of a run
export GZ_VERSION="${GZ_VERSION:-jetty}"   # Gazebo paired with ROS 2 Lyrical

_sas_prepend() {  # _sas_prepend VAR DIR
  local var="$1" dir="$2"
  case ":${!var:-}:" in *":$dir:"*) ;; *) export "$var"="$dir${!var:+:${!var}}" ;; esac
}
# Models and worlds of this repository (gazebo/models, gazebo/worlds) and its plugins
_sas_prepend GZ_SIM_SYSTEM_PLUGIN_PATH "$SAS_SIM_BUILD/plugins"
_sas_prepend GZ_SIM_RESOURCE_PATH "$SAS_SIM_DIR/gazebo/models:$SAS_SIM_DIR/gazebo/worlds"
unset -f _sas_prepend
