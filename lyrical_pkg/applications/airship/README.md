# AIRSHIP A-1 — application of A3Sys

**ASLab – Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)**
AIRSHIP project (Horizon Europe GA 101096487), tasks T7.2 and T7.3. BSD-3-Clause licence.

This is the main application of A3Sys. It supervises **A-1**, the AIRSHIP craft. A-1 is a Wing-In-Ground-effect (WIG) craft, an ekranoplan: it flies close to the water surface on ground effect, and it takes off from, lands on and taxis on water.

A3Sys watches the craft's sensors, its autonomy stack (the FMS software on the companion computers), its flight control system (FCS, ArduPilot), its power network and its environment. It predicts problems before they happen, and it advises or adapts within the authority level that people allow:

| Level | What A3Sys does with a chosen adaptation |
|---|---|
| L1 | Logs what it would have done |
| L2 | Advises people |
| L3 | Applies it to a shadow copy of the autonomy stack only |
| L4 | Applies it to the real stack, after a person confirms or pre-approves it |
| L5 | Applies it on its own, including changes of objective |

The generic A3Sys packages (`lyrical_pkg/a3sys`, `a3sys_mockups`, `a3sys_console`, `a3sys_interfaces`) know nothing about A-1. Everything specific to the craft is in this folder:

- how A-1 is observed;
- how its state is evaluated and projected forward;
- its messages;
- its configuration files;
- its mock-ups and scenarios.

For the model behind the code, read [A3Sys 10 — The A3SysAirShip Model](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_10_AirShip_Model.md). The behaviour that the code implements is specified in the [A3Sys OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md); the source files cite its clause numbers (S3, AD-07, P-2 …). [MyRobot](../myrobot/README.md) is a much smaller application with the same structure, and an easier place to start.

## What the application handles

The scenarios come from the OpsCon (S1–S19). "L5" means the highest authority level; at lower levels the same decision is logged, advised or applied only to the shadow stack.

| Scenario | Situation | What A3Sys does at L5 |
|---|---|---|
| S3 | The laser altimeter is lost | Power-cycles the altimeter's power node in the AiG (power distribution and condition monitoring) network. If it does not recover, switches height estimation to the LiDAR, then GNSS + barometer, then the FCS sensors |
| S4 | GNSS degrades | Reports that no alternative localisation exists. Predicts dead-reckoning drift over the remaining leg, and returns to launch when the drift would exceed 25 m |
| S5 | Fog reduces the detection range below the stopping distance | Re-weights detection fusion towards RADAR and the thermal camera. If that is not enough, asks guidance for 70 % of cruise speed |
| S6 | The forecast sea state at the destination exceeds the landing limit (0.5 m) | Asks for a re-plan through sheltered water, or returns to launch |
| S7 | Take-off thrust is below what the current mass needs | Recommends aborting the take-off. There is no adaptation for this |
| S8 | The link to the ground control station (GCS) degrades, then is lost | Reduces cruise speed. After 10 s without the link, returns to the last waypoint with a link, or lands in place, whichever the facts favour. Never interferes with the FCS's own link-loss failsafe |
| S12 | The battery will not reach the destination with the 20 % reserve | Returns to launch if it can. Otherwise lands at a nearby safe location if the sea allows |
| S17 | Main sensors are lost (altimeter and LiDAR, or RADAR) | Uses a verified alternative. In `DYNAMIC` mode it can assemble a new configuration from the self-model, subject to the hard constraints and a verifier |
| S18 | The primary companion computer is lost | Starts the essential FMS nodes on the secondary computer, and power-cycles the primary |
| S19 | Take-off with payload: the loaded mass is above the 95 kg cleared take-off mass, or within it with a degraded pusher | Recommends reducing the payload, or aborting the take-off when the thrust is not enough for the loaded mass. There is no adaptation for this (advice only, at L2) |

There are also scenarios for readiness before departure (S1), a nominal run (S2), an internal failure of A3Sys (S9), authority-level changes and console loss (S13), and the laptop workflow (S14). Three services are checked by the tests instead of by scripted runs: trajectory validation (S15), the power-demand estimate for each mission phase (S16) and L0 replay of a log (S10).

## Packages and files

