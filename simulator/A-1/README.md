# The A-1 in the AIRSHIP simulator

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `simulator/A-1/README.md` - the A-1 in the AIRSHIP simulator
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license. The A-1 team's files keep their own terms.

This folder holds the A-1 team's files:

- `Miguel/A1_V10_Cosmetic.glb` and `Miguel/A1_V10_Cosmetic.dae`, the CAD mesh of the A-1;
- `Miguel/1762250678559_super.sdf`, a Gazebo Classic world of Valle Gran Rey port with the A-1 and its sensors;
- `A-1_Enhanced/`, Gazebo Classic and Harmonic models of the A-1 made from those two files and from field photographs: a mesh in metres, Z up, with the airframe's colours, twin tractor nacelles, a nose sensor pod and the sensors on ROS 2 topic names. See [A-1_Enhanced/README.md](A-1_Enhanced/README.md).

They are now part of the simulator in `simulator/`. The A-1 flies there under ArduPlane SITL in Gazebo Harmonic, like the `wig_ship` craft, with the airframe and sensors of `A-1_Enhanced`. This page says what was added, what was left out, and how it was tested. The files in `Miguel/` and `A-1_Enhanced/` are unchanged.

![The A-1 floating in Gazebo](images/a1_quarter.png)

## Run it

In the `airship-sim` container (see [../README.md](../README.md)):

```sh
~/simulator/scripts/run_gazebo.sh --world valle_gran_rey                 # A-1 at Valle Gran Rey, all sensors
~/simulator/scripts/run_gazebo.sh --world valle_gran_rey --no-cameras    # same, without the 3 cameras: much faster
~/simulator/scripts/run_gazebo.sh --aircraft A-1                          # A-1 in the land-water-air world
```

At the MAVProxy prompt:

```
wp load /home/oper/simulator/missions/vgr_circuit.waypoints
mode auto
arm throttle
```

To fly it without MAVProxy, add `--headless --no-mavproxy` and, in a second shell:

```sh
~/simulator/scripts/fly_mission.py --connect tcp:127.0.0.1:5760 --mission ~/simulator/missions/vgr_circuit.waypoints
```

With no options, `run_gazebo.sh` still runs `wig_ship` in `wig_land_water_air`, as before.

## What was added

| File | What it is |
|---|---|
| `gazebo/models/A-1/` | The A-1: the airframe and sensors of `A-1_Enhanced` (the mesh linked, not copied) on the physics of `wig_ship` |
| `gazebo/worlds/valle_gran_rey.sdf` | The Classic world ported to Gazebo Harmonic, with the port map, the ocean and three vessels |
| `gazebo/models/vgr_port/` | The port map: terrain, shore, harbour moles, breakwater, pier and buildings of Valle Gran Rey, from Copernicus GLO-30 and OpenStreetMap data in `data/` |
| `gazebo/models/ocean/` | The sea surface, with waves drawn by a normal map |
| `gazebo/models/vessel_E2/`, `container_ship/`, `tall_ship/` | A harbour workboat, a container feeder and a three-masted barque, static |
| `scripts/build_world_models.py` | Generates the meshes and textures of `vgr_port` and `ocean`; `run_gazebo.sh` runs it when they are missing or out of date |
| `missions/vgr_circuit.waypoints` | A circuit at Valle Gran Rey: water take-off to the west, 1.5 m in ground effect, water landing |
| `params/A-1-gazebo.parm` | ArduPlane parameters added for the A-1: the altitude lidar as rangefinder 1 |
| `scripts/run_gazebo.sh` | New options `--aircraft`, `--world` and `--no-cameras` |
| `A-1/images/` | The pictures on this page, taken from the simulator |

Two existing files were changed:

- **`gazebo/plugins/src/WigDynamics.cc`: a bug fix.** The craft lost its buoyancy and sank whenever it did not start heading east, and Gazebo then aborted. The cause is a bug in gz-math: `Box::VolumeBelow` returns 0 when the water plane is tilted by a tiny amount, below about 1e-7 rad, against the hull box. The plugin now treats such tiny tilts as zero. `run_gazebo.sh` rebuilds the plugin when its sources change.
- **`README.md`:** a section on the new options.

