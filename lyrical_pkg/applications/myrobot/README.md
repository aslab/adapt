# MyRobot — example application of A3Sys

**ASLab – Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)**
AIRSHIP project (Horizon Europe GA 101096487). BSD-3-Clause licence.

MyRobot is a small example application of A3Sys. It supervises a ground robot driven by Nav2, the standard ROS 2 navigation stack. The robot has a LiDAR, an RGB-D camera, AMCL localisation, a battery, a power distribution unit (PDU) and a radio link to the operator. The example follows the running example of the SysSelf article (scenarios Sc1, Sc4 and Sc5).

The A-1 airship application of AIRSHIP (in aslab/airship_a3sys) is large. MyRobot shows the least that an application needs:

- one Python class that turns raw data into observations and evaluates them;
- one ROS adapter that subscribes to the robot's topics;
- configuration files, generated from a SysML model;
- a mock-up of the robot with test scenarios, and an operation console in the terminal.

It uses only standard ROS messages, so it needs no interfaces package of its own.

For a guided tour, read [A3Sys 11 — The MyRobot Example](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_11_MyRobot_Example.md). [A3Sys 09 — Applying A3Sys](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_09_Applying_A3Sys.md) uses MyRobot as its worked example of how to write an application.

## What the example shows

| Situation | What A3Sys does (at the highest authority level, L5) |
|---|---|
| The LiDAR driver is alive but publishes only zeros | A3Sys detects this from the data itself, not from the driver's health. It first power-cycles the LiDAR through the PDU. If the LiDAR does not recover, it switches navigation to the camera: `pointcloud_to_laserscan` turns the camera's point cloud into a laser scan, and the robot drives on |
| The operator link is lost | No reconfiguration can restore the link, so A3Sys changes the goal: the robot drives to a safe waypoint and waits there |
| The battery will not cover the distance to the goal | A3Sys predicts the shortfall before the battery runs out and sends the robot to the safe waypoint while it can still reach it |

At lower authority levels the same situations are only logged (L1), advised to people (L2), or tried on a second, shadow copy of Nav2 (L3).

## Packages and files

```
myrobot/
├── a3sys_myrobot/                  the application: what runs on the robot
│   ├── a3sys_myrobot/
│   │   ├── application.py          MyRobotApplication: observation and evaluation
│   │   └── ros_adapter.py          MyRobotRosAdapter: subscriptions to the robot's topics
│   ├── config/
│   │   ├── deployments/
│   │   │   ├── myrobot_m.yaml      on the mock-up: ceiling L5, fault injection on
│   │   │   └── myrobot_soi.yaml    on the real robot: ceiling L2, observe and advise only
│   │   ├── models/                 GENERATED from model/myrobot/A3SysMyRobot.sysml
│   │   │   ├── my_robot_application_model.yaml   self-model
│   │   │   └── my_robot_catalogue.yaml           catalogue of adaptations
│   │   └── release_manifest.json   SHA-256 of each configuration file
│   ├── launch/myrobot.launch.py    A3Sys core with MyRobot, for the real robot
│   └── test/                       unit tests, SysML sync, OWL export
└── a3sys_myrobot_mockups/          the mock-up: for development and tests
    ├── a3sys_myrobot_mockups/
    │   ├── sim.py                  RobotWorld: one-dimensional robot, faults, effect servers
    │   ├── scenarios.py            scenarios R1–R4 and their expected outcomes
    │   ├── harness.py              MyRobotWorld: connects RobotWorld to the generic harness
    │   ├── mockup_node.py          ROS 2 node that publishes and serves what the robot would
    │   ├── ci.py                   headless regression of every scenario at every level
    │   ├── runtime.py              MyRobotRuntime: mock-up and A3Sys core in one process, no ROS
    │   └── console.py              operation console in the terminal (Textual), no ROS
    ├── launch/myrobot_m.launch.py  A3Sys core + mock-up + console
    └── test/                       scenario regression, ROS 2 integration test
└── a3sys_myrobot_gazebo/           the robot simulated in Gazebo: a Pioneer 2-AT with Nav2
    ├── a3sys_myrobot_gazebo/
    │   ├── robot_software.py       RobotSoftware: PDU, LiDAR faults, scan switch, battery, mission (no ROS)
    │   └── robot_node.py           ROS 2 node: the robot's software around Gazebo and Nav2
    ├── models/pioneer2at/          the Pioneer 2-AT (SDF): 2D LiDAR, RGB-D camera, skid steer
    ├── worlds/, maps/              the mine gallery and its Nav2 map (tools/make_world.py)
    ├── config/                     bridge topics, Nav2 parameters, the mission (patrol, safe waypoint)
    ├── launch/myrobot_gazebo.launch.py   Gazebo + bridge + Nav2 + robot software + A3Sys + console
    └── test/                       robot software, world and map, ROS 2 integration with A3Sys
```