```
airship/
├── a3sys_airship/                    the application: what runs with A3Sys on the craft
│   ├── a3sys_airship/
│   │   ├── application.py            AirShipApplication: observation, evaluation, services
│   │   ├── evaluation.py             Anticipator, PowerDemandEstimator, TrajectoryValidator
│   │   ├── ros_adapter.py            AirShipRosAdapter: A-1 subscriptions and services
│   │   └── fcs_bridge.py             read-only bridge from ArduPilot / MAVROS to A3Sys
│   ├── config/
│   │   ├── deployments/
│   │   │   ├── a3sys_m.yaml          A3Sys-M: mock-ups on a laptop
│   │   │   ├── a3sys_s.yaml          A3Sys-S: software-in-the-loop (SIL) simulation
│   │   │   ├── a3sys_c_hil.yaml      A3Sys-C on the hardware-in-the-loop (HIL) bench
│   │   │   └── a3sys_c_a1.yaml       A3Sys-C on the A-1 craft
│   │   ├── models/                   GENERATED from model/airship/A3SysAirShip.sysml
│   │   │   ├── a1_application_model.yaml   self-model
│   │   │   └── a1_catalogue.yaml           catalogue of adaptations
│   │   └── release_manifest.json     SHA-256 of each configuration file
│   ├── launch/
│   │   ├── a3sys_s.launch.py         A3Sys core + FCS bridge, over the SIL
│   │   └── a3sys_c.launch.py         A3Sys core + FCS bridge, on the HIL bench or A-1
│   └── test/                         application tests, SysML sync, yaml2sysml
├── a3sys_airship_interfaces/         A-1 messages and service (ament_cmake)
│   ├── msg/                          FcsTelemetry, PowerMonitor, EnvironmentState, CraftState
│   └── srv/                          EstimatePowerDemand
└── a3sys_airship_mockups/            the mock-ups of A3Sys-M
    ├── a3sys_airship_mockups/
    │   ├── sim.py                    MockupWorld: craft, sensors, AiG, FCS, stacks, link, computers
    │   ├── scenarios.py              scenarios S1–S19 and their expected outcomes
    │   ├── harness.py                AirShipWorld: connects MockupWorld to the generic harness
    │   ├── mockup_node.py            ROS 2 node that publishes and serves what A-1 would
    │   ├── ci.py                     headless regression of every scenario at every level
    │   ├── runtime.py                AirShipRuntime: mock-ups + A3Sys core in one process, operator commands
    │   └── console.py                A3Sys Operator Console in the terminal (Textual), no ROS
    ├── launch/a3sys_m.launch.py      A3Sys core + mock-ups + console
    └── test/                         scenario regression, replay, ROS 2 integration test, console
```

### `a3sys_airship`: the application

[`application.py`](a3sys_airship/a3sys_airship/application.py) holds `AirShipApplication`, a subclass of the generic `a3sys.core.application.Application`. It has three parts.

**Observation** turns raw inputs into components, metrics and states of the self-model:

- `fcs_telemetry()`: from the FCS telemetry, the link metrics of requirements R1–R3 (`rtt_ms`, `rssi_percent`, `time_without_link_s`), the state of charge, and the FCS mode and active failsafe.
- `power_monitor()`: from the AiG power monitor, whether each power node is on with its fuse intact, plus the state of charge and the battery capacity. A component on an unpowered node becomes unavailable at once.
- `host_status()`: whether each companion computer is up, the nodes it runs and its CPU load.
- `craft_state()`: distances to the destination, to the launch point and to the last point with a link; speed, cruise speed, mass and available thrust.
- Sensor and node health arrives through the generic `/diagnostics` observer.

**Evaluation** projects the state forward. Most of it is in [`evaluation.py`](a3sys_airship/a3sys_airship/evaluation.py):

- `Anticipator.project()` derives the predicted metrics:

  | Metric | Meaning | Requirement it feeds |
  |---|---|---|
  | `energy_margin_wh` | Energy at the destination, minus the 20 % reserve. Uses the cruise-power model and adds the landing energy | `energy_reserve` |
  | `predicted_wave_height_destination_m` | Forecast wave height at the destination | `sea_state_destination` (≤ 0.5 m) |
  | `detection_margin_m` | Detection range minus stopping distance at the current speed | `detection_vs_stopping` (in CRUISE) |
  | `predicted_drift_m` | Dead-reckoning drift over the remaining leg when GNSS is degraded | `gnss_drift` (≤ 25 m) |
  | `thrust_margin_n` | Available thrust minus 3.3 N/kg × mass | `takeoff_thrust` (in HUMP and TAKEOFF) |

  It also computes the predicates that the catalogue's adaptations need before they can be chosen: `rtl_feasible`, `return_last_link_feasible`, `return_last_link_preferred`, `land_in_place_preferred`, `landing_sea_state_ok` and `sheltered_route_available`.
