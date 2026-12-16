# CLAUDE.md

Instructions for Claude Code when working in this repository.

## Project overview

- A3Sys (Awareness, Anticipation and Adaptation System) is an autonomic layer built on
  the SysSelf metacontroller. It runs on ROS 2 Lyrical Luth (Ubuntu 26.04). See
  [readme.md](readme.md).
- This repository (aslab/sas) started as the Lyrical port of aslab/airship_a3sys
  (ROS 2 Humble). The AIRSHIP A-1 application, its model and its simulator (ArduPilot
  SITL, JSBSim, the WIG craft) were removed here and stay in aslab/airship_a3sys. This
  repository keeps the generic A3Sys and two applications: MyRobot (a Nav2 mobile robot)
  and Tank (a heated tank with redundant controllers).
- Main folders:
  - `lyrical_pkg/`: the ROS 2 Lyrical packages (a3sys, console, interfaces, mockups,
    applications/myrobot, applications/tank).
  - `model/`: SysML v2 models (a3sys, myrobot, tank).
  - Documentation (A3Sys_*.md, OpsCon, D7.2) stays in aslab/airship_a3sys, under `doc/`.
  - `tools/`: document conversion scripts.
  - `simulator/`: Gazebo Jetty scaffolding (setup.bash, run_gazebo.sh, container image).
    See [simulator/README.md](simulator/README.md).
- Release manifests hash the configuration items byte for byte: never edit files under
  `*/config/` without regenerating the manifest (`a3sys_release <config_root> --write`).