### `a3sys_myrobot`: the application

[`application.py`](a3sys_myrobot/a3sys_myrobot/application.py) holds `MyRobotApplication`, a subclass of the generic `a3sys.core.application.Application`. It has two parts:

- **Observation**
  - `lidar_scan()` counts the valid readings in each raw scan (finite, non-zero, within the range limits). If none is valid, the component `lidar` is unavailable, even though its driver still runs.
  - `battery()` turns the state of charge into the metric `battery_soc`.
  - Everything else arrives through the generic `/diagnostics` observer: the pose covariance from `amcl`, the distances to the goal and to the safe waypoint from `nav2`, and the health of the other components.
- **Evaluation**
  - The usable range is the battery range minus a 10 % reserve. A full battery gives 3000 m; both figures are parameters of the self-model.
  - From the usable range, `evaluate()` derives `goal_range_margin_m`, used by the requirement `goal_reachable`. It also derives the predicate `safe_waypoint_reachable`, which is the precondition of the adaptation `go_to_safe_waypoint`.
  - It produces one anticipation, `goal_range`, which is a threat when the margin is negative.
  - `validate_trajectory()` rejects a path longer than the usable range.

[`ros_adapter.py`](a3sys_myrobot/a3sys_myrobot/ros_adapter.py) holds `MyRobotRosAdapter`. It subscribes to `/lidar/scan` (`sensor_msgs/LaserScan`) and `/battery_state` (`sensor_msgs/BatteryState`) and passes the data to the application. Everything else is done by the generic core node:

- it reads `/diagnostics`, `/a3sys/in/mission` and `/a3sys/in/stack_configuration`;
- it calls the effector services named in the deployment configuration.

There is no MyRobot node: the generic node `a3sys_core` loads the application and the adapter by the names given in the deployment configuration (`application:` and `ros_adapter:`).

**Configuration files.** A3Sys checks every file under `config/` against `release_manifest.json` at start-up. It refuses to start if a file is missing or was changed.

- **Self-model** (`my_robot_application_model.yaml`):
  - values, stakeholders and components;
  - two designs of the function `navigation`: `nav_lidar` (quality 0.9) and `nav_camera` (quality 0.5);
  - the requirements `pose_covariance` (≤ 0.5 m) and `goal_reachable` (predicted);
  - the objectives `waypoints_goal` and `safe_waypoint`.
- **Catalogue** (`my_robot_catalogue.yaml`), with four verified adaptations:

  | Adaptation | Kind | Trigger | Effect |
  |---|---|---|---|
  | `power_cycle_lidar` | power-cycle a node | `lidar` unavailable | Power-cycles PDU port 3. Waits 4 s for the LiDAR to recover |
  | `use_camera_scan` | substitute a function design | `navigation` failed or `pose_covariance` violated | Switches navigation to `nav_camera` |
  | `go_to_safe_waypoint` | change the objective | `operator_communication` failed or `goal_reachable` violated, if the safe waypoint is in range | Sends the robot to the safe waypoint |
  | `recommend_operator_check` | recommend to people | `operator_communication` failed | Asks people to check the link and the robot |

