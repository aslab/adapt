SAS: A3Sys on ROS 2 Lyrical
===========================

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `readme.md` - overview, installation and use of A3Sys
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This repository is the **ROS 2 Lyrical Luth** version of A3Sys, ported from [aslab/airship_a3sys][11] (ROS 2 Humble, release 3.0.0). The ROS 2 packages are in [`lyrical_pkg/`](lyrical_pkg/README.md); what changed in the port is listed in [Changes from the Humble version](lyrical_pkg/README.md#changes-from-the-humble-version). The documents (A3Sys 01–12, OpsCon, D7.2, articles) stay in the original repository.

This repository keeps the generic A3Sys and two applications: **MyRobot**, a Nav2 mobile robot after the running example of the [SysSelf metacontroller][2] article, and **Tank**, a heated tank with three redundant controllers. The A-1 application of the [AIRSHIP project][1], its model and its simulator (ArduPilot SITL, JSBSim, the WIG craft) stay in [aslab/airship_a3sys][11].

A more extensive overview of A3Sys is in the `doc/` directory of [aslab/airship_a3sys][11].

Installation
------------
A3Sys is developed, built and tested on Ubuntu 26.04 with ROS 2 Lyrical Luth (Lyrical's Tier 1 platform), natively or in a container. The images are multi-arch (amd64 and arm64), so on an Apple silicon Mac they run in the Podman machine without emulation. The container tool used here is [Podman][3]; all container sources are OCI compliant, so Docker should also work.

- **A3Sys image** with every dependency, its tests and the headless regressions of MyRobot and Tank: see [`lyrical_pkg/README.md`](lyrical_pkg/README.md).
  ```sh
  podman build -t a3sys:3.0.0-lyrical -f lyrical_pkg/Containerfile lyrical_pkg
  podman run --rm a3sys:3.0.0-lyrical a3sys-test
  ```
- **Natively on Ubuntu 26.04:** install ROS 2 Lyrical as in [`simulator/README.md`](simulator/README.md), then build the packages with colcon:
  ```sh
  source /opt/ros/lyrical/setup.bash
  pip install --break-system-packages owlready2==0.51     # or in a venv; see lyrical_pkg/README.md
  mkdir -p ~/sas_ws && cd ~/sas_ws
  colcon build --base-paths <repository>/lyrical_pkg && source install/local_setup.bash
  ros2 launch a3sys_myrobot_mockups myrobot_m.launch.py console:=false
  ```
- **Gazebo simulator** (Gazebo Jetty, from `ros-lyrical-ros-gz`): see [`simulator/README.md`](simulator/README.md).

All the logs are stored in the default directory `~/.ros/log/`.

Developing
----------
The core library, the harness and the application packages are plain Python, so they can be developed and tested without colcon. See "Natively, without ROS" in [`lyrical_pkg/README.md`](lyrical_pkg/README.md).

Troubleshooting
---------------
Should you have a problem running a GUI inside a container with "Authorization required, but no authorization protocol specified" error, then you should extend the X permission in the host with the following command.
```sh
 $ xhost +local:$HOSTNAME
```

[1]: https://airshipproject.eu
[2]: https://github.com/aslab/sys_self_mc
[3]: https://docs.podman.io/en/latest/
[11]: https://github.com/aslab/airship_a3sys
