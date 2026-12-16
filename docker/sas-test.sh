#!/bin/bash
# ASLab-UPM - SAS v3 - full verification inside the container (BSD-3-Clause)
#  1. colcon test of the generic and application packages (unit, enforcement, configuration, OWL,
#     console, scenarios, replay, ROS 2 integration)
#  2. headless scenario regressions of SAS-M (MyRobot and Tank) with the Pellet reasoner (S14, VV-01)
#  3. release manifest verification (AU-02) and open-source licence audit (VV-08)
set -e
WS="${SAS_WS:-/opt/sas_ws}"
cd "$WS"
colcon test --event-handlers console_direct+ --pytest-args -q
colcon test-result --verbose
echo "=== SAS-M headless regression, MyRobot example (reasoner pellet) ==="
ros2 run sas_myrobot_mockups sas_myrobot_ci --reasoner pellet --report /tmp/myrobot_m_ci.json
echo "=== SAS-M headless regression, Tank example (reasoner pellet) ==="
ros2 run sas_tank sas_tank_ci --reasoner pellet --report /tmp/tank_m_ci.json
echo "=== release manifests ==="
for pkg in sas_myrobot sas_tank; do
    ros2 run sas sas_release "$(ros2 pkg prefix $pkg)/share/$pkg/config"
done
echo "=== licence audit ==="
python3 "$WS/tools/licence_audit.py" "$WS/src"