- `AirShipApplication._failsafes()` predicts the time left before each ArduPilot failsafe fires, using the failsafes listed in the self-model: link loss (`FS_GCS`) and low battery (`BATT_FS_LOW_ACT`). A3Sys never conflicts with a failsafe that is acting.
- `hard_constraint_inputs()` rejects a new configuration that would conflict with an FCS failsafe. It also rejects one that would bring detection or tracking below the minimum quality (0.6) that COLREG compliance and the crew rely on.
- `TrajectoryValidator` checks a planned trajectory against the health of the functions it needs, detection range versus speed, sea state and energy (S15).
- `PowerDemandEstimator` gives the power, duration and energy of each phase: `TAKEOFF`, `CRUISE`, `LANDING`, `AVOIDANCE` and `STRONG_WIND` (S16).

**Services:** readiness figures and the power-demand estimate.

The values of the power model, thresholds and limits are parameters of the self-model, marked there as illustrative until they are agreed with the partners.

[`ros_adapter.py`](a3sys_airship/a3sys_airship/ros_adapter.py) holds `AirShipRosAdapter`:

- **Subscribes** to `/a3sys/in/fcs_telemetry`, `/a3sys/in/power`, `/a3sys/in/environment` and `/a3sys/in/craft_state`.
- **Serves** `/a3sys/estimate_power_demand`.

The generic core node does everything else:

- it reads `/diagnostics`, `/a3sys/in/mission`, `/a3sys/in/stack_configuration` and `/a3sys/in/host_status`;
- it calls the effector services named in the deployment configuration.

There is no A-1 node of A3Sys: the generic node `a3sys_core` loads the application and the adapter by the names given in the deployment configuration (`application:` and `ros_adapter:`).

[`fcs_bridge.py`](a3sys_airship/a3sys_airship/fcs_bridge.py) (executable `a3sys_fcs_bridge`) fills `/a3sys/in/fcs_telemetry` from ArduPilot's ROS 2 interface and MAVROS:

- `/ap/rc`: the link and RSSI;
- `/mavros/timesync_status`: the round-trip time;
- `/mavros/state`: the flight mode;
- `/mavros/battery`: the state of charge.

The bridge only reads: it never publishes anything to the FCS. `ardupilot_msgs` and `mavros_msgs` are not dependencies of the package, because A3Sys-M needs neither. Install them where the bridge runs. If they are missing, the bridge logs a warning and runs with the inputs it has.

### The self-model and the catalogue

These two files are generated from the SysML model. A3Sys 10 explains every element.

[`a1_application_model.yaml`](a3sys_airship/config/models/a1_application_model.yaml) is the self-model:

- **Values**, with their weights: safety (1.0), mission completion (0.6), timeliness (0.3) and energy efficiency (0.2). Each stakeholder holds some of them.
- **Components:**
  - sensors: laser altimeter, LiDAR, RADAR, EO and IR cameras, GNSS, IMU, air data, AIS;
  - FMS nodes: EKF localisation, local planner, fusion tracker;
  - the two companion computers;
  - flight-critical parts that A3Sys never switches: BMS, radio link, propulsion, FCS.

  Each sensor names the AiG node that powers it.
- **Functions and their alternative designs.** For example, height above the surface has four designs: laser altimeter (quality 1.0), LiDAR (0.8), GNSS + barometer (0.6) and FCS sensors (0.5, in M and S only).
- **Requirements** R1–R3 on the link, GNSS quality, detection versus stopping distance, take-off thrust, and the predicted ones: energy reserve, sea state at the destination and GNSS drift.
- **The two FCS failsafes.**
- **Objectives**, with the fallbacks of `reach_destination`: return to the last waypoint with a link, land in place, return to launch, land at a safe location.
- **Parameters** of the anticipator.

[`a1_catalogue.yaml`](a3sys_airship/config/models/a1_catalogue.yaml) holds twelve verified adaptations:

| Adaptation | Acts on | Trigger |
|---|---|---|
| `power_cycle_altimeter` | the AiG node of the altimeter | the altimeter is unavailable |
| `switch_height_estimator` | the autonomy stack: best usable height design | height estimation has failed |
| `reweight_detection_fusion` | the autonomy stack: RADAR + IR, re-weighted | detection is degraded or `detection_vs_stopping` is violated |
| `reduce_cruise_speed` | the mission: 70 % cruise speed | link or detection requirements are violated |
| `set_objective_return_to_last_link` | the mission objective | R3 is violated (the link has been lost too long) |
| `set_objective_land_in_place` | the mission objective | R3 is violated |
| `set_objective_return_to_launch` | the mission objective | energy reserve, GNSS drift or sea state is violated |
| `set_objective_land_at_safe_location` | the mission objective | energy reserve is violated |
| `request_replan_sheltered` | the mission: re-plan via sheltered water | sea state at the destination is violated |
| `recommend_abort_takeoff` | people (advice only) | take-off thrust is violated |
| `fms_failover` | the autonomy stack: FMS nodes moved to the secondary computer | the primary computer is unavailable |
| `power_cycle_primary` | the AiG node of the primary computer | the primary computer is unavailable |

