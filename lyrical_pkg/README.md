# A3Sys v3 — ROS 2 Lyrical Luth implementation

**ASLab – Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)**
AIRSHIP project (Horizon Europe GA 101096487), tasks T7.2 and T7.3.

This folder holds the ROS 2 Lyrical Luth implementation of the AIRSHIP Awareness, Anticipation and Adaptation System (A3Sys). It is built and tested in a Podman container based on Ubuntu 26.04 (amd64 or arm64, so on Apple silicon it runs without emulation). It is a port of release 3.0.0 from ROS 2 Humble ([aslab/airship_a3sys](https://github.com/aslab/airship_a3sys), `humble_pkg/`); see [Changes from the Humble version](#changes-from-the-humble-version).

**Baseline:** [A3Sys OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md) and the [SysML v2 model](../model/) v3 (tag `a3sys-v3-baseline`). Each source file names the OpsCon clauses and SysML elements it implements. Release 3.0.0; the v2 implementation is at tag `a3sys-v2-baseline`.

## Packages

The packages are split into **generic A3Sys packages**, which know nothing about the supervised system, and **application packages** under `applications/<application>/`, which hold everything specific to one system: how it is observed, how its states are evaluated, how reconfiguration actions reach it, its messages, its configurations and its mockups. The A-1 airship of AIRSHIP is the first application (`applications/airship/`). MyRobot (`applications/myrobot/`) is a deliberately small second application, a Nav2 mobile robot after the running example of the SysSelf article, used as the worked example of A3Sys 09.

```
lyrical_pkg/
├── a3sys/                    generic core library, ROS 2 nodes, tools
├── a3sys_console/            A3Sys Control Console
├── a3sys_interfaces/         generic messages and services
├── a3sys_mockups/            generic headless harness (World protocol, scenario runner, CI)
└── applications/
    └── airship/              A-1 application
        ├── a3sys_airship/             application plugin, ROS adapter, FCS bridge, configs, launch
        ├── a3sys_airship_interfaces/  A-1 messages (FCS, power, environment, craft state)
        └── a3sys_airship_mockups/     A3Sys-M of A-1: simulation, scenarios S1–S19, launch
    └── myrobot/              MyRobot example (SysSelf mobile robot)
        ├── a3sys_myrobot/             application plugin, ROS adapter, configs, launch
        └── a3sys_myrobot_mockups/     robot mockup, scenarios R1–R4, launch
```

MyRobot shows the minimum an application needs: it reads standard ROS messages (`sensor_msgs/LaserScan`, `sensor_msgs/BatteryState`, `/diagnostics`), so it has no interfaces package.

| Package | Build type | Content | SysML counterpart |
|---|---|---|---|
| `a3sys_interfaces` | ament_cmake | 13 messages and 13 services: authority bus (level, adaptation mode, highest mode, fault injection), level and mode change, situation, decisions (with label and mode), advisories, the GCS summary, mission state, stack configuration, host status of the companion computers, effect-point services (reconfigure, migrate nodes, switch load, command path) and the S15 trajectory service | `A3SysArchitecture::Interfaces` |
| `a3sys` | ament_python | The ROS-independent core library (`a3sys.core`, DP-01) with the application interface (`a3sys.core.application`), the configuration generator, hard-constraint check, configuration verifier and run-time ontology (`a3sys.core.dynamic`), the ROS 2 nodes (`a3sys.ros`) with the ROS adapter interface (`a3sys.ros.application`), the release and replay tools. No configuration of its own: tests use a neutral demo system in `test/fixtures` | `A3SysArchitecture::Core`, `::Application`, `A3SysBehavior` |
| `a3sys_mockups` | ament_python | Generic headless harness: the `World` protocol a mockup world implements, `Scenario` (with its level, mode, configuration and overrides), the simulated clock, the scenario runner, the CI driver, and the mock configuration generator and verifier (`a3sys_mockups.dynamic`) | `A3SysArchitecture::Mockups` |
| `a3sys_console` | ament_python | A3Sys Control Console, an independent Tk GUI. It shows a permanent banner with the level, adaptation mode, ceiling, highest mode, deployment and a "fault injection enabled" indicator; every level or mode change must be acknowledged. Tabs: Situation, Subsystems (companion computers and their nodes, FCS failsafes; CN-06), Configurations (design in use per function with its label, alternatives with value, hard constraints and verdict; CN-07), Decisions (L4 confirm/reject), Controls (raise, lower, adaptation mode, pre-approve, replay, readiness), Advisories and, where fault injection is enabled, Scenarios (CN-08). Application hints (scenario and fault names) come as launch parameters | `A3SysArchitecture::Console` |
| `a3sys_airship` | ament_python | A-1 application: `AirShipApplication` (observation of FCS telemetry, power monitor and craft state; evaluation: derived metrics, predicates, energy anticipation, anticipation of the ArduPilot failsafes with time to failsafe, the hard-constraint inputs of dynamic assemblies, trajectory validation, readiness, power-demand estimation), `AirShipRosAdapter` (A-1 input topics and `/a3sys/estimate_power_demand`), the FCS bridge, the A-1 self-model and catalogue, the four deployment configurations with their release manifest, and the A3Sys-S/C launch files | `A3SysAirShip` |
| `a3sys_airship_interfaces` | ament_cmake | 4 messages and 1 service of A-1: `FcsTelemetry`, `PowerMonitor`, `EnvironmentState`, `CraftState`, `EstimatePowerDemand` (S16) | `A3SysAirShip` |
| `a3sys_airship_mockups` | ament_python | A3Sys-M of A-1: mockups of the craft, sensors (including those inside the FCS), AiG, battery, FCS with its failsafes, the primary and secondary companion computers, active and shadow stacks, GCS and environment; scenarios S1–S19; fault injection logged as ground truth; the headless regression; the A3Sys Operator Console (`a3sys_airship_console`), a Textual terminal console that runs the mockups and the A3Sys core in one process without ROS | `A3SysArchitecture::Mockups`, `A3SysScenarios`, `A3SysAirShipSystem` |
| `a3sys_myrobot` | ament_python | MyRobot example: `MyRobotApplication` (a LiDAR scan of zeros makes the LiDAR unavailable; battery range against the goal and the safe waypoint), `MyRobotRosAdapter`, configuration items (`myrobot_m`, `myrobot_soi`), launch `myrobot` | `A3SysMyRobot`, `A3SysMyRobotApplication` |
| `a3sys_myrobot_mockups` | ament_python | Robot mockup, scenarios R1–R4 after the SysSelf article (LiDAR lost → camera + `pointcloud_to_laserscan`; operator link lost → safe waypoint; battery shortfall), headless regression `a3sys_myrobot_ci`, launch `myrobot_m`; the operation console (`a3sys_myrobot_console`), a Textual terminal console that runs the mockup and the A3Sys core in one process without ROS | `A3SysMyRobot` |

### Application interface

A deployment configuration names its application; the generic core loads it at start-up:

```yaml
application: a3sys_airship.application:AirShipApplication     # a3sys.core.application.Application
ros_adapter: a3sys_airship.ros_adapter:AirShipRosAdapter       # a3sys.ros.application.RosApplicationAdapter
effectors:                                                     # service names of the effect points
  reconfigure_active: /stack/active/a3sys_reconfigure
  reconfigure_shadow: /stack/shadow/a3sys_reconfigure
  migrate_active: /stack/active/a3sys_migrate                  # node migration (C-22), v3
  migrate_shadow: /stack/shadow/a3sys_migrate
  switch_load: /aig/switch_load
  command_path: /fms/command_path
```

| Hook | Generic side | Application side |
|---|---|---|
| Observation | `/diagnostics`, `/a3sys/in/mission`, `/a3sys/in/stack_configuration`, `/a3sys/in/host_status`; the self-model `Observers` | Application inputs (`create_inputs`) written through the observers |
| Evaluation | Situation inference, requirement checking, adaptation selection, generation and checking of dynamic assemblies | `evaluate` (derived metrics, predicates, anticipations), `hard_constraint_inputs`, `validate_trajectory`, `readiness`, `key_metrics`, extra services (`create_services`) |
| Reconfiguration | Effect points with their level checks (AU-07) | Effector service names (`effectors`), or own transports (`transports`, `effector_entities`) |

Without `application` the core runs the generic `Application`, which observes only the generic inputs. Chapter A3Sys 09 explains how to write a new application.

### Authority levels and enforcement

`a3sys.core.authority.AuthorityManager` holds the level and the ceiling and applies these rules:

- **Raise:** only from the console, only when confirmed, and only up to the ceiling (P-1, P-9). In A3Sys-C a raise is also allowed only on the ground (P-6).
- **Lower:** anyone may lower the level, but never below L1.
- **Interface order:** interfaces are activated before a raise is announced, and deactivated before a lower is announced (AU-06).
- **Automatic lowering:** an enforcement violation lowers the level to L1. A fault switches off every effector until restart (P-4). Loss of the console lowers the level to the configured console-loss level.

Every effect point checks the level itself, immediately before acting. Each one runs as its own ROS node with its own view of `/a3sys/authority` (5.3.1 item 4):

| Effect point | Required level |
|---|---|
| Logger | L0 |
| Console gateway | L1 |
| Advisory reporter | L2 |
| GCS bridge | L2. It drops messages stamped above the level. |
| Reconfiguration executor | Shadow stack L3; active stack L4 when confirmed, L5 automatic. Includes node start, stop and migration between companion computers |
| Hardware reconfigurator | Non-flight-critical AiG nodes only: L4 confirmed, L5 automatic |
| Objective/mission client | L5 |

If a view is stale or unknown, the effect point counts the level as L1 and the mode as STATIC. In a replay it counts the level as L0. Each effect point also checks the label of the configuration it applies (AU-14, Table 10).

### Configuration labels and adaptation modes (v3)

OpsCon v3.0 replaces the closed catalogue by two labels and two modes (P-3, P-11):

- **VERIFIED** configurations are the release-time catalogue: verified before the release and integrity-checked at start-up. The catalogue loader refuses any other label; only VERIFIED adaptations can be pre-approved.
- **NOT-VERIFIED** configurations are dynamic assemblies built at run time by the configuration generator from the self-model (`SELF_MODEL_REASONING`: substitute a missing component by an available one that realizes the same function, never a flight-critical one outside the FCS). They are kept in the run-time ontology, saved with the run, never in the release.
- **STATIC** mode uses VERIFIED configurations only. **DYNAMIC** mode also lets the metacontroller generate assemblies when no VERIFIED alternative is effective. DYNAMIC is selected only from the console, confirmed, within the highest mode of the deployment; STATIC can be requested by anyone; a fault or a stale view falls to STATIC and withdraws pending NOT-VERIFIED proposals.

Each assembly goes through generate → hard constraints → verifier. The six hard constraints (within the level and ceiling, no FCS change, FCS operable, human authority kept, COLREG and awareness kept, dependencies complete) must all hold; a missing input counts as violated. The optional verifier returns PASSED, FAILED or INCONCLUSIVE within its time budget; a time-out is INCONCLUSIVE and FAILED assemblies are discarded. The verdict never turns a label into VERIFIED.

What a NOT-VERIFIED configuration may do depends on the level (Table 10):

| Level | NOT-VERIFIED configuration |
|---|---|
| L0–L2 | Advice only (marked `[NOT-VERIFIED]`) |
| L3 | Shadow stack only |
| L4 | Active stack after case-by-case confirmation; never pre-approved |
| L5 | Automatic, on A3Sys-M and A3Sys-S only; advised elsewhere |

The generator and verifier are set per deployment:

```yaml
max_mode: DYNAMIC
configuration_generator: {method: SELF_MODEL_REASONING, time_budget_s: 0.5, max_candidates: 5}
configuration_verifier: {method: MOCK, plugin: a3sys_mockups.dynamic:MockConfigurationVerifier}
```

`CONSTRAINT_SOLVING`, `SEARCH_BASED` and real verifiers (`FORMAL_VERIFICATION`, `BEHAVIOUR_EXECUTION`, `DIGITAL_TWIN`) need a `plugin` (future work, C-24, TBD-24).

### Deployments

Deployment configurations belong to the application package (A-1: `applications/airship/a3sys_airship/config`). The core and the replay tool find them through the parameters `config_package` (installed share directory) or `config_root`. All configurations are integrity-checked at start-up against the package's `config/release_manifest.json` (AU-02). If a configuration is missing or altered, A3Sys refuses to start.

| Configuration | Deployment | Ceiling | Console loss | Highest mode | Fault injection | Verifier | Notes |
|---|---|---|---|---|---|---|---|
| `a3sys_m` | A3Sys-M | L5 | unchanged | DYNAMIC | yes | MOCK | Laptop only, no network (`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`); two FMS hosts, FMS failover |
| `a3sys_s` | A3Sys-S | L5 | unchanged | DYNAMIC | yes | NONE | Gazebo/SITL simulation; the FCS bridge for ArduPilot/MAVROS is optional; FMS failover |
| `a3sys_c_hil` | A3Sys-C (HIL) | L5 | L2 | DYNAMIC | yes | NONE | Raise only on the ground; NOT-VERIFIED at L5 only advised (Table 10) |
| `a3sys_c_a1` | A3Sys-C on A-1 | L2 | L1 | STATIC | no (CO-12) | NONE | FMS command path disconnected, no shadow stack, no switchable nodes |

Highest mode and fault injection follow Table 9. The loader refuses fault injection on `DEPLOY_SOI`.

After a deliberate change to a configuration item, regenerate the manifest:

```bash
ros2 run a3sys a3sys_release <config_root> --write
```

## Build and test with Podman

```bash
cd lyrical_pkg
podman build -t a3sys:3.0.0-lyrical -f Containerfile .
podman run --rm a3sys:3.0.0-lyrical a3sys-test
```

`a3sys-test` runs these steps:

1. **`colcon test`** of the nine packages:
   - authority rules, on the neutral demo system of `a3sys/test/fixtures`;
   - the application interface (loading, generic application, demo application);
   - the generic harness on a minimal demo world;
   - every effect point at every level (VV-02);
   - configuration tampering;
   - the self-model and catalogue (S11);
   - configuration labels, adaptation modes, Table 10, the generator, the hard constraints and the verifier time-out (v3);
   - the OWL consistency check with Pellet and HermiT;
   - the A-1 application: observation, evaluation, FCS failsafe anticipation, Table 9, trajectory-validation, power-estimation and readiness;
   - the console logic;
   - the scenario matrix;
   - deterministic L0 replay (S10), including runs with dynamic assemblies (recorded generator and verifier);
   - a ROS 2 integration test of the launched A3Sys-M.
2. **Headless regressions** — `a3sys_airship_ci --reasoner pellet` runs every A-1 scenario at every applicable level (67 runs, including S17, S18 and S19); `a3sys_myrobot_ci --reasoner pellet` runs the MyRobot scenarios (14 runs).
3. **Release manifests** — verifies the manifest of every deployment configuration of both applications.
4. **Licence audit** — `tools/licence_audit.py` checks that every package and dependency is open source (CO-08, VV-08).

**Licences.** The A3Sys packages are BSD-3-Clause. Their dependencies are Apache-2.0, MIT, PSF-2.0, LGPL-3.0 (Owlready2, HermiT), GPL-2.0 with classpath exception (the Java runtime) and **AGPL-3.0 (Pellet)**. Pellet 2.3.1 is dual-licensed by Clark & Parsia, AGPL-3.0 or commercial; see `owlready2/pellet/LICENSE.txt`. A3Sys runs Pellet unmodified as a separate Java process through Owlready2. It neither links to Pellet nor modifies it, so the A3Sys code keeps its BSD-3-Clause licence. Two obligations remain. First, distributing the container image distributes Pellet, so the image must come with Pellet's licence and its source must be available. Second, a modified Pellet offered to users over a network would bring in AGPL's network clause. HermiT (LGPL-3.0) can replace Pellet (`reasoner: hermit`) where AGPL is not acceptable. This is our reading, not legal advice: confirm it with the UPM technology-transfer office before any distribution outside AIRSHIP. The audit checks the licence table in the script against the declared dependencies. It does not inspect installed files, and it treats the libraries bundled with Pellet (Jena, Xerces, OWL API and others, all open source) as part of Pellet.

The image is based on `docker.io/library/ros:lyrical-ros-base` (Ubuntu 26.04, Python 3.14). It adds Python 3 Tk, PyYAML, pytest, OpenJDK 25 (headless, Ubuntu's `default-jre-headless`), Owlready2 0.51 (pinned; see [Owlready2 version](#owlready2-version-pinned-to-051)), which ships the Pellet and HermiT reasoners, and the rqt tools. Nothing is downloaded at run time. Build with `--build-arg WITH_RQT=0` to leave out rqt.

## Run

### A3Sys-M on a laptop (S14)

```bash
podman run --rm -it a3sys:3.0.0-lyrical ros2 launch a3sys_airship_mockups a3sys_m.launch.py scenario:=S8
```

The launch starts the core, the effect-point nodes, the mockups and the console. Without a display, the console runs headless: it prints the banner and the events. To use the Tk GUI on a Linux host, share the X display with the container:

```bash
podman run --rm -it -e DISPLAY --net=host -v /tmp/.X11-unix:/tmp/.X11-unix \
    a3sys:3.0.0-lyrical ros2 launch a3sys_airship_mockups a3sys_m.launch.py
```

To raise the level from another shell in the same container, use console source 0 with confirmation:

```bash
ros2 service call /a3sys/set_level a3sys_interfaces/srv/SetLevel \
    "{target_level: 4, source: 0, confirmed: true, reason: test}"
```

To select a scenario or inject a fault in A3Sys-M:

```bash
ros2 service call /a3sys_m/select_scenario a3sys_interfaces/srv/SelectScenario "{scenario_id: S3, seed: 0}"
ros2 service call /a3sys_m/inject_fault a3sys_interfaces/srv/InjectFault "{fault_id: altimeter_loss}"
```

To run the headless regression without ROS:

```bash
ros2 run a3sys_airship_mockups a3sys_airship_ci --reasoner pellet --report report.json
```

### MyRobot example on mockups

```bash
podman run --rm -it a3sys:3.0.0-lyrical ros2 launch a3sys_myrobot_mockups myrobot_m.launch.py scenario:=R2
ros2 run a3sys_myrobot_mockups a3sys_myrobot_ci --report report.json      # headless, 14 runs
```

### A3Sys-S and A3Sys-C

```bash
ros2 launch a3sys_airship a3sys_s.launch.py                           # with Gazebo/SITL and the autonomy stack
ros2 launch a3sys_airship a3sys_c.launch.py deployment:=a3sys_c_hil   # HIL bench
ros2 launch a3sys_airship a3sys_c.launch.py deployment:=a3sys_c_a1    # A-1 (ceiling L2)
ros2 launch a3sys a3sys_core.launch.py config_package:=<app_pkg> deployment:=<name>   # any application
ros2 launch a3sys_console console.launch.py                    # console on its own computer
```

In A3Sys-S and A3Sys-C, A3Sys reads `/diagnostics` and `/a3sys/in/*`. `a3sys_fcs_bridge` (package `a3sys_airship`) converts ArduPilot/MAVROS telemetry when those message packages are installed. The stack services `/stack/{shadow,active}/a3sys_reconfigure`, `/aig/switch_load` and `/fms/command_path` are provided by the AIRSHIP systems.

### L0 replay (S10)

```bash
ros2 run a3sys a3sys_replay ~/.ros/a3sys/a3sys_<stamp>.jsonl --config-package a3sys_airship --deployment a3sys_m
```

The replay loads the same release and self-model and reports the cycles, the decisions reproduced and the decisions that differ. You can also start a replay from the console's Controls tab (`/a3sys/start_replay`).

## Running on macOS

### Full system in Podman (recommended)

On macOS, Podman runs the containers in a Linux virtual machine. Create and start it once:

```bash
brew install podman
podman machine init
podman machine start
```

After that, the build, test and run commands above work unchanged. The console runs in text mode, because the container has no display. All ROS 2 traffic stays inside the container: to call services, open a second shell in the running container with `podman exec -it <container> a3sys-entrypoint bash`.

### Tk console through XQuartz (not yet verified)

To see the graphical console, the container must reach the XQuartz X server on the Mac over TCP. The Linux command above (`-v /tmp/.X11-unix`, `--net=host`) does not work on macOS.

```bash
brew install --cask xquartz
defaults write org.xquartz.X11 nolisten_tcp -bool false
# log out and back in (or restart XQuartz), then in an XQuartz terminal:
xhost + 127.0.0.1
podman run --rm -it -e DISPLAY=host.containers.internal:0 \
    a3sys:3.0.0-lyrical ros2 launch a3sys_airship_mockups a3sys_m.launch.py
```

### Natively, without ROS

The core library, the harness and the A-1 application and mockups are plain Python (3.10 or later; the container uses 3.14), so the tests and the headless scenario regression run directly on macOS. Run these commands from `lyrical_pkg`:

```bash
python3 -m venv .venv
.venv/bin/pip install pyyaml pytest owlready2==0.51      # pinned: see below
PY=$PWD/.venv/bin/python APP=applications/airship
for p in a3sys a3sys_mockups a3sys_console $APP/a3sys_airship $APP/a3sys_airship_mockups \
         applications/myrobot/a3sys_myrobot applications/myrobot/a3sys_myrobot_mockups; do
    (cd $p && $PY -m pytest -q test)          # each test/conftest.py sets its own paths
done
PYTHONPATH=a3sys:a3sys_mockups:$APP/a3sys_airship:$APP/a3sys_airship_mockups \
    .venv/bin/python -m a3sys_airship_mockups.ci                                  # 67 scenario runs
ROBOT=applications/myrobot
PYTHONPATH=a3sys:a3sys_mockups:$ROBOT/a3sys_myrobot:$ROBOT/a3sys_myrobot_mockups \
    .venv/bin/python -m a3sys_myrobot_mockups.ci                                  # 14 scenario runs
```

The A3Sys Operator Console of A-1 also runs natively: it needs no ROS and no display server, only a terminal and Textual. Its source-tree fallback finds the other packages, so no `PYTHONPATH` is needed. Use a terminal of about 170 x 48 characters:

```bash
.venv/bin/pip install textual
cd $APP/a3sys_airship_mockups
../../../.venv/bin/python -m a3sys_airship_mockups.console --scenario S8
```

See "Run the A3Sys Operator Console in a terminal" in the [A-1 README](applications/airship/README.md) for the screen and the keys.

MyRobot has an operation console of the same kind (see "Run the operation console in a terminal" in the [MyRobot README](applications/myrobot/README.md)):

```bash
cd lyrical_pkg      # from the checkout's top folder
(cd applications/myrobot/a3sys_myrobot_mockups && ../../../.venv/bin/python -m a3sys_myrobot_mockups.console --scenario R2)
```

The ROS 2 integration test is always skipped natively, because it needs ROS. The three OWL reasoner tests are skipped unless Java is on the `PATH`. Homebrew's OpenJDK is not on the `PATH` by default:

```bash
brew install openjdk
export PATH="$(brew --prefix openjdk)/bin:$PATH"        # add to ~/.zshrc to keep it
java -version
PYTHONPATH=a3sys:a3sys_mockups:$APP/a3sys_airship:$APP/a3sys_airship_mockups \
    .venv/bin/python -m a3sys_airship_mockups.ci --reasoner pellet
```

Do not install ROS 2 Lyrical natively on macOS. macOS is only a Tier 3 platform for Lyrical and must be built from source, and ROS 2 traffic between macOS and the Podman virtual machine is unreliable. Keep the ROS 2 nodes in the container.

#### Owlready2 version: pinned to 0.51

Install exactly `owlready2==0.51`, as the container does. It is the release that matches Ubuntu 26.04: it is the first one tested with Python 3.14 (support came in 0.50), and its rebuilt Jena library for Pellet needs Java 25 or later, which is Ubuntu 26.04's default Java. On an older Java, Pellet cannot run, and A3Sys then enters Fault at start-up, because a requested OWL check that cannot run is treated as a start-up failure (P-4, SA-03). On macOS, install a JDK 25 or later (`brew install openjdk` gives a current one).

The Humble version pinned Owlready2 0.47 because Ubuntu 22.04 has Java 11. Moving to 0.51 also brings the two security updates of the libraries bundled with Pellet that 0.47 lacked (the Jena fix for CVE-2021-39239 in 0.50 and an updated Xerces XML parser in 0.51). The rest of what changed after 0.47 (SPARQL, PyMedTermino2, JSON data types, RDF 1.2, faster loading) is not used by A3Sys. The full A3Sys-M regression (67 A-1 and 14 MyRobot runs with Pellet) passes with 0.51 on Java 25.

## Changes from the Humble version

The A3Sys code, configuration items, self-models and scenarios are those of release 3.0.0; the configuration items are byte-identical, so the release manifests are unchanged. Only the platform changed:

| Area | Humble (`humble_pkg/`) | Lyrical (`lyrical_pkg/`) |
|---|---|---|
| Base image | `ros:humble-ros-base`, Ubuntu 22.04, Python 3.10 | `ros:lyrical-ros-base`, Ubuntu 26.04, Python 3.14, amd64 and arm64 |
| Java, Owlready2 | OpenJDK 11, Owlready2 0.47 | OpenJDK 25, Owlready2 0.51 |
| Python packages | `pip install` into the system Python | Ubuntu 26.04's Python is externally managed (PEP 668): the image sets `PIP_BREAK_SYSTEM_PACKAGES=1`; natively, use a venv |
| A3Sys-M network isolation | `ROS_LOCALHOST_ONLY=1` | `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` (`ROS_LOCALHOST_ONLY` is no longer read by Lyrical) |
| `setup.py` test dependency | `tests_require=['pytest']` | `extras_require={'test': ['pytest']}`: colcon in Lyrical runs pytest only when it finds it there |
| Optional test modules | module-level `pytest.importorskip` | a `skipif` mark: Lyrical's `launch_testing` pytest plugin imports every test module during collection, and a module-level skip there stopped the collection of the whole test folder, so most mockup tests silently did not run |
| Entry point | `/opt/ros/humble/setup.bash` | `/opt/ros/$ROS_DISTRO/setup.bash` |

Results on Lyrical (image built for amd64, 16 Dec 2026): `colcon test` 389 tests, 0 failures, 30 skipped (Textual, pymavlink and the SysML model are not in the image); A3Sys-M regressions 67/67 (A-1) and 14/14 (MyRobot) with Pellet; release manifests and licence audit OK. With Textual and pymavlink added, the console and A3Sys-S runner tests also pass (A-1 mockups 103, MyRobot mockups 36, tank 76 passed).

## Self-model configuration items are generated

`applications/airship/a3sys_airship/config/models/a1_application_model.yaml` and `a1_catalogue.yaml` are generated from the SysML `A3SysAirShip::A1ApplicationModel` (`../model/airship/A3SysAirShip.sysml`) by `tools/sysml2yaml.py` (SA-02). Edit the SysML, then regenerate the YAML and refresh the release manifest:

```bash
python3 tools/sysml2yaml.py                                     # from lyrical_pkg
PYTHONPATH=a3sys python3 -m a3sys.release_tool applications/airship/a3sys_airship/config --write --release 3.0.0
```

The MyRobot items are generated in the same way from `A3SysMyRobot::MyRobotApplicationModel` (`../model/myrobot/A3SysMyRobot.sysml`, with `--model`, `--definition MyRobotApplicationModel` and `--output-dir applications/myrobot/a3sys_myrobot/config/models`). `applications/airship/a3sys_airship/test/test_model_sync.py` (and its MyRobot counterpart) fails if the committed YAML differs in content from the SysML. It is skipped in the container, which does not contain `../model/`. The generator's built-in parser reads only the restricted SysML subset that application models use. See `../model/README.md`, A3Sys 08 §5.6 and the reference part of A3Sys 09, which also covers the Syside Automator alternative.

To bring a change made in YAML back into the SysML, use `tools/yaml2sysml.py`. It recommends the SysML changes and writes nothing unless `--apply` is given, which is honoured only for a SysML file in canonical layout. Both tools are documented in `../doc/A3Sys_09_Applying_A3Sys.md`.

### OWL export of a self-model

At start-up A3Sys builds an OWL 2 ontology from the self-model and catalogue of its deployment configuration and checks it with Pellet or HermiT (`a3sys.core.owl`). The ontology exists only in memory. To get it as a file, for Protégé, SPARQL queries or a deliverable, use `tools/selfmodel2owl.py`:

```bash
python3 tools/selfmodel2owl.py --config-package a3sys_myrobot --deployment myrobot_m          # writes myrobot_m.owl
python3 tools/selfmodel2owl.py --config-package a3sys_airship --all --check pellet --output-dir owl/
python3 tools/selfmodel2owl.py --config-root <app_pkg>/config --deployment <name> --format ntriples -o model.nt
```

The file holds the same axioms that A3Sys checks for that deployment configuration (the self-model is restricted to the deployment's kind). The tool adds only annotations: labels, the requirement `doc` and adaptation `reason` as comments, and the source and versions on the ontology. The configuration is checked against the release manifest unless `--no-verify` is given. `--check` runs the reasoner first and writes nothing if the ontology is inconsistent. It needs Owlready2, and Java for `--check`. The order of property values can change from one export to the next; the triples do not. `applications/myrobot/a3sys_myrobot/test/test_owl_export.py` checks that the export equals the start-up ontology apart from annotations.

## Main ROS 2 interfaces

| Interface | Kind | Direction |
|---|---|---|
| `/a3sys/authority` (`AuthorityState`, reliable, volatile) | topic | out: authority bus and heartbeat |
| `/a3sys/status` | topic | out: log records (L0/L1) |
| `/a3sys/console/situation`, `/a3sys/console/decisions` | topic | out, to the console (L1) |
| `/a3sys/advisory`, `/gcs/a3sys/advisory`, `/gcs/a3sys/summary` | topic | out (L2) |
| `/diagnostics`, `/a3sys/in/{mission,stack_configuration,host_status}` | topic | in (generic) |
| `/a3sys/in/{fcs_telemetry,power,environment,craft_state}` | topic | in (A-1, `AirShipRosAdapter`) |
| `/a3sys/console/heartbeat`, `/a3sys/lower_request` | topic | in |
| `/a3sys/{set_level,set_mode,confirm,pre_approve,readiness,start_replay,inject_fault}` | service | console and operators |
| `/a3sys/validate_trajectory` | service | S15 for the autonomy stack (evaluated by the application) |
| `/a3sys/estimate_power_demand` | service | S16 (A-1, `AirShipRosAdapter`) |
| `/stack/{shadow,active}/a3sys_reconfigure`, `/stack/{shadow,active}/a3sys_migrate`, `/aig/switch_load`, `/fms/command_path` | client | effects (L3–L5); names set by `effectors` in the deployment |

## Licence

BSD-3-Clause, © 2026 Universidad Politécnica de Madrid. Every dependency is open source; see the output of `tools/licence_audit.py`.
