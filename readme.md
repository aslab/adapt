AIRSHIP Awareness, Anticipation and Adaptation System
=====================================================

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `readme.md` - overview, installation and use of A3Sys
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This repository is the **ROS 2 Lyrical Luth** version of A3Sys, ported from [aslab/airship_a3sys][11] (ROS 2 Humble, release 3.0.0). The ROS 2 packages are in [`lyrical_pkg/`](lyrical_pkg/README.md); what changed in the port is listed in [Changes from the Humble version](lyrical_pkg/README.md#changes-from-the-humble-version). The documents (A3Sys 01–12, OpsCon, D7.2, articles) stay in the original repository.

This is the WIP Awareness, Anticipation and Adaptation System (A3Sys) used for [AIRSHIP project][1]. Where we test the usage of the [SysSelf metacontroller][2] for the autonomous operation of the Wing-In-Ground drone.

A more extensive overview of the project is in the `doc/` directory of [aslab/airship_a3sys][11].

Installation
------------
The environment used to develop, build and test the system is a container running Ubuntu 26.04 with ROS 2 Lyrical Luth (Lyrical's Tier 1 platform). The images are multi-arch (amd64 and arm64), so on an Apple silicon Mac they run in the Podman machine without emulation. The container tool used here is [Podman][3]. Although all container related sources are OCI compliant, so Docker should also work.

The image used will be based on ROS 2 Lyrical (`ros:lyrical-ros-core`) taken from the [OSRF Docker images][4]. Building [Ardupilot][5] for our use case.
```sh
cd <project_directory>
podman build -t fms:latest .
```

We will create an privileged, [rootless container][6]. For the moment, we will run a simple init program (`initcnt`) to keep the container available in the background and configure the system to use the host graphics.
```sh
podman run -d --privileged --userns=keep-id -v $XDG_RUNTIME_DIR:$XDG_RUNTIME_DIR -v /dev/dri:/dev/dri:rslave -v /tmp:/run/host/tmp:slave -v ./lyrical_pkg:/home/oper/fms/src/a3sys:Z --hostname=fms --name fms_dev localhost/fms:latest initcnt
podman ps  # Check that the created container is running.
```
Note that to [enable the host-container volume to work with a host OS having SELinux labels for the directories][7] (such as Fedora) we have to append a `:Z` to the volume path.

You can then enter the container with the following command.
```sh
podman exec -it -u root fms_dev login oper  # Login as user "oper".
```
We enter through `login` to initialize the environment as usual, that is, sourcing `~/.profile`, `~/.bashrc` etc. Still, all configuration is intended to place all the setup required in the `~/.bashrc` with the intention of allowing a simpler entrypoint.

As this is currently a development environment, we are mounting the A3Sys packages (`lyrical_pkg/`) as a volume inside the container. Requiring us to manually build them.
```sh
oper@fms $ cd fms
oper@fms $ colcon build --packages-up-to a3sys_airship_mockups
oper@fms $ source install/local_setup.bash
oper@fms $ ros2 launch a3sys_airship_mockups a3sys_m.launch.py console:=false
```
The OWL reasoners need Owlready2 and Java, which the development image does not install. For a self-contained image with every A3Sys dependency, its tests and the headless regressions, use the A3Sys image of [`lyrical_pkg/`](lyrical_pkg/README.md) (`podman build -t a3sys:3.0.0-lyrical -f lyrical_pkg/Containerfile lyrical_pkg`). The SITL simulator (ArduPlane with Gazebo Jetty or JSBSim) is in [`simulator/`](simulator/README.md). All the logs are stored in the default directory `~/.ros/log/`.

Developing
----------
The core library, the harness and the application packages are plain Python, so they can be developed and tested without colcon. See "Natively, without ROS" in [`lyrical_pkg/README.md`](lyrical_pkg/README.md).

MissionPlanner
--------------
If you want to connect to the simulated drone with the Ground Control Station software Mission Planner you need to select in the top right corner UDP connection to `127.0.0.1:14550`.

Troubleshooting
---------------
Should you have a problem running a GUI inside the container with "Authorization required, but no authorization protocol specified" error, then you should extend the X permission in the host with the following command.
```sh
 $ xhost +local:$HOSTNAME
```

[1]: https://airshipproject.eu
[2]: https://github.com/aslab/sys_self_mc
[3]: https://docs.podman.io/en/latest/
[4]: https://github.com/osrf/docker_images
[5]: https://github.com/ArduPilot/ardupilot/
[6]: https://github.com/containers/podman/blob/main/docs/tutorials/rootless_tutorial.md
[7]: https://libraibex.com/posts/podman-volumes-permission-denied/
[8]: ./doc/D7.2/typ/AIRSHIP_D7.2.typ
[9]: https://github.com/typst/typst
[10]: https://github.com/typst/typst#installation
[11]: https://github.com/aslab/airship_a3sys