Each entry also has a priority, preconditions, a number of attempts, a settle time and the value changes it declares (for example "safety PRESERVED, timeliness DECREASED"). Every decision record carries these value changes as its explanation.

### Deployment configurations

The same code runs in four deployment configurations, from the laptop to the craft. Each step allows A3Sys less:

| Setting | `a3sys_m` (laptop) | `a3sys_s` (SIL) | `a3sys_c_hil` (HIL bench) | `a3sys_c_a1` (A-1) |
|---|---|---|---|---|
| Ceiling | L5 | L5 | L5 | **L2** (set per campaign) |
| Highest adaptation mode | `DYNAMIC` | `DYNAMIC` | `DYNAMIC` | `STATIC` |
| Raise the level only at rest (`GROUND` or `LANDED`) | no | no | yes | yes |
| If the console is lost | level unchanged | level unchanged | lowered to L2 | lowered to L1 |
| Fault injection | yes | yes | yes | **never** |
| FMS command path, shadow stack | mocked | yes | yes | **disconnected** |
| Switchable AiG nodes | 6, including the primary computer | 6 | 5 sensor nodes | none |
| Configuration verifier | mock | none | none | none |

On A-1, A3Sys only observes and advises. The command path to the FMS is physically disconnected, and the FCS failsafes and the remote pilot in command keep their authority.

A3Sys checks every file under `config/` against `release_manifest.json` at start-up. It refuses to start if a file is missing or was changed.

### `a3sys_airship_interfaces`: the A-1 messages

| Interface | Content |
|---|---|
| `msg/FcsTelemetry` | FCS mode, link connected, RSSI, round-trip time, state of charge, active failsafe |
| `msg/PowerMonitor` | For each AiG node: powered, current, fuse OK. Bus voltage; battery state of charge, capacity and temperature |
| `msg/EnvironmentState` | Wave height now and forecast at the destination, wind, visibility, GNSS HDOP, satellites and RTK fix, tracked targets |
| `msg/CraftState` | Distances to the destination, from the launch point and to the last point with a link; speed, cruise speed, mass, available thrust |
| `srv/EstimatePowerDemand` | Request: phase, mass, speed, wind. Response: power, duration, energy and the model's assumptions |

The generic messages (mission state, stack configuration, host status, effector services) are in `lyrical_pkg/a3sys_interfaces`.

### `a3sys_airship_mockups`: A3Sys-M

[`sim.py`](a3sys_airship_mockups/a3sys_airship_mockups/sim.py) holds `MockupWorld`. It needs no ROS.

- **The craft.** A simple kinematic and energy model, with no flight dynamics. The craft cruises at 15 m/s along a 10 km route, starting at 2 km, with a 6 kWh battery at 90 %.
- **The rest of the system:**
  - sensor and stack diagnostics;
  - the AiG network;
  - an FCS with its two failsafes;
  - an active and a shadow autonomy stack;
  - the GCS link;
  - the environment products;
  - two companion computers that host the FMS nodes.
- **Effect servers.** The world plays the craft's services. Like the real ones, it refuses any request stamped below the level the service needs.

| Fault | Effect |
|---|---|
| `altimeter_loss`, `altimeter_transient` | The laser altimeter fails for good, or until its node is power-cycled |
| `lidar_loss`, `radar_loss`, `eo_camera_loss` | That sensor fails |
| `gnss_degradation` | HDOP 4.0, 5 satellites, no RTK fix |
| `fog`, `fog_dense` | Visibility 600 m, or 300 m with a shorter RADAR/IR range |
| `sea_state_rise` | Waves 0.35 m now and 0.9 m forecast at the destination |
| `thrust_shortfall` | One of the two pushers lost: available thrust drops to 240 N (take-off needs 301 N at 91.1 kg) |
| `pusher_degraded` | One pusher at about 30 % of its thrust: 310 N available (enough empty, not enough at 95 kg) |
| `link_degradation`, `link_loss`, `link_restore` | RSSI 15 % and RTT 350 ms; then no link; then a good link again |
| `battery_drain`, `battery_critical` | State of charge capped at 32 %, or at 16 % |
| `primary_computer_loss`, `primary_computer_transient` | The primary companion computer fails for good, or until it is power-cycled |