## The A-1 model

The `A-1_Enhanced` model alone cannot fly: it has no lift, drag, thrust or buoyancy, only a rigid body. So `gazebo/models/A-1` puts its airframe and sensors on the flight and water physics of `wig_ship`.

- **Physics.** The physics blocks of `gazebo/models/wig_ship` are kept: buoyancy, hull and aerodynamic surfaces (`WigDynamics`), control surfaces, the mass (89.3 kg hull link, 91.1 kg in total, as measured in D8.3) and the ArduPilot link. The one change is the propellers: they are now the twin tractors of `A-1_Enhanced`, at the front of the nacelles (x = 0.985 m, y = ±0.62 m, z = 0.18 m), not the `wig_ship` pushers. The mesh agrees with the physics in size: 5.49 m span, 4.9 m length, a T-tail at the stern, and a hull bottom 0.32 m under the centre of gravity (0.30 m in `wig_ship`). The coefficients are still illustrative, not identified on A-1; so are the 20 kg and the inertia of `A-1_Enhanced`, which are not used. Where mesh and physics differ in detail, the physics is that of `wig_ship`.
- **Look.** `A-1_Enhanced/harmonic/A1/meshes/A1_body.dae`, linked from `gazebo/models/A-1/meshes/`. It is in metres, Z up, X forward, with the CAD origin, so it needs no scale and no roll. The nacelles, pylons, spinners, propellers and nose pod of `A-1_Enhanced` are drawn with it. The control surfaces and propellers do not move on screen.
- **Sensors.** Those of `A-1_Enhanced`, which are those of the Classic world: same positions, fields of view, resolutions and rates. The link names, Gazebo topics and frame ids are those of `A-1_Enhanced`, so its [`harmonic/config/a1_bridge.yaml`](A-1_Enhanced/harmonic/config/a1_bridge.yaml) bridges them to ROS 2 unchanged:

| Sensor | Gazebo topic | ROS 2 topic (`a1_bridge.yaml`) |
|---|---|---|
| FPV camera, 800 × 800, 30 Hz | `/FPV/image_raw`, `/FPV/camera_info` | the same |
| Stereo pair, 2464 × 2056, 30 Hz, 1.72 m apart | `/wig_airship/left/image_raw`, `/wig_airship/right/image_raw` (+ `camera_info`) | the same |
| Front lidar, 180° × 10°, 250 m, 20 Hz | `/scan_raw` (+ `/points`) | `/scan` |
| Altitude lidar, pointing down, 30 m, 20 Hz | `/altitude_scan` (+ `/points`) | `/altitude_scan` |
| Radar (a lidar, as in Classic), 100° × 4°, 1500 m, 10 Hz | `/radar/radar_scan` (+ `/points`) | `/radar/radar_points2` |
| GNSS | `/wig_airship/gps/data` | the same |
| Ground truth (OdometryPublisher) | `/wig_airship/odom` | the same |

Differences from the `A-1_Enhanced` sensors:

- **Altitude lidar.** In `A-1_Enhanced`, as in the Classic world, it sits under the hull, 0.3 m below the origin. That is under the water when the craft floats. Here it is under the left wing, 1.0 m out and 0.15 m down, below the wing at that point. It reads about 0.11 m when floating. It is also ArduPilot's rangefinder 1, so ArduPlane knows its height above the water and uses it for the landing flare. Because it is on the wing, it reads up to about 0.15 m less in a 12° left bank. The ArduPilot plugin passes on the shortest of the 640 rays, so with the sensor noise of the Classic file (0.02 m) ArduPilot gets a value about 5 cm low.
- **Front lidar and radar.** They are mounted upright, the front lidar tilted 5° up. `A-1_Enhanced` mounts them upside down, as Classic did; their scans are symmetric, so the coverage is the same.
- **Self-detection.** Every visual of the craft carries visibility flag 0x2, which the lidars and the radar mask out, so they do not see the airframe and its nacelles around them.
- **ROS.** ROS 2 needs a `ros_gz` bridge, which the image does not install. `a1_bridge.yaml` is written for ROS 2 Jazzy with `ros_gz`.

