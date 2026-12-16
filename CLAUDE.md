# CLAUDE.md

Instructions for Claude Code when working in this repository.

## The AIRSHIP vehicle

- The vehicle in the AIRSHIP project is called "airship", but it is **not a blimp
  or any lighter-than-air craft**.
- It is an **ekranoplan**: a Wing-In-Ground-effect (WIG) craft that flies close to
  the surface, using the ground effect for lift.
- Like a seaplane or hydroplane, it can **take off from, land on, and navigate on
  water**.
- So when you reason about its dynamics, simulation, sensors, operations or
  failure modes, use WIG and seaplane concepts. Examples: ground effect, flight
  height above the water surface, waves and sea state, hull and water contact,
  the transition between water and air, and the water-taxi, take-off, cruise and
  landing phases. Never assume buoyancy, gas cells or ballonets.

## Project overview

- A3Sys (Awareness, Anticipation and Adaptation System) is the autonomic layer
  for the AIRSHIP drone. It is built on the SysSelf metacontroller and runs on
  ROS 2 Lyrical Luth (Ubuntu 26.04) with ArduPilot SITL. See [readme.md](readme.md).
  This repository (aslab/sas) is the Lyrical port of aslab/airship_a3sys (ROS 2 Humble).
- Main folders:
  - `lyrical_pkg/`: the ROS 2 Lyrical packages (a3sys, console, interfaces, mockups,
    applications).
  - `model/`: system models (a3sys, airship, myrobot).
  - Documentation (A3Sys_*.md, OpsCon, D7.2) stays in aslab/airship_a3sys, under `doc/`.
  - `tools/`: document conversion scripts.
  - `simulator/`: SITL simulator of the WIG craft. ArduPlane runs with either Gazebo
    Jetty (land-water-air world) or JSBSim. See
    [simulator/README.md](simulator/README.md).
