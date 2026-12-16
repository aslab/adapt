# SAS simulator: Gazebo Jetty on ROS 2 Lyrical

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **File:** `simulator/README.md` - Gazebo simulator of the systems supervised by A3Sys
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This folder holds the Gazebo scaffolding of the repository: the environment (`setup.bash`), a launcher (`scripts/run_gazebo.sh`) and a container image. It runs Gazebo Jetty, the Gazebo release paired with ROS 2 Lyrical, from the ROS packages `ros-lyrical-ros-gz`. The robots and worlds of the applications (for example a mobile robot for MyRobot) go under `gazebo/models` and `gazebo/worlds`, which `setup.bash` puts on `GZ_SIM_RESOURCE_PATH`.

The A-1 WIG craft simulator (ArduPilot SITL with Gazebo or JSBSim) stays in [aslab/airship_a3sys](https://github.com/aslab/airship_a3sys).

## Contents

```
simulator/
├── Containerfile         image sas-sim: ros:lyrical-ros-base + Gazebo Jetty (ros-lyrical-ros-gz)
├── initcnt               keeps the container running in the background
├── setup.bash            environment (sources ROS, Gazebo resource and plugin paths)
├── gazebo/models/        robot and object models (SDF), found as model://NAME
│   └── pioneer2at        the Pioneer 2-AT of MyRobot (link to lyrical_pkg/.../a3sys_myrobot_gazebo)
├── gazebo/worlds/        worlds (SDF), found by name by run_gazebo.sh
│   └── mine_gallery.sdf  the mine gallery of MyRobot, with the Pioneer 2-AT (link, as above)
└── scripts/run_gazebo.sh open a world in Gazebo
```

## Run natively on Ubuntu 26.04

On an Ubuntu 26.04 machine (amd64 or arm64) Gazebo runs without containers and opens its window on your own display. Gazebo Jetty comes from ROS 2 Lyrical (`ros-lyrical-ros-gz` and its `gz_*_vendor` packages): the OSRF repository has no `gz-jetty` for Ubuntu 26.04 on arm64. Sourcing `/opt/ros/lyrical/setup.bash` puts `gz` on `PATH` and gz-sim where CMake finds it; `setup.bash` does that for you when no ROS environment is active.

**1. ROS 2 Lyrical, Gazebo Jetty and the system packages**

```sh
sudo apt install -y software-properties-common curl && sudo add-apt-repository -y universe
V=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F tag_name | awk -F'"' '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/$V/ros2-apt-source_$V.resolute_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb && sudo apt update
sudo apt install -y ros-lyrical-desktop ros-dev-tools ros-lyrical-ros-gz \
    python3-pip python3-tk python3-yaml python3-pytest default-jre-headless \
    cmake build-essential git
```

**2. Environment and run**

```sh
echo 'source <repository>/simulator/setup.bash' >> ~/.bashrc && source ~/.bashrc
<repository>/simulator/scripts/run_gazebo.sh                    # empty world
<repository>/simulator/scripts/run_gazebo.sh --world NAME       # gazebo/worlds/NAME.sdf
```

For the A3Sys ROS packages (MyRobot, Tank), see [`lyrical_pkg/README.md`](../lyrical_pkg/README.md).

## MyRobot on a Pioneer 2-AT

The MyRobot example of A3Sys runs on a simulated Pioneer 2-AT in a mine gallery. Its model and world live in the ROS package [`a3sys_myrobot_gazebo`](../lyrical_pkg/applications/myrobot/a3sys_myrobot_gazebo/README.md), which installs them, and are linked here so that `run_gazebo.sh` finds them too. To look at the world and the robot alone, with no ROS:

```sh
scripts/run_gazebo.sh --world mine_gallery --software-gl      # --software-gl on a VM such as lemu
```

To run the whole system (Gazebo, the ROS bridge, Nav2, the robot software, A3Sys and its console), build the ROS packages and use the launch file:

```sh
sudo apt install ros-lyrical-navigation2 ros-lyrical-nav2-bringup ros-lyrical-pointcloud-to-laserscan
cd <repository>/lyrical_pkg && colcon build --packages-up-to a3sys_myrobot_gazebo && source install/setup.bash
ros2 launch a3sys_myrobot_gazebo myrobot_gazebo.launch.py software_gl:=true
```

## Run in a container

Build the image from the repository root:

```sh
podman build -t sas-sim:latest -f simulator/Containerfile simulator
```

The scripts run **inside** the `sas-sim` container. There, `~/simulator` is this folder of the repository, mounted from the host, so you can edit files on the host and use them in the container straight away. The container uses the host's display and GPU.

```sh
cd <repository root>
xhost +local:$HOSTNAME          # let the container open windows on your display
podman run -d --privileged --userns=keep-id \
    -v $XDG_RUNTIME_DIR:$XDG_RUNTIME_DIR -v /dev/dri:/dev/dri:rslave -v /tmp:/run/host/tmp:slave \
    -v ./simulator:/home/oper/simulator:Z \
    --hostname=sas-sim --name sas-sim localhost/sas-sim:latest initcnt
podman exec -it -u root sas-sim login oper
oper@sas-sim $ ~/simulator/scripts/run_gazebo.sh
```

If the container is stopped (after a reboot, for example), run `podman start sas-sim`, then the `podman exec` line. If `podman run` says the name is already in use, remove the old container with `podman rm -f sas-sim`.

## Options of run_gazebo.sh

| Option | Effect |
|---|---|
| `--world NAME\|FILE` | a world of `gazebo/worlds`, an SDF file, or a world installed with Gazebo; default `empty.sdf` |
| `--headless` | server only, no window |
| `--paused` | start paused |
| `--software-gl` | Mesa llvmpipe (OpenGL 4.5 in software) and Qt on X11, for a VM or a driver without OpenGL 3.3 |
| `--gui-engine ogre\|ogre2` | render engine of the window; `ogre` needs older OpenGL |

Any other arguments go to `gz sim`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Authorization required` or Gazebo does not open a window | On the host: `xhost +local:$HOSTNAME`. With X11 rather than Wayland, also mount `-v /tmp/.X11-unix:/tmp/.X11-unix` |
| `gz-sim-gui-client has stopped unexpectedly`; the log says `OpenGL 3.3 is not supported` and the GUI segfaults in Ogre | The GPU driver (often in a VM) does not offer OpenGL 3.3, which Ogre2 needs. Run `scripts/run_gazebo.sh --software-gl` (Mesa llvmpipe, slower), or `--gui-engine ogre` (Ogre 1), or both. `glxinfo -B` (package `mesa-utils`) shows the OpenGL version you have |
| A new run shows an old world | A Gazebo server from an earlier run is still alive. Stop it with `pkill -f 'gz sim'` and start again |
