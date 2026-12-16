#!/bin/bash
# ASLab-UPM - A3Sys v3 - container entry point (BSD-3-Clause)
set -e
source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
source "${A3SYS_WS:-/opt/a3sys_ws}/install/setup.bash"
exec "$@"
