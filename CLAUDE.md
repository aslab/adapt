# CLAUDE.md

Instructions for Claude Code when working in this repository.

## Project overview

- SAS (Self-Adapting System; called A3Sys in aslab/airship_a3sys) is an autonomic layer built on
  the SysSelf metacontroller. It runs on ROS 2 Lyrical Luth (Ubuntu 26.04). See
  [readme.md](readme.md).
- This repository (aslab/sas) started as the Lyrical port of aslab/airship_a3sys
  (ROS 2 Humble). The AIRSHIP A-1 application, its model and its simulator (ArduPilot
  SITL, JSBSim, the WIG craft) were removed here and stay in aslab/airship_a3sys. This
  repository keeps the generic SAS and two applications: MyRobot (a Nav2 mobile robot)
  and Tank (a heated tank with redundant controllers).
- Layout follows ROS 2 conventions (see [doc/SAS-01 Folder Structure.md](doc/SAS-01%20Folder%20Structure.md)):
  the repository is cloned into `<ws>/src/sas` and built from `<ws>`; never build inside it.
  - `model/`: SysML v2 models (sas, myrobot, tank). The source of truth (MBSE): the
    self-model YAML under `demos/*/*/config/models/` is generated from it.
  - `sas/`, `sas_interfaces/`, `sas_console/`, `sas_mockups/`: the reusable SAS packages.
  - `sas_model_tools/`: sysml2yaml, yaml2sysml, selfmodel2owl (console scripts `sas_*`).
  - `demos/myrobot/`, `demos/tank/`: the demo application packages.
  - `docker/`: the SAS image (`podman build -f docker/Containerfile .` from the top folder).
  - `doc/`: SAS documents of this repository (SAS-NN). The A3Sys documents (A3Sys_*.md,
    OpsCon v3, D7.2) stay in aslab/airship_a3sys, under `doc/`.
  - `tools/`: repository tools (document conversion, licence audit).
  - `simulator/`: Gazebo Jetty scaffolding (setup.bash, run_gazebo.sh, container image).
    See [simulator/README.md](simulator/README.md).
- Release manifests hash the configuration items byte for byte: never edit files under
  `*/config/` without regenerating the manifest (`sas_release <config_root> --write`).
- Naming: `sas` in lowercase identifiers (packages, modules, ROS names), `SAS` in
  uppercase and as a proper name. Do not reintroduce `a3sys` / `A3Sys`, except when
  referring to documents or names in aslab/airship_a3sys.
