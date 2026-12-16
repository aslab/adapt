# MyRobot in Gazebo — A3Sys on a simulated Pioneer 2-AT

**ASLab – Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)**
AIRSHIP project (Horizon Europe GA 101096487). BSD-3-Clause licence.

This package runs the [MyRobot example](../README.md) of A3Sys on a simulated robot instead of the one-dimensional mock-up. A Pioneer 2-AT drives a patrol through a mine gallery in Gazebo Jetty, with Nav2 and AMCL, and A3Sys supervises it through the same interfaces as on the mock-up and on a real robot.

| Part | What it is |
|---|---|
| Robot | [`models/pioneer2at`](models/pioneer2at/model.sdf): a skid-steer Pioneer 2-AT built from primitive shapes (0.50 × 0.49 m, 0.222 m wheels, 14 kg, 0.7 m/s at most). Four driven wheels with the gz DiffDrive system |
| Sensors | A 2D LiDAR like the SICK LMS200 of the Pioneer (180°, 1°, 30 m, 10 Hz) and an RGB-D camera on a mast (87°, 320 × 240, 10 m, 5 Hz) |
| World | [`worlds/mine_gallery.sdf`](worlds/mine_gallery.sdf): a loop of 4 m wide tunnels round a rock block, 36 × 20 m, with a refuge chamber (the safe waypoint), niches and pillars. [`maps/mine_gallery.pgm`](maps/mine_gallery.pgm) is its Nav2 map. Both come from [`tools/make_world.py`](tools/make_world.py) |
| Navigation | Nav2 (`nav2_bringup`): map server, AMCL, Regulated Pure Pursuit ([`config/nav2_params.yaml`](config/nav2_params.yaml)). `pointcloud_to_laserscan` turns the camera's point cloud into `/camera/scan` |
| Robot software | [`robot_node.py`](a3sys_myrobot_gazebo/robot_node.py) (`a3sys_myrobot_robot`): what the robot adds for A3Sys, and the fault injection of the mock-up (below) |
| A3Sys | The A3Sys core with `a3sys_myrobot` (deployment `myrobot_m` by default) and the A3Sys Control Console |

## What the robot software does

It gives A3Sys what the mock-up gives (see "Run on a real robot" in the [MyRobot README](../README.md)), from the simulated robot:

| Interface | In Gazebo |
|---|---|
| `/lidar/scan` | The Gazebo LiDAR (`/lidar/raw`), passed on by the "LiDAR driver": nothing while the LiDAR has no power, zeros under a LiDAR fault |
| `/scan` (read by Nav2: AMCL, costmaps, collision monitor) | The LiDAR scan with the design `nav_lidar`, the camera scan with `nav_camera` |
| `/battery_state` | The state of charge falls with the distance driven: a full battery lasts 3000 m, the figure of the self-model |
| `/diagnostics` | `camera` (camera_info arrives), `pointcloud_to_laserscan` (camera scan arrives), `amcl` with `pose_cov_m` (from `/amcl_pose`), `nav2` with `distance_to_goal_m` (along the rest of the patrol), `distance_to_safe_waypoint_m` (along the path the Nav2 planner finds) and `speed_mps`, `base` (odometry arrives), `operator_link`. The LiDAR is judged by A3Sys from its scan |
| `/a3sys/in/mission` | Objective `waypoints_goal` (the patrol) or `safe_waypoint`; phase `PARKED` until Nav2 is up, then `NAVIGATING`, then `ARRIVED` |
| `/nav2/a3sys_reconfigure` (L4) | Switches what Nav2 reads on `/scan` |
| `/nav2_shadow/a3sys_reconfigure` (L3) | Records the shadow stack's design. No second Nav2 runs: the shadow stack exists only in the published stack configuration, as on the mock-up |
| `/pdu/switch_load` (L4) | Port `pdu_port_3` powers the LiDAR. A power cycle silences it for 2 s and ends `lidar_transient` |
| `/mission/a3sys_command` (L5) | Sends Nav2 to the safe waypoint (the refuge chamber), or back to the patrol |
| `/a3sys_m/inject_fault`, `/a3sys_m/select_scenario` | The faults of the mock-up, and its scenarios R1–R4 (their faults at their times, counted from the start of the patrol) |

The faults are those of the mock-up: `lidar_zeros`, `lidar_transient`, `camera_loss`, `link_loss`, `link_restore`, `battery_drain` (here the charge is capped at 15 %, which leaves 150 m above the 10 % reserve, and the consumption is doubled: injected during the first lap, the rest of the 180 m patrol is no longer covered), and `clear:<fault>`.

Every effect point refuses a request stamped below its level, as a real robot must.

## Install

On Ubuntu 26.04 with ROS 2 Lyrical (amd64 or arm64), Gazebo Jetty comes with `ros_gz`:

```bash
sudo apt install ros-lyrical-ros-gz ros-lyrical-navigation2 ros-lyrical-nav2-bringup \
    ros-lyrical-pointcloud-to-laserscan ros-lyrical-rviz2 python3-yaml python3-pytest default-jre-headless
pip install --break-system-packages owlready2==0.51     # the OWL reasoner of A3Sys (or use a venv)
```

Build the A3Sys packages with this one, from `lyrical_pkg` (or a workspace that holds it):

```bash
source /opt/ros/lyrical/setup.bash
colcon build --packages-up-to a3sys_myrobot_gazebo
source install/setup.bash
```

## Run

```bash
ros2 launch a3sys_myrobot_gazebo myrobot_gazebo.launch.py
```

On a virtual machine or a GPU without OpenGL 3.3 (for example lemu), render in software:

```bash
ros2 launch a3sys_myrobot_gazebo myrobot_gazebo.launch.py software_gl:=true
```

The Gazebo window opens with the robot at the start of the south tunnel. After a few seconds Nav2 is up, the robot software sees the robot localised, and the patrol begins: the console shows the phase `NAVIGATING` and every component available. Then try the LiDAR loss as on the mock-up:

1. In the console, raise the level to **L5**.
2. Inject `lidar_zeros`.
3. A3Sys sees the LiDAR unavailable (its scan has no valid reading), so `navigation` fails. It power-cycles the LiDAR (`power_cycle_lidar`): the LiDAR is silent for 2 s and comes back still publishing zeros. 4 s later A3Sys switches navigation to the camera (`use_camera_scan`): Nav2 now reads the camera scan on `/scan`, and the robot drives on.

With `rviz:=true` RViz shows the map, the particles of AMCL and the `/scan` that Nav2 reads, so you can see the switch from the LiDAR to the narrower camera scan.

| Argument | Default | Meaning |
|---|---|---|
| `software_gl` | `false` | Render with Mesa's llvmpipe and Qt on X11 (`LIBGL_ALWAYS_SOFTWARE=1`, `QT_QPA_PLATFORM=xcb`), for a machine without OpenGL 3.3. The sensors render in software too: expect the simulation to run slower than real time |
| `gui` | `true` | `gui:=false` runs Gazebo without its window (`gz sim -s --headless-rendering`); the LiDAR and the camera still render |
| `gui_engine` | | `ogre` for the older engine in the Gazebo window, if `ogre2` fails even with `software_gl:=true` |
| `rviz` | `false` | Open RViz with the Nav2 view |
| `console` | `true` | Start the A3Sys Control Console |
| `a3sys` | `true` | `a3sys:=false` runs the robot and Nav2 without A3Sys |
| `deployment` | `myrobot_m` | `myrobot_soi` for the configuration of the robot in operation (ceiling L2, no fault injection by A3Sys) |
| `scenario` | | `R2`, `R2t`, `R3`, `R4`: the scenario's faults at their times from the start of the patrol. The level is left to you |
| `laps` | `2` | Laps of the patrol (about 92 m each) |
| `log_dir` | `~/.ros/a3sys` | Where the A3Sys decision log is written |

Everything runs on simulated time (`use_sim_time`), A3Sys included, so its timers and its log follow Gazebo when the simulation runs slower than real time. `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` keeps the ROS traffic on the computer.

The command-line calls of the [MyRobot README](../README.md#drive-it-from-the-command-line) work unchanged, for example:

```bash
ros2 service call /a3sys/set_level a3sys_interfaces/srv/SetLevel "{target_level: 5, source: 0, confirmed: true, reason: test}"
ros2 service call /a3sys_m/inject_fault a3sys_interfaces/srv/InjectFault "{fault_id: lidar_zeros}"
ros2 topic echo /a3sys/in/stack_configuration
```

## Differences from the mock-up

- The robot really drives: AMCL, the costmaps and the controller run on the simulated scans. With the LiDAR publishing zeros, AMCL gets no valid beam and the pose covariance grows only as the robot moves, and on the camera scan (87° instead of 180°) AMCL localises less well. The mock-up stops the robot at once instead.
- The shadow Nav2 is not run, only recorded (see above).
- The skid-steer wheels slip sideways when the robot turns, as on the real Pioneer, so the odometry drifts in yaw and AMCL corrects it.
- The gz RGB-D camera publishes its point cloud with x forward, so its frame is `camera_link`, not an optical frame. If the camera scan in RViz is rotated against the walls, this assumption is wrong for your Gazebo version.

## Changing the world or the mission

The patrol, the start and the safe waypoint are in [`config/mission.yaml`](config/mission.yaml). The walls are in `WALLS` in [`tools/make_world.py`](tools/make_world.py); after changing them, or the start, regenerate the world and the map:

```bash
python3 tools/make_world.py        # from this package's folder
```

It checks that every waypoint is in free space, at least 0.6 m from a wall, and that the initial pose of AMCL in `config/nav2_params.yaml` is the start. `test/test_world.py` fails if the world or the map is out of date.

## Tests

The robot software and the world are tested without ROS or Gazebo:

```bash
python3 -m pytest -q test
```