- **Deployments**:

  | Setting | `myrobot_m` (mock-up) | `myrobot_soi` (robot in operation) |
  |---|---|---|
  | Ceiling | L5 | L2 |
  | Highest adaptation mode | `DYNAMIC` | `STATIC` |
  | Raise the level only at rest | no | yes, only while `PARKED` or `ARRIVED` |
  | Fault injection | allowed | not allowed |
  | Shadow Nav2, mission command path | available | not available |
  | Switchable PDU ports | `pdu_port_3` | none |

### `a3sys_myrobot_mockups`: the mock-up

[`sim.py`](a3sys_myrobot_mockups/a3sys_myrobot_mockups/sim.py) holds `RobotWorld`. It needs no ROS.

- **The route.** The robot drives at 0.8 m/s along a 1500 m route. It starts at 200 m, and the safe waypoint is at 100 m.
- **Localisation.** AMCL localises on the LiDAR scan (`nav_lidar`) or on the camera scan (`nav_camera`). Without a usable scan, the pose covariance rises to 2.5 m and the robot stops.
- **Effect servers.** The world plays the robot's services and refuses any request stamped below the level it needs, as a real robot must:
  - shadow Nav2: L3;
  - active Nav2 and PDU: L4;
  - mission manager: L5.
- **Faults:**

| Fault | Effect |
|---|---|
| `lidar_zeros` | The LiDAR publishes zeros until the end of the run |
| `lidar_transient` | The LiDAR publishes zeros until it is power-cycled |
| `camera_loss` | The camera disappears from the diagnostics |
| `link_loss`, `link_restore` | The operator link disappears from, or returns to, the diagnostics |
| `battery_drain` | The state of charge is capped at 35 % and consumption is tripled |

`clear:<fault>` removes an active fault, for example `clear:lidar_zeros`: the LiDAR publishes valid ranges again, the camera or the operator link returns, or the consumption is nominal again (the charge already lost stays lost). `link_restore` is the same as `clear:link_loss`, and a power cycle ends `lidar_transient`. A scenario can remove a fault at a given time with the same event name, and the removal is logged as ground truth like the injection.

[`scenarios.py`](a3sys_myrobot_mockups/a3sys_myrobot_mockups/scenarios.py) defines the scenarios. Each one is run at the levels listed, and a check function states the expected outcome at each level.

| Id | Scenario | Levels | Fault |
|---|---|---|---|
| R1 | Nominal navigation | L1 | none |
| R2 | LiDAR publishes zeros (SysSelf Sc1, Sc4) | L1–L5 | `lidar_zeros` at 10 s |
| R2c | Same, at L4 with the operator's confirmation instead of pre-approval | L4 | `lidar_zeros` at 10 s |
| R2t | LiDAR recovers after a power cycle | L4, L5 | `lidar_transient` at 10 s |
| R3 | Operator link lost (SysSelf Sc5) | L1, L2, L5 | `link_loss` at 10 s |
| R4 | Battery no longer covers the goal | L1, L5 | `battery_drain` at 10 s |

Every run also checks that:

- the level never goes above the ceiling;
- only the console raises the level;
- the wheel motors (`base`) are never switched;
- no mission command is stamped below L5.

[`harness.py`](a3sys_myrobot_mockups/a3sys_myrobot_mockups/harness.py) connects `RobotWorld` to the generic harness of `a3sys_mockups`, so the scenarios run headless, without ROS. [`mockup_node.py`](a3sys_myrobot_mockups/a3sys_myrobot_mockups/mockup_node.py) puts the same world on ROS 2:

