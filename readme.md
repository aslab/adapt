SAS: Self-Adapting System on ROS 2 Lyrical
==========================================

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** SAS - Self-Adapting System
- **File:** `readme.md` - overview, installation and use of SAS
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This repository is the **ROS 2 Lyrical Luth** version of SAS, ported from [aslab/airship_a3sys][11] (ROS 2 Humble, release 3.0.0), where it is called A3Sys (Awareness, Anticipation and Adaptation System). The ROS 2 packages are described in [SAS-02 Packages](doc/SAS-02%20Packages.md); what changed in the port is listed in [Changes from the Humble version](doc/SAS-02%20Packages.md#changes-from-the-humble-version). The A3Sys documents (A3Sys 01–12, OpsCon v3, D7.2, articles) stay in the original repository; [`doc/`](doc/) holds the SAS documents of this repository, starting with the [SAS OpsCon](doc/SAS-00%20SAS%20OpsCon.md).

This repository keeps the generic SAS and two applications: **MyRobot**, a Nav2 mobile robot after the running example of the [SysSelf metacontroller][2] article, and **Tank**, a heated tank with three redundant controllers. The A-1 application of the [AIRSHIP project][1], its model and its simulator (ArduPilot SITL, JSBSim, the WIG craft) stay in [aslab/airship_a3sys][11].

A more extensive overview of SAS is in the `doc/` directory of [aslab/airship_a3sys][11].

Repository layout
-----------------
The repository follows the ROS 2 conventions: clone it into the `src/` folder of a colcon workspace and build from the workspace. The SysML v2 models are the source of truth, so they sit at the top, next to the code they generate. See [SAS-01 Folder Structure](doc/SAS-01%20Folder%20Structure.md).

```
sas/
├── model/            SysML v2 models of SAS, MyRobot and Tank (source of the self-model items)
├── sas/              core package: library, ROS 2 nodes, release and replay tools
├── sas_interfaces/   messages and services
├── sas_console/      SAS Control Console
├── sas_mockups/      generic headless harness
├── sas_model_tools/  SysML → YAML, YAML → SysML, self-model → OWL
├── demos/            the demo applications: myrobot/ (Nav2 robot) and tank/
├── simulator/        Gazebo Jetty scaffolding
├── docker/           container image with every dependency and its tests
├── tools/            repository tools: document conversion, licence audit
└── doc/              SAS documents (OpsCon, folder structure, packages)
```

Installation
------------
SAS is developed, built and tested on Ubuntu 26.04 with ROS 2 Lyrical Luth (Lyrical's Tier 1 platform), natively or in a container. The images are multi-arch (amd64 and arm64), so on an Apple silicon Mac they run in the Podman machine without emulation. The container tool used here is [Podman][3]; all container sources are OCI compliant, so Docker should also work.

- **SAS image** with every dependency, its tests and the headless regressions of MyRobot and Tank: see [SAS-02 Packages](doc/SAS-02%20Packages.md).
  ```sh
  podman build -t sas:3.0.0-lyrical -f docker/Containerfile .      # from the repository top folder
  podman run --rm sas:3.0.0-lyrical sas-test
  ```
- **Natively on Ubuntu 26.04:** install ROS 2 Lyrical as in [`simulator/README.md`](simulator/README.md), then build the packages with colcon:
  ```sh
  source /opt/ros/lyrical/setup.bash
  pip install --break-system-packages owlready2==0.51     # or in a venv; see doc/SAS-02 Packages.md
  mkdir -p ~/sas_ws/src && cd ~/sas_ws
  git clone https://github.com/aslab/sas.git src/sas        # or link an existing checkout into src/
  colcon build && source install/local_setup.bash
  ros2 launch sas_myrobot_mockups myrobot_m.launch.py console:=false
  ```
- **Gazebo simulator** (Gazebo Jetty, from `ros-lyrical-ros-gz`): see [`simulator/README.md`](simulator/README.md).

All the logs are stored in the default directory `~/.ros/log/`.

Developing
----------
The core library, the harness and the application packages are plain Python, so they can be developed and tested without colcon. See "Natively, without ROS" in [SAS-02 Packages](doc/SAS-02%20Packages.md).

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
