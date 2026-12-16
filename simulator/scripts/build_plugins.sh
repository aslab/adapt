#!/usr/bin/env bash
# AIRSHIP simulator - build the Gazebo plugins of the WIG craft (WigDynamics).
set -euo pipefail
source "$(cd "$(dirname "$0")/.." && pwd)/setup.bash"

cmake -S "$AIRSHIP_SIM_DIR/gazebo/plugins" -B "$AIRSHIP_SIM_BUILD/plugins" \
      -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build "$AIRSHIP_SIM_BUILD/plugins" -j"$(nproc)"
echo "Plugins built in $AIRSHIP_SIM_BUILD/plugins"