- **Publishes:** `/diagnostics`, `/lidar/scan`, `/battery_state`, `/a3sys/in/mission` and `/a3sys/in/stack_configuration`.
- **Serves the robot's effectors:** `/nav2/a3sys_reconfigure`, `/nav2_shadow/a3sys_reconfigure`, `/pdu/switch_load` and `/mission/a3sys_command`.
- **Serves the test controls:** `/a3sys_m/select_scenario` and `/a3sys_m/inject_fault`.

[`runtime.py`](a3sys_myrobot_mockups/a3sys_myrobot_mockups/runtime.py) runs the same world and the A3Sys core in one process, advanced on demand, with the operator's commands. [`console.py`](a3sys_myrobot_mockups/a3sys_myrobot_mockups/console.py) is the operation console built on it (see "Run the operation console in a terminal").

## Build

The packages depend on `a3sys`, `a3sys_mockups`, `a3sys_interfaces` and `a3sys_console`, all in `lyrical_pkg/`. The A3Sys image builds and tests them all:

```bash
cd lyrical_pkg
podman build -t a3sys:3.0.0-lyrical -f Containerfile .
podman run --rm a3sys:3.0.0-lyrical a3sys-test        # colcon test of every package + headless regressions
```

In your own ROS 2 Lyrical workspace, build them with colcon:

```bash
colcon build --packages-up-to a3sys_myrobot_mockups
source install/local_setup.bash
```

## Run on the mock-up

One launch file starts three nodes: the A3Sys core with the deployment `myrobot_m`, the robot mock-up and the A3Sys Control Console.

```bash
podman run --rm -it a3sys:3.0.0-lyrical ros2 launch a3sys_myrobot_mockups myrobot_m.launch.py
```

| Argument | Default | Meaning |
|---|---|---|
| `scenario` | none | Start a scenario at once, e.g. `scenario:=R2`. Without it the robot drives normally until you select a scenario or inject a fault |
| `seed` | `0` | Random seed of the mock-up's noise |
| `console` | `true` | `console:=false` starts no console. Drive A3Sys from the command line instead |
| `log_dir` | `~/.ros/a3sys` | Where the decision log is written |

The launch sets `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, so no ROS traffic leaves the computer. In a container without a display, the console runs in text mode. For the graphical console on a Linux host, share the X display:

```bash
podman run --rm -it -e DISPLAY --net=host -v /tmp/.X11-unix:/tmp/.X11-unix \
    a3sys:3.0.0-lyrical ros2 launch a3sys_myrobot_mockups myrobot_m.launch.py
```

If the window fails with "Authorization required", run `xhost +local:` on the host first.

### Try it: the LiDAR publishes zeros

1. Start the launch without a scenario. The console shows **L1 Monitoring**, and every component is available.
2. In *Controls*, raise the level to **L5**, confirm the dialog and acknowledge the banner.
3. In *Scenarios*, inject `lidar_zeros`.
4. Watch *Situation*. `lidar` becomes unavailable, then `navigation` fails and the robot stops.
5. Watch *Decisions*. `power_cycle_lidar` is executed first. The LiDAR does not recover, so 4 s later `use_camera_scan` is executed, and the robot drives on using the camera.
6. Press the red *LOWER TO L1* button to go back. Lowering the level never needs confirmation.

Repeat at L1, L2 and L3 to see the same fault logged, advised, or applied only to the shadow Nav2. At L4, A3Sys acts only after a person agrees: either pre-approve `power_cycle_lidar use_camera_scan` in *Controls*, or confirm each pending decision in *Decisions*.

### Drive it from the command line

Everything the console does is a ROS 2 service call. In a second shell in the same container (`podman exec -it <container> a3sys-entrypoint bash`):

```bash
ros2 service call /a3sys/set_level a3sys_interfaces/srv/SetLevel \
    "{target_level: 5, source: 0, confirmed: true, reason: test}"
ros2 service call /a3sys/pre_approve a3sys_interfaces/srv/PreApprove \
    "{adaptation_ids: [power_cycle_lidar, use_camera_scan]}"
