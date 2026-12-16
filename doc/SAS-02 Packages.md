# SAS-02 Packages: the ROS 2 Lyrical Luth implementation of SAS

**ASLab – Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)**
AIRSHIP project (Horizon Europe GA 101096487), tasks T7.2 and T7.3.

This document describes the ROS 2 Lyrical Luth implementation of the Self-Adapting System (SAS). It is built and tested in a Podman container based on Ubuntu 26.04 (amd64 or arm64, so on Apple silicon it runs without emulation). It is a port of release 3.0.0 from ROS 2 Humble ([aslab/airship_a3sys](https://github.com/aslab/airship_a3sys), `humble_pkg/`); see [Changes from the Humble version](#changes-from-the-humble-version).

**Baseline:** [A3Sys OpsCon v3.0](https://github.com/aslab/airship_a3sys/blob/main/doc/OpsCon/A3Sys_OpsCon_v3.md) and the [SysML v2 model](../model/) v3 (tag `a3sys-v3-baseline`). Each source file names the OpsCon clauses and SysML elements it implements. Release 3.0.0; the v2 implementation is at tag `a3sys-v2-baseline`.

## Packages

The packages are split into **generic SAS packages**, which know nothing about the supervised system, and **demo application packages** under `demos/<application>/`, which hold everything specific to one system: how it is observed, how its states are evaluated, how reconfiguration actions reach it, its messages, its configurations and its mockups. This repository keeps two applications. MyRobot (`demos/myrobot/`) is a Nav2 mobile robot after the running example of the SysSelf article, used as the worked example of A3Sys 09. Tank (`demos/tank/`) is a small resilience-through-redundancy example: a heated tank with three alternative controllers. The A-1 application of the AIRSHIP craft stays in [aslab/airship_a3sys](https://github.com/aslab/airship_a3sys).

```
sas/                          repository top folder, cloned into <ws>/src/sas
├── model/                    SysML v2 models: the source of truth (not a ROS package)
├── sas/                      generic core library, ROS 2 nodes, release and replay tools
├── sas_console/              SAS Control Console
├── sas_interfaces/           generic messages and services
├── sas_mockups/              generic headless harness (World protocol, scenario runner, CI)
├── sas_model_tools/          SysML → YAML, YAML → SysML, self-model → OWL
├── docker/                   Containerfile, entrypoint and sas-test
└── demos/
    ├── myrobot/              MyRobot example (SysSelf mobile robot)
    │   ├── sas_myrobot/             application plugin, ROS adapter, configs, launch
    │   ├── sas_myrobot_mockups/     robot mockup, scenarios R1–R4, launch
    │   └── sas_myrobot_gazebo/      Pioneer 2-AT in Gazebo Jetty with Nav2, launch
    └── tank/                 Tank example (redundant controllers)
        └── sas_tank/                application, simulation, scenarios, console, configs
```

MyRobot shows the minimum an application needs: it reads standard ROS messages (`sensor_msgs/LaserScan`, `sensor_msgs/BatteryState`, `/diagnostics`), so it has no interfaces package. Tank is plain Python and needs no ROS at run time.

| Package | Build type | Content | SysML counterpart |
|---|---|---|---|
| `sas_interfaces` | ament_cmake | 13 messages and 13 services: authority bus (level, adaptation mode, highest mode, fault injection), level and mode change, situation, decisions (with label and mode), advisories, the GCS summary, mission state, stack configuration, host status of the companion computers, effect-point services (reconfigure, migrate nodes, switch load, command path) and the S15 trajectory service | `SASArchitecture::Interfaces` |
| `sas` | ament_python | The ROS-independent core library (`sas.core`, DP-01) with the application interface (`sas.core.application`), the configuration generator, hard-constraint check, configuration verifier and run-time ontology (`sas.core.dynamic`), the ROS 2 nodes (`sas.ros`) with the ROS adapter interface (`sas.ros.application`), the release and replay tools. No configuration of its own: tests use a neutral demo system in `test/fixtures` | `SASArchitecture::Core`, `::Application`, `SASBehavior` |
| `sas_model_tools` | ament_python | Tools between the SysML model and the self-model configuration items: `sas_sysml2yaml` generates them from the model (SA-02), `sas_yaml2sysml` recommends SysML changes from edited YAML, `sas_selfmodel2owl` exports a deployment's self-model to OWL. See [Self-model configuration items are generated](#self-model-configuration-items-are-generated) | — |
| `sas_mockups` | ament_python | Generic headless harness: the `World` protocol a mockup world implements, `Scenario` (with its level, mode, configuration and overrides), the simulated clock, the scenario runner, the CI driver, and the mock configuration generator and verifier (`sas_mockups.dynamic`) | `SASArchitecture::Mockups` |
| `sas_console` | ament_python | SAS Control Console, an independent Tk GUI. It shows a permanent banner with the level, adaptation mode, ceiling, highest mode, deployment and a "fault injection enabled" indicator; every level or mode change must be acknowledged. Tabs: Situation, Subsystems (companion computers and their nodes, FCS failsafes; CN-06), Configurations (design in use per function with its label, alternatives with value, hard constraints and verdict; CN-07), Decisions (L4 confirm/reject), Controls (raise, lower, adaptation mode, pre-approve, replay, readiness), Advisories and, where fault injection is enabled, Scenarios (CN-08). Application hints (scenario and fault names) come as launch parameters | `SASArchitecture::Console` |
| `sas_myrobot` | ament_python | MyRobot example: `MyRobotApplication` (a LiDAR scan of zeros makes the LiDAR unavailable; battery range against the goal and the safe waypoint), `MyRobotRosAdapter`, configuration items (`myrobot_m`, `myrobot_soi`), launch `myrobot` | `SASMyRobot`, `SASMyRobotApplication` |
| `sas_myrobot_mockups` | ament_python | Robot mockup, scenarios R1–R4 after the SysSelf article (LiDAR lost → camera + `pointcloud_to_laserscan`; operator link lost → safe waypoint; battery shortfall), headless regression `sas_myrobot_ci`, launch `myrobot_m`; the operation console (`sas_myrobot_console`), a Textual terminal console that runs the mockup and the SAS core in one process without ROS | `SASMyRobot` |
| `sas_myrobot_gazebo` | ament_python | MyRobot on a simulated Pioneer 2-AT: Gazebo Jetty world (mine gallery) and robot model (2D LiDAR, RGB-D camera, skid steer), Nav2 with AMCL, `pointcloud_to_laserscan`, and the robot software that gives SAS the mockup's interfaces (PDU, LiDAR faults, `/scan` switch, battery, diagnostics, mission manager); launch `myrobot_gazebo`. Needs `ros_gz`, Nav2 and `pointcloud_to_laserscan` at run time, not in the SAS image | `SASMyRobot` |
| `sas_tank` | ament_python | Tank example: `TankApplication` (one polymorphic `observe_state()` for every component; MPC, then LQR, then PID, then a safe hold), the tank simulation, scenarios with the headless regression `sas_tank_ci`, the operation console `sas_tank_console`, configuration items (`tank_m`, `tank_soi`) | `SASTank` |

### Application interface

A deployment configuration names its application; the generic core loads it at start-up:

```yaml
application: sas_myrobot.application:MyRobotApplication     # sas.core.application.Application
ros_adapter: sas_myrobot.ros_adapter:MyRobotRosAdapter       # sas.ros.application.RosApplicationAdapter
effectors:                                                     # service names of the effect points
  reconfigure_active: /nav2/sas_reconfigure
  reconfigure_shadow: /nav2_shadow/sas_reconfigure
  switch_load: /pdu/switch_load
  command_path: /mission/sas_command
```

| Hook | Generic side | Application side |
|---|---|---|
| Observation | `/diagnostics`, `/sas/in/mission`, `/sas/in/stack_configuration`, `/sas/in/host_status`; the self-model `Observers` | Application inputs (`create_inputs`) written through the observers |
| Evaluation | Situation inference, requirement checking, adaptation selection, generation and checking of dynamic assemblies | `evaluate` (derived metrics, predicates, anticipations), `hard_constraint_inputs`, `validate_trajectory`, `readiness`, `key_metrics`, extra services (`create_services`) |
| Reconfiguration | Effect points with their level checks (AU-07) | Effector service names (`effectors`), or own transports (`transports`, `effector_entities`) |

Without `application` the core runs the generic `Application`, which observes only the generic inputs. Chapter A3Sys 09 explains how to write a new application.

### Authority levels and enforcement

`sas.core.authority.AuthorityManager` holds the level and the ceiling and applies these rules:

- **Raise:** only from the console, only when confirmed, and only up to the ceiling (P-1, P-9). In SAS-C a raise is also allowed only on the ground (P-6).
- **Lower:** anyone may lower the level, but never below L1.
- **Interface order:** interfaces are activated before a raise is announced, and deactivated before a lower is announced (AU-06).
- **Automatic lowering:** an enforcement violation lowers the level to L1. A fault switches off every effector until restart (P-4). Loss of the console lowers the level to the configured console-loss level.

Every effect point checks the level itself, immediately before acting. Each one runs as its own ROS node with its own view of `/sas/authority` (5.3.1 item 4):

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
| L5 | Automatic, on SAS-M and SAS-S only; advised elsewhere |

The generator and verifier are set per deployment:

```yaml
max_mode: DYNAMIC
configuration_generator: {method: SELF_MODEL_REASONING, time_budget_s: 0.5, max_candidates: 5}
configuration_verifier: {method: MOCK, plugin: sas_mockups.dynamic:MockConfigurationVerifier}
```

`CONSTRAINT_SOLVING`, `SEARCH_BASED` and real verifiers (`FORMAL_VERIFICATION`, `BEHAVIOUR_EXECUTION`, `DIGITAL_TWIN`) need a `plugin` (future work, C-24, TBD-24).

### Deployments

Deployment configurations belong to the application package (MyRobot: `demos/myrobot/sas_myrobot/config`; Tank: `demos/tank/sas_tank/config`). The core and the replay tool find them through the parameters `config_package` (installed share directory) or `config_root`. All configurations are integrity-checked at start-up against the package's `config/release_manifest.json` (AU-02). If a configuration is missing or altered, SAS refuses to start.

| Configuration | Deployment | Ceiling | Highest mode | Fault injection | Notes |
|---|---|---|---|---|---|
| `myrobot_m` | SAS-M | L5 | DYNAMIC | yes | MyRobot on mockups |
| `myrobot_soi` | on the robot | L2 | STATIC | no | monitoring and advice only |
| `tank_m` | SAS-M | L5 | STATIC | yes | Tank simulation, effectors served in-process |
| `tank_soi` | on the tank | L2 | STATIC | no | observe and advise only |

Highest mode and fault injection follow Table 9. The loader refuses fault injection on `DEPLOY_SOI`.

After a deliberate change to a configuration item, regenerate the manifest:

```bash
ros2 run sas sas_release <config_root> --write
```

## Build and test with Podman

```bash
cd <repository>                # the build context is the repository top folder
podman build -t sas:3.0.0-lyrical -f docker/Containerfile .
podman run --rm sas:3.0.0-lyrical sas-test
```

`sas-test` runs these steps:

1. **`colcon test`** of the eight packages:
   - authority rules, on the neutral demo system of `sas/test/fixtures`;
   - the application interface (loading, generic application, demo application);
   - the generic harness on a minimal demo world;
   - every effect point at every level (VV-02);
   - configuration tampering;
   - the self-model and catalogue (S11);
   - configuration labels, adaptation modes, Table 10, the generator, the hard constraints and the verifier time-out (v3);
   - the OWL consistency check with Pellet and HermiT;
   - the MyRobot and Tank applications: observation, evaluation and their scenarios;
   - the console logic;
   - the scenario matrix;
   - deterministic L0 replay (S10), including runs with dynamic assemblies (recorded generator and verifier);
   - a ROS 2 integration test of the launched SAS-M.
2. **Headless regressions** — `sas_myrobot_ci --reasoner pellet` runs the MyRobot scenarios (14 runs) and `sas_tank_ci --reasoner pellet` the Tank scenarios.
3. **Release manifests** — verifies the manifest of every deployment configuration of both applications.
4. **Licence audit** — `tools/licence_audit.py` checks that every package and dependency is open source (CO-08, VV-08).

**Licences.** The SAS packages are BSD-3-Clause. Their dependencies are Apache-2.0, MIT, PSF-2.0, LGPL-3.0 (Owlready2, HermiT), GPL-2.0 with classpath exception (the Java runtime) and **AGPL-3.0 (Pellet)**. Pellet 2.3.1 is dual-licensed by Clark & Parsia, AGPL-3.0 or commercial; see `owlready2/pellet/LICENSE.txt`. SAS runs Pellet unmodified as a separate Java process through Owlready2. It neither links to Pellet nor modifies it, so the SAS code keeps its BSD-3-Clause licence. Two obligations remain. First, distributing the container image distributes Pellet, so the image must come with Pellet's licence and its source must be available. Second, a modified Pellet offered to users over a network would bring in AGPL's network clause. HermiT (LGPL-3.0) can replace Pellet (`reasoner: hermit`) where AGPL is not acceptable. This is our reading, not legal advice: confirm it with the UPM technology-transfer office before any distribution outside AIRSHIP. The audit checks the licence table in the script against the declared dependencies. It does not inspect installed files, and it treats the libraries bundled with Pellet (Jena, Xerces, OWL API and others, all open source) as part of Pellet.

The image is based on `docker.io/library/ros:lyrical-ros-base` (Ubuntu 26.04, Python 3.14). It adds Python 3 Tk, PyYAML, pytest, OpenJDK 25 (headless, Ubuntu's `default-jre-headless`), Owlready2 0.51 (pinned; see [Owlready2 version](#owlready2-version-pinned-to-051)), which ships the Pellet and HermiT reasoners, and the rqt tools. Nothing is downloaded at run time. Build with `--build-arg WITH_RQT=0` to leave out rqt.

## Run

### MyRobot on mockups (SAS-M)

```bash
podman run --rm -it sas:3.0.0-lyrical ros2 launch sas_myrobot_mockups myrobot_m.launch.py scenario:=R2
ros2 run sas_myrobot_mockups sas_myrobot_ci --report report.json      # headless, 14 runs
```

The launch starts the core, the effect-point nodes, the mockup and the console. Without a display, the console runs headless: it prints the banner and the events. To use the Tk GUI on a Linux host, share the X display with the container:

```bash
podman run --rm -it -e DISPLAY --net=host -v /tmp/.X11-unix:/tmp/.X11-unix \
    sas:3.0.0-lyrical ros2 launch sas_myrobot_mockups myrobot_m.launch.py
```

To raise the level from another shell in the same container, use console source 0 with confirmation:

```bash
ros2 service call /sas/set_level sas_interfaces/srv/SetLevel \
    "{target_level: 4, source: 0, confirmed: true, reason: test}"
```

### Tank

```bash
podman run --rm sas:3.0.0-lyrical ros2 run sas_tank sas_tank_ci --report report.json   # headless
```

The Tank operation console runs in a terminal without ROS; see the [Tank README](../demos/tank/README.md).

### Any application on ROS 2

```bash
ros2 launch sas sas_core.launch.py config_package:=<app_pkg> deployment:=<name>
ros2 launch sas_console console.launch.py                    # console on its own computer
```

### L0 replay (S10)

```bash
ros2 run sas sas_replay ~/.ros/sas/sas_<stamp>.jsonl --config-package sas_myrobot --deployment myrobot_m
```

The replay loads the same release and self-model and reports the cycles, the decisions reproduced and the decisions that differ. You can also start a replay from the console's Controls tab (`/sas/start_replay`).

## Running on macOS

### Full system in Podman (recommended)

On macOS, Podman runs the containers in a Linux virtual machine. Create and start it once:

```bash
brew install podman
podman machine init
podman machine start
```

After that, the build, test and run commands above work unchanged. The console runs in text mode, because the container has no display. All ROS 2 traffic stays inside the container: to call services, open a second shell in the running container with `podman exec -it <container> sas-entrypoint bash`.

### Tk console through XQuartz (not yet verified)

To see the graphical console, the container must reach the XQuartz X server on the Mac over TCP. The Linux command above (`-v /tmp/.X11-unix`, `--net=host`) does not work on macOS.

```bash
brew install --cask xquartz
defaults write org.xquartz.X11 nolisten_tcp -bool false
# log out and back in (or restart XQuartz), then in an XQuartz terminal:
xhost + 127.0.0.1
podman run --rm -it -e DISPLAY=host.containers.internal:0 \
    sas:3.0.0-lyrical ros2 launch sas_myrobot_mockups myrobot_m.launch.py
```

### Natively, without ROS

The core library, the harness and the MyRobot and Tank applications are plain Python (3.10 or later; the container uses 3.14), so the tests and the headless scenario regressions run directly on macOS or Linux. Run these commands from the repository top folder:

```bash
python3 -m venv .venv
.venv/bin/pip install pyyaml pytest owlready2==0.51      # pinned: see below
PY=$PWD/.venv/bin/python ROBOT=demos/myrobot
for p in sas sas_mockups sas_console $ROBOT/sas_myrobot $ROBOT/sas_myrobot_mockups \
         demos/tank/sas_tank; do
    (cd $p && $PY -m pytest -q test)          # each test/conftest.py sets its own paths
done
PYTHONPATH=sas:sas_mockups:$ROBOT/sas_myrobot:$ROBOT/sas_myrobot_mockups \
    .venv/bin/python -m sas_myrobot_mockups.ci                                  # 14 scenario runs
(cd demos/tank/sas_tank && $PY -m sas_tank.ci)                                # Tank scenarios
```

MyRobot has an operation console of the same kind (see "Run the operation console in a terminal" in the [MyRobot README](../demos/myrobot/README.md)):

```bash
cd <repository>     # the checkout's top folder
(cd demos/myrobot/sas_myrobot_mockups && ../../../.venv/bin/python -m sas_myrobot_mockups.console --scenario R2)
```

The ROS 2 integration test is always skipped natively, because it needs ROS. The three OWL reasoner tests are skipped unless Java is on the `PATH`. Homebrew's OpenJDK is not on the `PATH` by default:

```bash
brew install openjdk
export PATH="$(brew --prefix openjdk)/bin:$PATH"        # add to ~/.zshrc to keep it
java -version
PYTHONPATH=sas:sas_mockups:$ROBOT/sas_myrobot:$ROBOT/sas_myrobot_mockups \
    .venv/bin/python -m sas_myrobot_mockups.ci --reasoner pellet
```

Do not install ROS 2 Lyrical natively on macOS. macOS is only a Tier 3 platform for Lyrical and must be built from source, and ROS 2 traffic between macOS and the Podman virtual machine is unreliable. Keep the ROS 2 nodes in the container.

#### Owlready2 version: pinned to 0.51

Install exactly `owlready2==0.51`, as the container does. It is the release that matches Ubuntu 26.04: it is the first one tested with Python 3.14 (support came in 0.50), and its rebuilt Jena library for Pellet needs Java 25 or later, which is Ubuntu 26.04's default Java. On an older Java, Pellet cannot run, and SAS then enters Fault at start-up, because a requested OWL check that cannot run is treated as a start-up failure (P-4, SA-03). On macOS, install a JDK 25 or later (`brew install openjdk` gives a current one).

The Humble version pinned Owlready2 0.47 because Ubuntu 22.04 has Java 11. Moving to 0.51 also brings the two security updates of the libraries bundled with Pellet that 0.47 lacked (the Jena fix for CVE-2021-39239 in 0.50 and an updated Xerces XML parser in 0.51). The rest of what changed after 0.47 (SPARQL, PyMedTermino2, JSON data types, RDF 1.2, faster loading) is not used by SAS. The SAS-M regressions pass with 0.51 on Java 25.

## Changes from the Humble version

The SAS code, configuration items, self-models and scenarios are those of release 3.0.0 (the A-1 airship application and its simulator were later removed from this repository; they stay in aslab/airship_a3sys). A3Sys was later renamed SAS (Self-Adapting System): packages, modules, ROS names and configuration items use `sas`, so the release manifests were regenerated. Otherwise only the platform changed:

| Area | Humble (`humble_pkg/`) | Lyrical (this repository) |
|---|---|---|
| Base image | `ros:humble-ros-base`, Ubuntu 22.04, Python 3.10 | `ros:lyrical-ros-base`, Ubuntu 26.04, Python 3.14, amd64 and arm64 |
| Java, Owlready2 | OpenJDK 11, Owlready2 0.47 | OpenJDK 25, Owlready2 0.51 |
| Python packages | `pip install` into the system Python | Ubuntu 26.04's Python is externally managed (PEP 668): the image sets `PIP_BREAK_SYSTEM_PACKAGES=1`; natively, use a venv |
| SAS-M network isolation | `ROS_LOCALHOST_ONLY=1` | `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` (`ROS_LOCALHOST_ONLY` is no longer read by Lyrical) |
| `setup.py` test dependency | `tests_require=['pytest']` | `extras_require={'test': ['pytest']}`: colcon in Lyrical runs pytest only when it finds it there |
| Optional test modules | module-level `pytest.importorskip` | a `skipif` mark: Lyrical's `launch_testing` pytest plugin imports every test module during collection, and a module-level skip there stopped the collection of the whole test folder, so most mockup tests silently did not run |
| Entry point | `/opt/ros/humble/setup.bash` | `/opt/ros/$ROS_DISTRO/setup.bash` |

Results on Lyrical (image built for amd64, 16 Dec 2026, after the A-1 application was removed and A3Sys was renamed SAS): `colcon test` 324 tests, 0 failures, 19 skipped (Textual and the SysML model are not in the image); SAS-M regressions 14/14 (MyRobot) and 18/18 (Tank) with Pellet; release manifests and licence audit OK.

## Self-model configuration items are generated

`demos/myrobot/sas_myrobot/config/models/my_robot_application_model.yaml` and `my_robot_catalogue.yaml` are generated from the SysML `SASMyRobot::MyRobotApplicationModel` (`../model/myrobot/SASMyRobot.sysml`) by `sas_model_tools.sysml2yaml` (SA-02), whose defaults are MyRobot's. Edit the SysML, then regenerate the YAML and refresh the release manifest (from the repository top folder; after a colcon build, `ros2 run sas_model_tools sas_sysml2yaml` does the same when run inside the checkout):

```bash
python3 sas_model_tools/sas_model_tools/sysml2yaml.py
PYTHONPATH=sas python3 -m sas.release_tool demos/myrobot/sas_myrobot/config --write --release 1.0.0
```

The Tank items are generated in the same way from `SASTank::TankApplicationModel` (`../model/tank/SASTank.sysml`, with `--model`, `--definition TankApplicationModel` and `--output-dir demos/tank/sas_tank/config/models`). `demos/myrobot/sas_myrobot/test/test_model_sync.py` (and its Tank counterpart) fails if the committed YAML differs in content from the SysML. It is skipped in the container, which does not contain `../model/`. The generator's built-in parser reads only the restricted SysML subset that application models use. See `../model/README.md`, A3Sys 08 §5.6 and the reference part of A3Sys 09, which also covers the Syside Automator alternative.

To bring a change made in YAML back into the SysML, use `sas_model_tools.yaml2sysml`. It recommends the SysML changes and writes nothing unless `--apply` is given, which is honoured only for a SysML file in canonical layout. Both tools are documented in A3Sys 09 (`doc/A3Sys_09_Applying_A3Sys.md` in aslab/airship_a3sys).

### OWL export of a self-model

At start-up SAS builds an OWL 2 ontology from the self-model and catalogue of its deployment configuration and checks it with Pellet or HermiT (`sas.core.owl`). The ontology exists only in memory. To get it as a file, for Protégé, SPARQL queries or a deliverable, use `sas_model_tools.selfmodel2owl` (`ros2 run sas_model_tools sas_selfmodel2owl`):

```bash
ros2 run sas_model_tools sas_selfmodel2owl --config-package sas_myrobot --deployment myrobot_m   # writes myrobot_m.owl
ros2 run sas_model_tools sas_selfmodel2owl --config-package sas_tank --all --check pellet --output-dir owl/
ros2 run sas_model_tools sas_selfmodel2owl --config-root <app_pkg>/config --deployment <name> --format ntriples -o model.nt
```

The file holds the same axioms that SAS checks for that deployment configuration (the self-model is restricted to the deployment's kind). The tool adds only annotations: labels, the requirement `doc` and adaptation `reason` as comments, and the source and versions on the ontology. The configuration is checked against the release manifest unless `--no-verify` is given. `--check` runs the reasoner first and writes nothing if the ontology is inconsistent. It needs Owlready2, and Java for `--check`. The order of property values can change from one export to the next; the triples do not. `demos/myrobot/sas_myrobot/test/test_owl_export.py` checks that the export equals the start-up ontology apart from annotations.

## Main ROS 2 interfaces

| Interface | Kind | Direction |
|---|---|---|
| `/sas/authority` (`AuthorityState`, reliable, volatile) | topic | out: authority bus and heartbeat |
| `/sas/status` | topic | out: log records (L0/L1) |
| `/sas/console/situation`, `/sas/console/decisions` | topic | out, to the console (L1) |
| `/sas/advisory`, `/gcs/sas/advisory`, `/gcs/sas/summary` | topic | out (L2) |
| `/diagnostics`, `/sas/in/{mission,stack_configuration,host_status}` | topic | in (generic) |
| `/scan`, `/battery_state` (standard messages) | topic | in (MyRobot, `MyRobotRosAdapter`) |
| `/sas/console/heartbeat`, `/sas/lower_request` | topic | in |
| `/sas/{set_level,set_mode,confirm,pre_approve,readiness,start_replay,inject_fault}` | service | console and operators |
| `/sas/validate_trajectory` | service | S15 for the autonomy stack (evaluated by the application) |
| `/stack/{shadow,active}/sas_reconfigure`, `/stack/{shadow,active}/sas_migrate`, `/aig/switch_load`, `/fms/command_path` | client | effects (L3–L5); names set by `effectors` in the deployment |

## Licence

BSD-3-Clause, © 2026 Universidad Politécnica de Madrid. Every dependency is open source; see the output of `tools/licence_audit.py`.