`clear:<fault>` removes an active fault, for example `clear:fog`: the component is healthy again, or the environment, the link or the thrust is back to its value at the start of the run. The battery faults and `link_restore` are one-off events with nothing to remove (the charge already lost stays lost); `link_restore` itself removes `link_degradation` and `link_loss`. A scenario can remove a fault at a given time with the same event name, and the removal is logged as ground truth like the injection.

In a scenario, an event can also be an action on the A3Sys side instead of a mock-up fault. For example, `a3sys:a3sys_internal` injects a fault into A3Sys itself, and `console_loss` simulates losing the console.

[`scenarios.py`](a3sys_airship_mockups/a3sys_airship_mockups/scenarios.py) defines 30 scripted scenarios: S1–S19, plus variants such as `S3c` (L4 with confirmation), `S3t` (the altimeter recovers after a power cycle) and `S17d` (`DYNAMIC` mode). Each scenario gives:

- the levels to run it at;
- its duration;
- timed events;
- the adaptations to pre-approve;
- a check function that lists any departure from the OpsCon text.

Run at every level listed, they make 67 runs. [`harness.py`](a3sys_airship_mockups/a3sys_airship_mockups/harness.py) connects `MockupWorld` to the generic harness of `a3sys_mockups`, so the scenarios run headless, without ROS.

[`mockup_node.py`](a3sys_airship_mockups/a3sys_airship_mockups/mockup_node.py) puts the same world on ROS 2:

- **Publishes:**
  - `/diagnostics`;
  - the A-1 inputs (`/a3sys/in/fcs_telemetry`, `/power`, `/environment`, `/craft_state`);
  - the generic inputs (`/a3sys/in/mission`, `/stack_configuration`, `/host_status`).
- **Serves the effectors:** `/stack/{active,shadow}/a3sys_reconfigure`, `/stack/{active,shadow}/a3sys_migrate`, `/aig/switch_load` and `/fms/command_path`.
- **Serves the test controls:** `/a3sys_m/select_scenario` and `/a3sys_m/inject_fault`.

## Build

The packages depend on the generic packages in `lyrical_pkg/`. The A3Sys image builds and tests everything:

```bash
cd lyrical_pkg
podman build -t a3sys:3.0.0-lyrical -f Containerfile .
podman run --rm a3sys:3.0.0-lyrical a3sys-test        # colcon test of every package + headless regressions
```

In your own ROS 2 Lyrical workspace, build them with colcon:

```bash
colcon build --packages-up-to a3sys_airship_mockups
source install/local_setup.bash
```

## Run A3Sys-M on a laptop

One launch file starts three nodes: the A3Sys core with the deployment `a3sys_m`, the mock-ups and the A3Sys Control Console.

```bash
podman run --rm -it a3sys:3.0.0-lyrical ros2 launch a3sys_airship_mockups a3sys_m.launch.py
```

| Argument | Default | Meaning |
|---|---|---|
| `scenario` | none | Start a scenario at once, e.g. `scenario:=S8`. Without it the craft cruises normally until you select a scenario or inject a fault |
| `seed` | `0` | Random seed of the mock-ups' noise |
| `console` | `true` | `console:=false` starts no console. Drive A3Sys from the command line instead |
| `log_dir` | `~/.ros/a3sys` | Where the decision log is written |

The launch sets `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, so no ROS traffic leaves the computer. In a container without a display, the console runs in text mode. For the graphical console on a Linux host, share the X display:

```bash
podman run --rm -it -e DISPLAY --net=host -v /tmp/.X11-unix:/tmp/.X11-unix \
    a3sys:3.0.0-lyrical ros2 launch a3sys_airship_mockups a3sys_m.launch.py