ros2 service call /a3sys_m/select_scenario a3sys_interfaces/srv/SelectScenario "{scenario_id: R2, seed: 0}"
ros2 service call /a3sys_m/inject_fault a3sys_interfaces/srv/InjectFault "{fault_id: lidar_zeros}"
ros2 service call /a3sys_m/inject_fault a3sys_interfaces/srv/InjectFault "{fault_id: 'clear:lidar_zeros'}"
ros2 service call /a3sys/confirm a3sys_interfaces/srv/ConfirmAdaptation "{decision_id: <id>, approved: true}"
ros2 topic echo /a3sys/console/decisions --field adaptation_id
```

The console stops sending its heartbeat when it is not running (`console:=false`). Depending on the deployment, A3Sys may then lower the level, so a script should publish `std_msgs/Empty` on `/a3sys/console/heartbeat`. [`test_ros_integration.py`](a3sys_myrobot_mockups/test/test_ros_integration.py) shows how, and it is a good start for scripts of your own.

## Run in Gazebo on a Pioneer 2-AT

[`a3sys_myrobot_gazebo`](a3sys_myrobot_gazebo/README.md) replaces the mock-up with a Pioneer 2-AT simulated in Gazebo Jetty. The robot drives a patrol through a mine gallery with Nav2 and AMCL, on a simulated 2D LiDAR and RGB-D camera, and A3Sys supervises it through the same interfaces as on the mock-up. Faults are injected in the same way, so the walk-through above works unchanged, and the switch to the camera scan really changes what Nav2 drives on.

On Ubuntu 26.04 with ROS 2 Lyrical:

```bash
sudo apt install ros-lyrical-ros-gz ros-lyrical-navigation2 ros-lyrical-nav2-bringup ros-lyrical-pointcloud-to-laserscan
colcon build --packages-up-to a3sys_myrobot_gazebo && source install/setup.bash
ros2 launch a3sys_myrobot_gazebo myrobot_gazebo.launch.py                  # add software_gl:=true in a VM
```

## Run the operation console in a terminal

The operation console runs the mock-up and the A3Sys core in one process, in simulated time, without ROS. It is built with [Textual](https://textual.textualize.io/), like the console of the [tank example](../tank/README.md). Use it on a laptop to try A3Sys on MyRobot and to walk through the scenarios. With the ROS 2 launch above, use the A3Sys Control Console instead.

It needs `pyyaml` and `textual` (`pip install pyyaml textual`; the A3Sys image does not install Textual). From the source tree, with no colcon build and no `PYTHONPATH`, in a terminal of about 170 x 48 characters:

```bash
cd lyrical_pkg/applications/myrobot/a3sys_myrobot_mockups
python3 -m a3sys_myrobot_mockups.console                  # the robot drives; inject faults yourself
python3 -m a3sys_myrobot_mockups.console --scenario R2    # load a scenario: its timed events
```

After a colcon build, run `ros2 run a3sys_myrobot_mockups a3sys_myrobot_console` with the same options.

| Option | Default | Meaning |
|---|---|---|
| `--scenario ID` | none | Load a scenario (R1–R4 and variants): its pre-approvals and timed events. The events happen at their times counted from the start. The level is left to you |
| `--speed N` | `5` | Simulated seconds per second: 1, 2, 5, 10 or 20 |
| `--config NAME` | `myrobot_m` | Deployment configuration. `myrobot_soi` has ceiling L2 and allows no fault injection |
| `--seed N` | `0` | Random seed of the mock-up's noise |
| `--reasoner` | `python` | `pellet` or `hermit` check the self-model with an OWL reasoner at start-up (needs Java) |
| `--no-log` | | Do not write the JSONL decision log |

The screen has six parts:

- **Banner:** the authority level, in its colour, the ceiling, the adaptation mode, the deployment, the scenario, the simulated time and the speed. It turns black if A3Sys enters its FAULT state, and counts the decisions waiting for confirmation.
- **Robot:** phase and goal; the route as one line, with the safe waypoint `S`, the goal `G` and the robot `R`; position, speed, battery, the navigation design in use (and the shadow Nav2's when it differs), the pose covariance, the valid readings of the LiDAR scan, the operator link and the active faults. Below them, the anticipation of the battery range, and the battery and speed over the last two minutes.
- **Components:** each component with what the mock-up knows (OK, FAULT, UNPOWERED) next to what A3Sys infers from what it observes, and the PDU port that powers it.
- **A3Sys self-model:** the status of each function with the design in use, then the requirements, objectives, values and key metrics.
- **Inject:** the faults of the mock-up, and two faults of A3Sys itself (`a3sys:a3sys_internal`, `a3sys:stale_bus`). A red dot marks a mock-up fault that is active.
- **Decisions and events:** each decision of A3Sys with its state, level, trigger and value changes, merged in time order with what the robot did with each request: reconfigurations, power cycles, goal changes, advisories and refusals.

| Key | Action |
|---|---|
| up, down, enter | Choose a fault in *Inject* and inject it (logged as ground truth) |
| `r` | Remove the chosen fault if it is active (`clear:<fault>`, also logged as ground truth) |
| `+` `-` | Raise the level (a confirmed request from the console) or lower it. `0` lowers it to L1 |
| `m` | Switch the adaptation mode between STATIC and DYNAMIC (DYNAMIC only up to the deployment's highest mode) |
| `a` | Pre-approve adaptations for L4: the scenario's list, or else every pre-approvable one |
| `y` `x` | Confirm or reject the oldest decision waiting for confirmation (L4) |
| space, `f`, `q` | Pause, change the speed, quit |

To see the LiDAR loss at L5: start the console, press `+` four times, then press enter on `lidar_zeros`. A3Sys power-cycles the LiDAR, and 4 s later switches navigation to the camera scan; the robot drives on. Press `r` on `lidar_zeros` to remove the fault: A3Sys sees the LiDAR available again, but it does not switch back to it, as the catalogue has no adaptation for that. Press `0` and inject the fault again at L1, L2 or L3 to see it logged, advised, or applied only to the shadow Nav2. At L4, press `y` for each decision, or `a` first to pre-approve them.

A decision that waits for confirmation stays pending when the level is raised further: if the fault came at L4, press `y` (or `x`) even after raising to L5.

## Run the scenarios headless

The regression runs every scenario at every level listed for it (14 runs) and prints PASS or FAIL for each:

```bash
ros2 run a3sys_myrobot_mockups a3sys_myrobot_ci --report report.json
```

| Option | Meaning |
|---|---|
| `--only R2,R3` | Run only these scenarios |
| `--seed N` | Change the mock-up's noise; the outcomes must not change |
| `--reasoner pellet` | Also check the self-model and catalogue with an OWL reasoner (`python`, `pellet` or `hermit`; Pellet and HermiT need Java) |
| `--config myrobot_soi` | Run on the in-operation configuration. Runs above its ceiling L2 fail on purpose: A3Sys refuses to raise the level, so it only advises |
| `--report FILE` | Write a JSON report |

The regression and the unit tests are plain Python and also run without ROS, for example natively on macOS. From `lyrical_pkg`, with a virtual environment holding `pyyaml`, `pytest` and `owlready2==0.51`:

```bash
ROBOT=applications/myrobot
(cd $ROBOT/a3sys_myrobot && ../../../.venv/bin/python -m pytest -q test)
(cd $ROBOT/a3sys_myrobot_mockups && ../../../.venv/bin/python -m pytest -q test)
PYTHONPATH=a3sys:a3sys_mockups:$ROBOT/a3sys_myrobot:$ROBOT/a3sys_myrobot_mockups \
    .venv/bin/python -m a3sys_myrobot_mockups.ci
