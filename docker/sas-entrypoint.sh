#!/bin/bash
# ASLab-UPM - SAS v3 - container entry point (BSD-3-Clause)
set -e
source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
source "${SAS_WS:-/opt/sas_ws}/install/setup.bash"
exec "$@"