```

If the window fails with "Authorization required", run `xhost +local:` on the host first. On macOS, see "Running on macOS" in [`lyrical_pkg/README.md`](../../README.md).

### Try it: loss of the laser altimeter (S3)

1. Start the launch without a scenario. The console shows **L1 Monitoring**, the craft is in CRUISE, and every component is available.
2. In *Controls*, raise the level to **L5**, confirm the dialog and acknowledge the banner.
3. In *Scenarios*, inject `altimeter_loss`.
4. Watch *Situation*. `laser_altimeter` becomes unavailable, then `height_above_surface_estimation` fails, `hold_ige_altitude` fails, and `safety` is decreased.
5. Watch *Decisions*:
   - `power_cycle_altimeter` is executed first.
   - The altimeter does not recover. After the 4 s settle time, `switch_height_estimator` is executed and moves height estimation to `height_from_lidar`.
   - The decision records "safety DECREASED", because the LiDAR is a less accurate height sensor.
6. Press the red *LOWER TO L1* button to go back. Lowering the level never needs confirmation.

Repeat at lower levels to compare:

- **L1:** the decisions are only logged.
- **L2:** they are advised to people.
- **L3:** the estimator switch is applied only to the shadow stack. The power cycle needs L4, so it is only advised.
- **L4:** A3Sys acts after a person agrees. Either pre-approve `power_cycle_altimeter switch_height_estimator` in *Controls*, or confirm each pending decision in *Decisions*.

Other scenarios worth trying at L5:

- **`S8`:** link degradation, then link loss; see the choice between returning to the last waypoint with a link and landing in place.
- **`S12`:** battery drainage; see the return to launch.
- **`S5`:** fog; see detection fusion re-weighted.
- **`S18`:** primary companion computer lost; see the FMS nodes fail over to the secondary computer.

### Drive it from the command line

Everything the console does is a ROS 2 service call. Open a second shell in the same container with `podman exec -it <container> a3sys-entrypoint bash`, then:

```bash
ros2 service call /a3sys/set_level a3sys_interfaces/srv/SetLevel \
    "{target_level: 5, source: 0, confirmed: true, reason: test}"
ros2 service call /a3sys/pre_approve a3sys_interfaces/srv/PreApprove \
    "{adaptation_ids: [power_cycle_altimeter, switch_height_estimator]}"
ros2 service call /a3sys_m/select_scenario a3sys_interfaces/srv/SelectScenario "{scenario_id: S3, seed: 0}"
ros2 service call /a3sys_m/inject_fault a3sys_interfaces/srv/InjectFault "{fault_id: altimeter_loss}"
ros2 service call /a3sys_m/inject_fault a3sys_interfaces/srv/InjectFault "{fault_id: 'clear:altimeter_loss'}"
ros2 service call /a3sys/confirm a3sys_interfaces/srv/ConfirmAdaptation "{decision_id: <id>, approved: true}"
ros2 service call /a3sys/estimate_power_demand a3sys_airship_interfaces/srv/EstimatePowerDemand \
    "{phase: TAKEOFF, mass_kg: 91.1, speed_mps: 0.0, wind_speed_mps: 4.0}"