```

The tests skip what they cannot run:

- the ROS 2 integration test needs ROS;
- the OWL tests need Owlready2, and Java for the reasoners;
- the SysML sync test needs `model/`, which is not in the container.

## Run on a real robot

On the robot, start only the A3Sys core with MyRobot. Run the console on the operator station.

```bash
ros2 launch a3sys_myrobot myrobot.launch.py deployment:=myrobot_soi    # on the robot
ros2 launch a3sys_console console.launch.py                           # on the operator station
```

The robot's software must provide what the mock-up provides:

| Interface | Type | Content |
|---|---|---|
| `/lidar/scan` | `sensor_msgs/LaserScan` | The LiDAR driver's own scan. Nav2 reads `/scan`, which the camera adaptor may produce instead |
| `/battery_state` | `sensor_msgs/BatteryState` | `percentage`, from 0 to 1 |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | One status per component, named as in the self-model. `amcl` carries `pose_cov_m`. `nav2` carries `distance_to_goal_m` and `distance_to_safe_waypoint_m` |
| `/a3sys/in/mission` | `a3sys_interfaces/MissionState` | The objective and the phase (`NAVIGATING`, `PARKED` or `ARRIVED`) |
| `/a3sys/in/stack_configuration` | `a3sys_interfaces/StackConfiguration` | The design each function uses now |
| `/nav2/a3sys_reconfigure` | service `Reconfigure` | Switches `navigation` to `nav_camera`. Must refuse requests stamped below L4 |
| `/pdu/switch_load` | service `SwitchLoad` | Power-cycles `pdu_port_3`. Must refuse requests stamped below L4 |
| `/mission/a3sys_command` | service `CommandPath` | Changes the goal. Must refuse requests stamped below L5 |

With `myrobot_soi` (ceiling L2), A3Sys only observes and advises, so it never calls these services. Start there, and check that its advice makes sense on the real robot. Only then consider a configuration with a higher ceiling.

## Logs and replay

Every run writes a JSONL log of every cycle and decision to `log_dir`. Replay a log at L0 to check that A3Sys makes the same decisions again:

```bash
ros2 run a3sys a3sys_replay ~/.ros/a3sys/a3sys_<stamp>.jsonl --config-package a3sys_myrobot --deployment myrobot_m
```

## Changing the application

- **Self-model or catalogue.** Do not edit `config/models/*.yaml`: these files are generated. Edit [`model/myrobot/A3SysMyRobot.sysml`](../../../model/myrobot/A3SysMyRobot.sysml), then regenerate them (from the repository root):

  ```bash
  python3 lyrical_pkg/tools/sysml2yaml.py \
      --model model/myrobot/A3SysMyRobot.sysml --definition MyRobotApplicationModel \
      --output-dir lyrical_pkg/applications/myrobot/a3sys_myrobot/config/models
  ```

  `test_model_sync.py` fails if the YAML files no longer match the SysML model.
- **Any file under `config/`.** After a deliberate change, regenerate the release manifest. Otherwise A3Sys refuses to start with "configuration item altered":

  ```bash
  ros2 run a3sys a3sys_release lyrical_pkg/applications/myrobot/a3sys_myrobot/config --write
  ```

- **A new scenario.** Add an entry to `SCENARIOS` in `scenarios.py`. Give it an id, a title, the levels, the duration, the timed faults, the adaptations to pre-approve and a check function.
- **The self-model as an OWL file**, for Protégé or SPARQL queries:

  ```bash
  python3 lyrical_pkg/tools/selfmodel2owl.py --config-package a3sys_myrobot --deployment myrobot_m
  ```

## See also

- [A3Sys 11 — The MyRobot Example: How to Run and Use It](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_11_MyRobot_Example.md): the full user guide.
- [A3Sys 09 — Applying A3Sys](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_09_Applying_A3Sys.md): how this application was built, step by step.
- [`lyrical_pkg/README.md`](../../README.md): all packages, build, test, and running on macOS.
- [`model/myrobot/`](../../../model/myrobot/): the SysML v2 model of the application.