| The A-1 seen from the side | From ahead: the tractor nacelles and the nose pod |
|---|---|
| ![Side](images/a1_side.png) | ![Front](images/a1_front.png) |

## The Valle Gran Rey world

The world has the same origin as the Classic world (28.07698 N, 17.32836 W), just outside the harbour of Vueltas, and the same obstacles. It also has the three models that the Classic world included but that were not supplied, rebuilt here, and two more vessels:

| Model | Where (x, y) m | What it is |
|---|---|---|
| `vgr_port` | the coast, about 500 m east of the origin | The port map, in place of `model://1762250678559`. Terrain of a 6.5 × 7 km box from the Copernicus GLO-30 elevation model, cut at the OpenStreetMap coastline, so the valley and the cliffs rise up to about 1000 m. The harbour moles and quays are 2 m above the water, the rock breakwater 5 m. The 287 buildings of Vueltas and La Playa are OSM footprints, 3.2 m per level |
| `ocean` | everywhere | The sea surface, in place of `model://ocean`: 40 × 40 km with waves drawn by a normal map. The water is still flat and calm for the physics |
| `vessel_E2` | (100, 0), heading north | A 22 m harbour workboat, in place of `model://vessel_E2`, whose look is unknown |
| `container_ship` | (−1500, 450), heading 340° | A 148 m container feeder at anchor, 8 bays of containers on deck, bridge about 25 m above the water |
| `tall_ship` | (−950, −315), heading 15° | A 52 m three-masted barque at anchor, sails set, masts up to 44 m. It lies inside the circuit, so the craft passes it on both long legs |
| `wall2` | (125, 8.5) | A green post 1 × 1 × 2.5 m, from the Classic world |
| `cy1` … `cy24` | x = −500, y = −40 … −500 | A fence of orange panels every 20 m, from the Classic world |

Everything collides, so the lidars, the radar and the cameras see the coast, the buildings and the vessels, and the craft can hit them. The seabed is a plane 6 m down. `run_gazebo.sh` places the A-1 at the origin, heading west, out to sea.

| Valle Gran Rey from the south-east | The tall ship inside the circuit |
|---|---|
| ![Overview](images/vgr_overview.png) | ![Tall ship](images/vgr_tall_ship.png) |
| **The container feeder at anchor** | **`vessel_E2` with the harbour and the valley behind** |
| ![Container ship](images/vgr_container_ship.png) | ![vessel_E2](images/vgr_vessel_e2.png) |

The data and their licences are described in [gazebo/models/vgr_port/data/README.md](../gazebo/models/vgr_port/data/README.md): terrain © DLR e.V. and © Airbus Defence and Space GmbH, provided under COPERNICUS by the European Union and ESA; coastline, harbour and buildings © OpenStreetMap contributors (ODbL).

The Classic `gazebo_ros_*` plugins (ROS factory, `set_entity_state`) are not needed: ArduPilot flies the A-1. The walls that were commented out in the Classic file are left out.

### The circuit

`missions/vgr_circuit.waypoints` takes off to the west along y = −15 m and flies a circuit at 1.5 m between x = −1700 and +100 m, with its legs at y = −15 and y = −615 m. It turns back east of the fence, passes the tall ship on both legs and lands to the west along y = −15 m.

The first version of the circuit turned at x = +1200 m. With the real coastline in the world, that turn crossed the beach and the cliffs south-east of the port. The circuit now stays at least 110 m from the coast and the breakwater, and at least 95 m from every vessel.

## How it was tested

These tests ran headless in the `airship-sim` image, with `fly_mission.py` connected straight to SITL.

- **A-1 with the `A-1_Enhanced` airframe, sensors and tractor propellers, Valle Gran Rey, `vgr_circuit`, all sensors, GPU rendering: the mission flew to the end** (2026-12-12).
  - Every topic of `a1_bridge.yaml` is published. The altitude lidar reads 0.10–0.12 m when floating.
  - It took off from the water and climbed to 14.7 m before settling at 1.5 m.
  - It flew the circuit at 1.5 m and 20 m/s on 32–34 % throttle, with banks up to 13° and a pitch of 3.4–4.4°. The altitude lidar read 1.35–1.85 m.
  - It landed on the water 634 m short of the LAND point and disarmed by itself, after about 4.6 minutes. Moving the propellers to the nacelles changed nothing that matters.