ros2 topic echo /a3sys/console/decisions --field adaptation_id
```

[`test_ros_integration.py`](a3sys_airship_mockups/test/test_ros_integration.py) launches A3Sys-M without the console and drives it through these interfaces. It is a good start for scripts of your own.

## Run the A3Sys Operator Console in a terminal

The A3Sys Operator Console runs the mock-ups and the A3Sys core in one process, in simulated time, without ROS. It is built with [Textual](https://textual.textualize.io/), like the console of the [tank example](../tank/README.md). Use it on a laptop to try A3Sys on A-1 and to walk through the scenarios. With the ROS 2 deployments, use the A3Sys Control Console (`a3sys_console`) instead.

It needs `pyyaml` and `textual` (`pip install pyyaml textual`; the A3Sys image does not install Textual). From the source tree, with no colcon build:

```bash
cd lyrical_pkg/applications/airship/a3sys_airship_mockups
python3 -m a3sys_airship_mockups.console                  # the craft cruises; inject faults yourself
python3 -m a3sys_airship_mockups.console --scenario S3    # load a scenario: world, mode, timed events
```

After a colcon build, run `ros2 run a3sys_airship_mockups a3sys_airship_console` with the same options.

| Option | Default | Meaning |
|---|---|---|
| `--scenario ID` | none | Load a scenario (S1–S19 and variants): its initial world, adaptation mode, pre-approvals and timed events. The events happen at their times counted from the start. The level is left to you |
| `--speed N` | `5` | Simulated seconds per second: 1, 2, 5, 10 or 20 |
| `--config NAME` | `a3sys_m` | Deployment configuration. A scenario that names its own keeps it |
| `--seed N` | `0` | Random seed of the mock-ups' noise |
| `--reasoner` | `python` | `pellet` or `hermit` check the self-model with an OWL reasoner at start-up (needs Java) |
| `--no-log` | | Do not write the JSONL decision log |

The screen has six parts:

- **Banner:** the authority level, in its colour, the ceiling, the adaptation mode, the deployment, the scenario, the simulated time and the speed. It turns black if A3Sys enters its FAULT state, and counts the decisions waiting for confirmation.
- **Craft:** phase, objective, FCS mode and failsafe, position on the route, speed, battery, link, sea state, visibility, detection range, GNSS and the active faults. Below them, the threats that the anticipator predicts, and the battery and speed over the last two minutes.
- **Components:** each sensor, FMS node and companion computer, with what the mock-ups know (OK, FAULT, UNPOWERED, HOST DOWN) next to what A3Sys infers from what it observes. Also the AiG node that powers it and the computer that hosts it.
- **A3Sys self-model:** the status of each function with the design in use (and the shadow stack's design when it differs), then the requirements, objectives and values.
- **Inject:** the faults of the mock-ups, and two faults of A3Sys itself (`a3sys:a3sys_internal`, `a3sys:stale_bus`). A red dot marks a mock-up fault that is active.
- **Decisions and events:** each decision of A3Sys with its state, level, trigger and value changes, merged in time order with what the world did with each request: reconfigurations, power cycles, commands, migrations and refusals.

| Key | Action |
|---|---|
| up, down, enter | Choose a fault in *Inject* and inject it (logged as ground truth) |
| `r` | Remove the chosen fault if it is active (`clear:<fault>`, also logged as ground truth) |
| `+` `-` | Raise the level (a confirmed request from the console) or lower it. `0` lowers it to L1 |
| `m` | Switch the adaptation mode between STATIC and DYNAMIC (DYNAMIC only up to the deployment's highest mode) |
| `a` | Pre-approve adaptations for L4: the scenario's list, or else every pre-approvable one |
| `y` `x` | Confirm or reject the oldest decision waiting for confirmation (L4) |
| space, `f`, `q` | Pause, change the speed, quit |

To repeat the S3 walk-through above: start without a scenario, press `+` four times to reach L5, and inject `altimeter_loss`. At L4, press `y` for each pending decision, or `a` first. Try `--scenario S8` at L5 for the link loss, and `--scenario S18` for the companion-computer failover.

## Run the scenarios headless

The regression runs every scenario at every level listed for it (67 runs) and prints PASS or FAIL for each:

```bash
ros2 run a3sys_airship_mockups a3sys_airship_ci --reasoner pellet --report report.json
```

| Option | Meaning |
|---|---|
| `--only S3,S8` | Run only these scenarios |
| `--seed N` | Change the mock-ups' noise; the outcomes must not change |
| `--reasoner pellet` | Check the self-model and catalogue with an OWL reasoner at start-up (`python` skips the check; `pellet` and `hermit` need Java) |
| `--config NAME` | Run with another deployment configuration. Scenarios that name their own configuration (`S17hil` uses `a3sys_c_hil`) keep it |
| `--report FILE` | Write a JSON report |

The regression and the unit tests are plain Python and also run without ROS, for example natively on macOS. From `lyrical_pkg`, with a virtual environment holding `pyyaml`, `pytest` and `owlready2==0.51`:

```bash
APP=applications/airship
(cd $APP/a3sys_airship && ../../../.venv/bin/python -m pytest -q test)
(cd $APP/a3sys_airship_mockups && ../../../.venv/bin/python -m pytest -q test)
PYTHONPATH=a3sys:a3sys_mockups:$APP/a3sys_airship:$APP/a3sys_airship_mockups \
    .venv/bin/python -m a3sys_airship_mockups.ci
