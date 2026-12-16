#!/bin/bash
# ASLab-UPM - A3Sys v3 - full verification inside the container (BSD-3-Clause)
#  1. colcon test of the generic and application packages (unit, enforcement, configuration, OWL,
#     console, scenarios, replay, ROS 2 integration)
#  2. headless scenario regressions of A3Sys-M (MyRobot and Tank) with the Pellet reasoner (S14, VV-01)
#  3. release manifest verification (AU-02) and open-source licence audit (VV-08)
set -e
WS="${A3SYS_WS:-/opt/a3sys_ws}"
cd "$WS"
colcon test --event-handlers console_direct+ --pytest-args -q
colcon test-result --verbose
echo "=== A3Sys-M headless regression, MyRobot example (reasoner pellet) ==="
ros2 run a3sys_myrobot_mockups a3sys_myrobot_ci --reasoner pellet --report /tmp/myrobot_m_ci.json
echo "=== A3Sys-M headless regression, Tank example (reasoner pellet) ==="
ros2 run a3sys_tank a3sys_tank_ci --reasoner pellet --report /tmp/tank_m_ci.json
echo "=== release manifests ==="
for pkg in a3sys_myrobot a3sys_tank; do
    ros2 run a3sys a3sys_release "$(ros2 pkg prefix $pkg)/share/$pkg/config"
done
echo "=== licence audit ==="
python3 "$WS/tools/licence_audit.py" "$WS/src"