- **A-1 with the CAD mesh and the `wig_ship` pushers, the same world and circuit: the mission flew to the end** (2026-12-12).
  - It took off from the water and climbed to 15.4 m before settling at 1.5 m: the balloon after lift-off.
  - It flew the circuit at 1.5 m and 20 m/s on 33–35 % throttle, with banks up to 14°, past the tall ship on both legs and back east of the fence. The altitude lidar read 1.4–1.9 m all the way.
  - It landed on the water 629 m short of the LAND point, about x = −670 m on y = −15 m, clear of the fence, and disarmed by itself. The whole flight took about 4.5 minutes.
  - The meshes were generated by `run_gazebo.sh` at the start of the run, in a few seconds.
  - The views on this page were rendered with cameras added to a copy of the world.
- **A-1, Valle Gran Rey before the port map, the first `vgr_circuit`, without cameras: the mission flew to the end.**
  - It took off from the water in about 8 s and climbed to 15.3 m before settling at 1.5 m. This is the balloon after lift-off described in the simulator README.
  - It flew the circuit at 1.5 m and 20 m/s on 33 % throttle, with banks up to 14°.
  - It landed on the water 630 m short of the LAND point, as `wig_ship` does, and disarmed. It stopped at (220, −15) m, clear of all obstacles.
  - The rangefinder followed the height all the way: 2.8 m at 3.0 m, 15.4 m at 15.3 m, 1.57 m at 1.5 m.
- **`wig_ship` in `wig_land_water_air` (`run_gazebo.sh` with no options), `ige_circuit`: unchanged.** It took off, ballooned to 15.4 m, flew at 1.5 m and 20 m/s on 33 % throttle, landed and disarmed, as before the changes.
- **Sensors.** The lidars and radar see the water and the obstacles, not the A-1 itself. The cameras give images; the pictures below are from the FPV camera and the left camera.
- **Start heading.** The A-1 and `wig_ship` float steadily at any heading. Before the plugin fix, both sank when heading west or south.

| FPV camera (the nose, the fence ahead) | Left stereo camera (the left nacelle and the nose on the right) |
|---|---|
| ![FPV](images/a1_fpv_camera.png) | ![Left camera](images/a1_left_camera.png) |

The Gazebo window shows the world with GPU rendering. Not tested: a ground station.

## Known limitations

- **The cameras need a GPU.** Rendered on the CPU, with all A-1 sensors, the simulation runs at about 0.02 × real time once ArduPilot connects, and a 5-megapixel stereo frame takes minutes. Without cameras (`--no-cameras`, the lidars stay) it runs at about 0.75 × real time. With the NVIDIA libraries mounted in the container, as in [A3Sys 01 §3.6](https://github.com/aslab/airship_a3sys/blob/main/doc/A3Sys_01_Setup.md), it runs at real time with all the cameras.
- **Same physics as `wig_ship`.** That includes its limitations: the balloon after lift-off, the landing a few hundred metres short, and calm water only.
- **The waves are only drawn.** The sea surface is flat for the physics, and the craft's buoyancy and hydrodynamics assume calm water at z = 0.
- **The terrain is a 30 m model.** Small features of the coast, such as rocks, walls and the slipway, are not there. Ground effect is computed against sea level even over land.
- **The left nacelle is in the left camera's view.** The stereo cameras keep their Classic poses, under the wing at x = 0.5 m, y = ±0.86 m. The nacelles of `A-1_Enhanced` start just ahead of them and run 0.65 m forward, 0.24 m inboard and 0.28 m higher, so the nacelle and its propeller fill the upper right of the left image (and the upper left of the right one). The camera poses or the nacelles need checking against the real craft.
- **The vessels are static** and are drawn from simple shapes. `vessel_E2` is a guess: the Classic model was not supplied.