```

The tests skip what they cannot run:

- the ROS 2 integration test needs ROS;
- the OWL reasoner tests need Java;
- the SysML sync tests need `model/`, which is not in the container.

## Run on the SIL, the HIL bench and A-1

On these deployments, A3Sys gets its inputs from the real systems instead of the mock-ups. Each launch file starts the A3Sys core and the FCS bridge. The console runs on the ground station.

```bash
ros2 launch a3sys_airship a3sys_s.launch.py                            # A3Sys-S, over the SIL
ros2 launch a3sys_airship a3sys_c.launch.py deployment:=a3sys_c_hil    # A3Sys-C, HIL/ironbird bench
ros2 launch a3sys_airship a3sys_c.launch.py deployment:=a3sys_c_a1     # A3Sys-C, on A-1 (ceiling L2)
ros2 launch a3sys_console console.launch.py                           # on the ground station
```

The SIL itself is started by its own launch files: the A3Sys SIL simulator in [`simulator/`](../../../simulator/README.md) runs ArduPlane SITL with a WIG model in Gazebo or JSBSim (A3Sys-S does not use the D5.3 X-Plane digital twin; see OpsCon v3.1 §5.4). With MAVROS connected to it, the FCS bridge fills `/a3sys/in/fcs_telemetry`.

**Hybrid A3Sys-S runs, without ROS.** `a3sys_airship_mockups.sil` runs the scenarios developed in detail on A3Sys-S (S8, S12, S17, S17f, S17b) in closed loop with ArduPlane SITL. SITL provides the flight controller, the position of the craft, the failsafes and the health of the FCS sensors. The mockups provide the rest of the FMS. A3Sys runs in the same process, talks MAVLink directly with `pymavlink`, and uses the SITL clock. It needs neither MAVROS nor the FCS bridge. See [Run the A3Sys-S scenarios](../../../simulator/README.md#run-the-a3sys-s-scenarios) and D7.2 Appendix B. `python -m a3sys_airship_mockups.sil --list` lists the scenarios.

The FCS bridge provides only the FCS telemetry. The rest of the craft's software must provide everything the mock-ups provide:

| Interface | Type | Provided by |
|---|---|---|
| `/a3sys/in/fcs_telemetry` | `FcsTelemetry` | the FCS bridge (this package) |
| `/a3sys/in/power` | `PowerMonitor` | the AiG power monitor and the BMS |
| `/a3sys/in/environment` | `EnvironmentState` | the environment and situational-awareness products |
| `/a3sys/in/craft_state` | `CraftState` | the FMS / guidance |
| `/a3sys/in/mission`, `/a3sys/in/stack_configuration`, `/a3sys/in/host_status` | generic `a3sys_interfaces` messages | the FMS and the companion computers |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | the sensor drivers and FMS nodes, one status per component, named as in the self-model |
| `/stack/{active,shadow}/a3sys_reconfigure`, `/stack/{active,shadow}/a3sys_migrate`, `/aig/switch_load`, `/fms/command_path` | generic effector services | the autonomy stack, the AiG network and the FMS. Each must refuse a request stamped below the level it needs |

No package in this repository provides these inputs and services on the SIL yet; only the mock-ups do. On `a3sys_c_a1`, A3Sys only observes and advises, so it calls none of the effector services.

## Logs and replay

Every run writes a JSONL log of every cycle and decision to `log_dir`. Replay a log at L0 to check that A3Sys makes the same decisions again:

```bash
ros2 run a3sys a3sys_replay ~/.ros/a3sys/a3sys_<stamp>.jsonl --config-package a3sys_airship --deployment a3sys_m
```

## Changing the application

- **Self-model or catalogue.** Do not edit `config/models/*.yaml`: these files are generated. Edit [`model/airship/A3SysAirShip.sysml`](../../../model/airship/A3SysAirShip.sysml), then regenerate them and the release manifest (from `lyrical_pkg`):

  ```bash
  python3 tools/sysml2yaml.py
  PYTHONPATH=a3sys python3 -m a3sys.release_tool applications/airship/a3sys_airship/config --write --release 3.0.0
  ```

  `test_model_sync.py` fails if the YAML files no longer match the SysML model. To bring a change made in the YAML back into the SysML, use `tools/yaml2sysml.py`. It only recommends changes unless you pass `--apply`.
- **A deployment configuration.** After a deliberate change, regenerate the release manifest as above. Otherwise A3Sys refuses to start with "configuration item altered".
- **Evaluation.** The anticipator, power model and trajectory validator are in `evaluation.py`. Their numeric values are parameters of the self-model, so most changes belong in the SysML model, not in the code.
- **A new scenario.** Add an entry to `SCENARIOS` in `scenarios.py`. Give it an id, a title, the levels, the duration, the timed events, the adaptations to pre-approve and a check function. If it needs a new fault, add the fault to `FAULTS` and `MockupWorld.inject()` in `sim.py`.
- **The self-model as an OWL file**, for Protégé or SPARQL queries:

  ```bash
  python3 tools/selfmodel2owl.py --config-package a3sys_airship --all --check pellet --output-dir owl/
  ```

## See also

- [A3Sys 10 — The A3SysAirShip Model](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_10_AirShip_Model.md): the self-model and catalogue, element by element, and how each scenario uses them.
- [A3Sys OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md): the scenarios S1–S19, the authority levels and the deployments.
- [A3Sys 09 — Applying A3Sys](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_09_Applying_A3Sys.md): how to write an application of A3Sys.
- [`lyrical_pkg/README.md`](../../README.md): all packages, the application interface, build, test, and running on macOS.
- [`model/airship/`](../../../model/airship/): the SysML v2 model of the application.
- [`../myrobot/`](../myrobot/README.md): the MyRobot example, a smaller application with the same structure.
