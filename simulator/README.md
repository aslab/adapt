# AIRSHIP simulator: WIG craft with ArduPilot SITL, Gazebo and JSBSim

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `simulator/README.md` - SITL simulator of the AIRSHIP WIG craft (ArduPilot SITL, Gazebo and JSBSim)
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license.

This folder holds a software-in-the-loop simulator of the AIRSHIP vehicle. The vehicle is a **wing-in-ground (WIG) craft**, an ekranoplan: it floats and taxis on water like a seaplane, takes off from the water, and flies 1–2 m above the surface, where ground effect gives it extra lift. ArduPlane SITL is the autopilot.

The same craft can be simulated in two ways, with the same ArduPlane parameters and the same mission:

| Backend | Script | What it gives |
|---|---|---|
| **Gazebo Jetty** (or Harmonic) | `scripts/run_gazebo.sh` | A 3D land, water and air world: sea, beach and slipway, land, a pier, an islet with a lighthouse, and buoys. The craft floats, taxis, takes off, flies in ground effect and lands. It can also be driven up the slipway onto land. |
| **JSBSim** | `scripts/run_jsbsim.sh` | Flight dynamics only, faster and lighter, with no 3D view. The water is JSBSim's ground at altitude 0. |

```
             MAVLink (UDP 14550, 14551)
 MAVProxy / QGroundControl / MAVROS / A3Sys
                    |
            ArduPlane SITL  -------- params/wig-*.parm, missions/*.waypoints
             |           |
     JSON (UDP 9002)   JSBSim socket (TCP 5505, UDP 5504)
             |           |
  Gazebo + ArduPilotPlugin    JSBSim + jsbsim/aircraft/WIG
  + WigDynamics plugin
  world: wig_land_water_air
```

The coefficients are illustrative, sized to the A-1 figures of D8.3 §3.1: 5.5 m span, 91.1 kg (the mass measured in D8.3 §4.1; 95 kg design take-off weight), two electric pusher propellers with about 480 N of static thrust in total. They are estimates, not identified from A-1 data; the A3Sys tests run with them will be completed with the data from the final A-1 tests.

**Role in A3Sys.** This simulator is the SIL of the A3Sys-S deployment (A3Sys OpsCon v3.1 §5.4). A3Sys-S does not use the X-Plane 12 + Gazebo digital twin of AIRSHIP D5.3. Tasks T7.2 and T7.3 concern the internal dynamics of the control system, not a faithful reproduction of the craft's flight dynamics, and this simulator is simpler, cheaper and needs less infrastructure. It also gives A3Sys two things the digital twin lacks, because the real ArduPilot software is in the loop: the ArduPilot failsafes (link, battery, GNSS) with the craft's parameters, which A3Sys anticipates and yields to; and simulated redundant flight-controller sensors (the Pixhawk 6X of A-1 carries three IMUs, two barometers and a magnetometer), which can be failed one by one through `SIM_` parameters and which A3Sys uses as alternative inputs (scenario S17).

## Contents

```
simulator/
├── Containerfile                 image airship-sim: fms image + Gazebo Jetty + JSBSim + ardupilot_gazebo
├── setup.bash                    environment (Gazebo paths, sim_vehicle.py, WIG_HOME)
├── gazebo/
│   ├── worlds/wig_land_water_air.sdf   the land-water-air world
│   ├── worlds/valle_gran_rey.sdf       the A-1 team's port world: coast, harbour, vessels
│   ├── models/wig_ship/                the WIG craft (SDF), flown through the ArduPilotPlugin
│   ├── models/A-1/                     the A-1: the A-1_Enhanced airframe and sensors on the wig_ship physics
│   ├── models/vgr_port/                Valle Gran Rey terrain, harbour and buildings (data/: DEM, OSM)
│   ├── models/ocean/                   sea surface with drawn waves
│   ├── models/vessel_E2/, container_ship/, tall_ship/   static vessels
│   └── plugins/                        WigDynamics: buoyancy, hydrodynamics, aerodynamics, ground effect
├── jsbsim/aircraft/WIG/          the same craft as a JSBSim model (WIG.xml, motor, propeller)
├── params/                       ArduPlane parameters: common, Gazebo-only, JSBSim-only
├── A-1/                          the A-1 team's files (Miguel/, A-1_Enhanced/) and the A-1 page
├── missions/ige_circuit.waypoints  water take-off, circuit at 1.5 m, water landing
├── missions/vgr_circuit.waypoints  the same at Valle Gran Rey
└── scripts/
    ├── build_plugins.sh          build the Gazebo plugin
    ├── run_gazebo.sh             Gazebo + ArduPlane SITL + MAVProxy
    ├── run_jsbsim.sh             JSBSim + ArduPlane SITL + MAVProxy
    ├── build_world_models.py     meshes and textures of vgr_port and ocean (run_gazebo.sh runs it)
    └── fly_mission.py            upload a mission, arm in AUTO, log the flight (also a smoke test)
```

## Build the image

**ROS 2 Lyrical port.** The images are now based on Ubuntu 26.04 with ROS 2 Lyrical and Gazebo Jetty. The WigDynamics plugin builds against Jetty by default and against Harmonic with `GZ_VERSION=harmonic`. These two images have not yet been built or flown on Lyrical: the A3Sys packages were tested, the simulator was not (see the pull request that brought the port). Expect to adjust the first build. To run without containers, see [Run natively on Ubuntu 26.04](#run-natively-on-ubuntu-2604).

The simulator image is built on top of the development image of the repository root (`fms:latest`, see [../readme.md](../readme.md)), which already has ROS 2 Lyrical, MAVROS and the ArduPilot sources. Run both builds from the repository root:

```sh
podman build -t fms:latest .                                                  # if not built yet
podman build -t airship-sim:latest -f simulator/Containerfile simulator
```

The second build adds Gazebo Jetty (the Gazebo release paired with ROS 2 Lyrical, from the ROS packages `ros-lyrical-ros-gz`: the OSRF repository has no `gz-jetty` for Ubuntu 26.04 on arm64), wxPython and shapely from Ubuntu, JSBSim 1.3.3 (built from source), ArduPilot's Gazebo plugin (`ardupilot_gazebo`), and an ArduPlane SITL build for `sim_vehicle.py`. It takes about 15 minutes.

## Start the container

The scripts run **inside** the `airship-sim` container. There, `~/simulator` is this folder of the repository, mounted from the host, so you can edit files on the host and use them in the container straight away. As with the development container, the container uses the host's display and GPU.

**1. On the host, start the container.** Run this from the repository root, because the `-v ./simulator:...` mount is relative to the current folder:

```sh
cd <repository root>
xhost +local:$HOSTNAME          # let the container open windows on your display
podman run -d --privileged --userns=keep-id \
    -v $XDG_RUNTIME_DIR:$XDG_RUNTIME_DIR -v /dev/dri:/dev/dri:rslave -v /tmp:/run/host/tmp:slave \
    -v ./simulator:/home/oper/simulator:Z \
    --hostname=airship-sim --name airship-sim localhost/airship-sim:latest initcnt
```

**2. On the host, open a shell in the container:**

```sh
podman exec -it -u root airship-sim login oper
```

You get an `oper@airship-sim` prompt. The login shell sources `~/simulator/setup.bash`, so the simulator environment is ready. Continue with [Run with Gazebo](#run-with-gazebo) or [Run with JSBSim](#run-with-jsbsim).

**Later sessions:**

- If the container is still running, step 2 is enough. Open as many shells as you need, for example one for the simulator and one for `fly_mission.py` or ROS.
- If it is stopped (after a reboot, for example), run `podman start airship-sim`, then step 2.
- If `podman run` says the name `airship-sim` is already in use, remove the old container with `podman rm -f airship-sim` and repeat step 1. Your files are safe: they live in the repository on the host.

**Copying files from the container to the host.** Files outside `~/simulator` live only in the container: for example, Gazebo's screenshots in `~/.gz/gui/pictures`. Two ways to get them out:

- In the container, copy them into the shared folder. They then appear on the host in the repository's `simulator/` folder. Move them elsewhere if they should not be committed:

  ```sh
  cp -r ~/.gz/gui/pictures ~/simulator/pictures
  ```

- On the host, stream them out with `tar`. This also works for folders outside `~/simulator`, and it is a fallback for when `podman cp` fails with rootless Podman:

  ```sh
  podman exec airship-sim tar -C /home/oper/.gz/gui -cf - pictures | tar -C ~/Pictures -xf -
  ```

  The files land in `~/Pictures/pictures` on the host.

If Gazebo or the MAVProxy map cannot open a window, see [Troubleshooting](#troubleshooting).

## Run natively on Ubuntu 26.04

On an Ubuntu 26.04 machine (amd64 or arm64) the simulator runs without containers, and Gazebo opens its window on your own display. The steps follow the two Containerfiles and keep the paths that `setup.bash` expects (`~/fms/src/ardupilot`, `~/sim/ardupilot_gazebo`, `~/sim/build`). Gazebo Jetty comes from ROS 2 Lyrical (`ros-lyrical-ros-gz` and its `gz_*_vendor` packages): the OSRF repository has no `gz-jetty` for Ubuntu 26.04 on arm64. Sourcing `/opt/ros/lyrical/setup.bash` puts `gz` on `PATH` and gz-sim where CMake finds it; `setup.bash` does that for you when no ROS environment is active.

**1. ROS 2 Lyrical, Gazebo Jetty, MAVROS and the system packages**

```sh
sudo apt install -y software-properties-common curl && sudo add-apt-repository -y universe
V=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F tag_name | awk -F'"' '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/$V/ros2-apt-source_$V.resolute_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb && sudo apt update
sudo apt install -y ros-lyrical-desktop ros-dev-tools ros-lyrical-mavros ros-lyrical-ros-gz \
    rapidjson-dev libopencv-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
    gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl \
    python3-pip python3-tk python3-yaml python3-pytest default-jre-headless \
    python3-wxgtk4.0 python3-shapely python3-numpy python3-pil cmake build-essential git
sudo /opt/ros/lyrical/lib/mavros/install_geographiclib_datasets.sh
```

**2. JSBSim 1.3.3**

```sh
git clone --depth 1 --branch v1.3.3 https://github.com/JSBSim-Team/jsbsim.git /tmp/jsbsim
cmake -S /tmp/jsbsim -B /tmp/jsbsim/build -DCMAKE_BUILD_TYPE=Release -DBUILD_PYTHON_MODULE=OFF -DBUILD_DOCS=OFF
cmake --build /tmp/jsbsim/build --target JSBSim -j"$(nproc)"
sudo install -m 755 /tmp/jsbsim/build/src/JSBSim /usr/local/bin/JSBSim
```

**3. ArduPilot and the ArduPlane SITL.** The prerequisites script makes a Python venv, `~/venv-ardupilot`, and activates it from `~/.profile`.

```sh
mkdir -p ~/fms/src && cd ~/fms
vcs import --recursive --input <repository>/ros2/ros2.lyrical.repos src
DO_AP_STM_ENV=0 SKIP_AP_EXT_ENV=1 SKIP_AP_COV_ENV=1 DO_PYTHON_VENV_ENV=1 \
    src/ardupilot/Tools/environment_install/install-prereqs-ubuntu.sh -y
. ~/.profile
cd src/ardupilot && ./waf configure --board sitl && ./waf plane
```

The ArduPilot ROS 2 (DDS) build of the root Containerfile is optional: A3Sys talks to SITL over MAVLink (A3Sys-S runner) and MAVROS (FCS bridge).

**4. ArduPilot's Gazebo plugin**

```sh
source /opt/ros/lyrical/setup.bash
git clone --depth 1 https://github.com/ArduPilot/ardupilot_gazebo.git ~/sim/ardupilot_gazebo
cd ~/sim/ardupilot_gazebo && GZ_VERSION=jetty cmake -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build build -j"$(nproc)"
```

**5. Environment and run.** `run_gazebo.sh` builds the WigDynamics plugin on its first run.

```sh
echo 'source <repository>/simulator/setup.bash' >> ~/.bashrc && source ~/.bashrc
<repository>/simulator/scripts/run_gazebo.sh                          # wig_ship, land-water-air world
<repository>/simulator/scripts/run_gazebo.sh --world valle_gran_rey   # A-1 at Valle Gran Rey
```

To open a world with `gz sim` directly instead of through `run_gazebo.sh`, first source `setup.bash` (for `GZ_SIM_RESOURCE_PATH` and the plugin paths) and run `scripts/build_world_models.py` once: it generates the meshes of `vgr_port` and `ocean`, which `run_gazebo.sh` otherwise builds on its first start. On a machine without OpenGL 3.3 (many VMs), prefix the command with `LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=xcb`, which is what `--software-gl` does.

Then fly the mission from the MAVProxy prompt as in [Run with Gazebo](#run-with-gazebo), with the mission files under `<repository>/simulator/missions/`. Without a GPU, OpenGL falls back to software rendering and Gazebo is slow: add `--no-cameras`. The A3Sys-S scenarios run as in [Run the A3Sys-S scenarios](#run-the-a3sys-s-scenarios), with `A3SYS_REPO=<repository>`; for the A3Sys ROS packages, see [`lyrical_pkg/README.md`](../lyrical_pkg/README.md).

## Run with Gazebo

In the container:

```sh
oper@airship-sim $ ~/simulator/scripts/run_gazebo.sh
```

The script builds the plugin the first time it runs. It then starts Gazebo with the world, already running, and starts ArduPlane SITL with MAVProxy (console and map) in the terminal. The craft floats at the world origin, pointing east. Fly the circuit of this world from the MAVProxy prompt (at Valle Gran Rey, use `vgr_circuit` instead: see below):

```
wp load /home/oper/simulator/missions/ige_circuit.waypoints
mode auto
arm throttle
```

The craft accelerates on the water and lifts off at about 23 m/s. It then flies a 6 km circuit at 1.5 m and 20 m/s, banking at most 12° so that the endplate floats stay clear of the water. It lands on the water on a long straight final and disarms once it has slowed down. In Gazebo, right-click `wig_ship` and choose **Follow** to keep the camera on the craft. Quitting MAVProxy (Ctrl-C, or `exit` at its prompt) also stops Gazebo.

Without windows: `scripts/run_gazebo.sh --headless`. Any extra arguments go to `sim_vehicle.py`, for example `--out udp:192.168.1.10:14550`.

### Other aircraft and worlds: the A-1 at Valle Gran Rey

`run_gazebo.sh` also takes `--aircraft` and `--world`. Without them it runs `wig_ship` in `wig_land_water_air`, as above.

| Option | Values |
|---|---|
| `--aircraft` | `wig_ship`, or `A-1` (alias `a1`): the A-1_Enhanced airframe on the `wig_ship` physics, with cameras, lidars, radar and GNSS |
| `--world` | `wig_land_water_air`, or `valle_gran_rey`: the Valle Gran Rey port world of the A-1 team (La Gomera), on calm water, with the real coast and harbour, and three vessels. Its default aircraft is `A-1` |

```sh
oper@airship-sim $ ~/simulator/scripts/run_gazebo.sh --world valle_gran_rey             # A-1 at Valle Gran Rey
oper@airship-sim $ ~/simulator/scripts/run_gazebo.sh --aircraft A-1                      # A-1 in the land-water-air world
```

At Valle Gran Rey, fly its own circuit from the MAVProxy prompt:

```
wp load /home/oper/simulator/missions/vgr_circuit.waypoints
mode auto
arm throttle
```

A mission file holds absolute latitudes and longitudes, so it only fits the world it was written for. `ige_circuit` is at 43.5 N, 3.8 W, the home of `wig_land_water_air`. Loaded at Valle Gran Rey (28.08 N, 17.33 W), its first waypoint is some 2000 km away to the north-east, and the craft turns north after take-off and runs into the coast by the harbour.

The A-1 gives ArduPilot a height above the water from its altitude lidar. The first start of this world generates the terrain, harbour and ocean meshes from the data in `gazebo/models/vgr_port/data` (a few seconds). Its sensors publish on the topics of `A-1/A-1_Enhanced/harmonic/config/a1_bridge.yaml`, ready for a `ros_gz` bridge. [A-1/README.md](A-1/README.md) describes the craft, the port and how they were tested.

## Run with JSBSim

```sh
oper@airship-sim $ ~/simulator/scripts/run_jsbsim.sh
```

ArduPilot SITL starts JSBSim itself, with the model `jsbsim/aircraft/WIG`. JSBSim runs in a copy of `jsbsim/` under `~/sim/run/jsbsim`, because SITL writes its start-up files there. Fly it with the same MAVProxy commands. There is no land and no 3D view: the water is everywhere.

## Fly a mission without MAVProxy commands

`scripts/fly_mission.py` waits for a GPS fix, uploads the mission, arms in AUTO, prints height, ground speed, throttle and attitude once a second, and exits with 0 once the craft has flown and disarmed. It works with either backend:

```sh
oper@airship-sim $ ~/simulator/scripts/fly_mission.py                              # through MAVProxy (UDP 14551)
oper@airship-sim $ ~/simulator/scripts/fly_mission.py --connect tcp:127.0.0.1:5760  # straight to SITL (--no-mavproxy)
```

## Connect a ground station, MAVROS or A3Sys

MAVProxy forwards MAVLink to UDP 14550 and 14551 on localhost:

- **QGroundControl or Mission Planner:** UDP connection to `127.0.0.1:14550`.
- **MAVROS** (as in `ros_pkg/launch/sim_launch.py`): `fcu_url:=udp://0.0.0.0:14550@`. The A3Sys FCS bridge (`a3sys_airship/fcs_bridge.py`) reads `/mavros/state`, `/mavros/battery` and `/mavros/timesync_status`.
- **ROS 2 topics from Gazebo** (joint states, poses) need the `ros_gz` bridge, which for Lyrical is built against Jetty and released as `ros-lyrical-ros-gz`. The image does not install it.

## Run the A3Sys-S scenarios

The scenarios developed in detail on A3Sys-S (S8, S12, S17 and two variants of S17) run headless on JSBSim, in a hybrid form. ArduPlane SITL is the flight controller: its mode, mission, failsafes and sensor health are real. The A-1 mockups of `a3sys_airship_mockups` stand in for the rest of the FMS. The runner is `a3sys_airship_mockups.sil`. It acts as the GCS on port 5760 through an emulated radio link, and as the companion computer on port 5762. It runs A3Sys in the same process, on the SITL clock. D7.2 Appendix B reports the results.

| Scenario | Levels | What happens |
|---|---|---|
| S8 | L1, L5 | The GCS link degrades beyond 600 m and is lost beyond 1100 m from home; the ArduPlane GCS failsafe (`FS_LONG_TIMEOUT` 30 s) |
| S12 | L1, L5 | The battery drops to 32 % in cruise; the mockup energy model drives the SITL battery monitor, so the ArduPlane battery failsafe (`BATT_LOW_MAH`, 15 %) is real |
| S17 | L1, L3, L4, L5 | Laser altimeter and LiDAR lost: GNSS/barometric height |
| S17f | L5 | As S17, and the FMS air data lost: height from the FCS sensors, whose health is read from `SYS_STATUS` |
| S17b | L5 | As S17f, then one barometer of the FCS fails in SITL (`SIM_BARO_DISABLE=1`): no alternative left |

The A3Sys repository must be at `~/airship_a3sys` in the container (or set `A3SYS_REPO`), so mount it alongside `simulator/`. Every run starts a fresh SITL. In the container:

```sh
SITL_SPEEDUP=4 scripts/run_a3sys_s.sh 5 ~/runs/s12_L5 --scenario S12   # one run
SITL_SPEEDUP=4 scripts/run_a3sys_s_all.sh ~/runs/all                     # every scenario at its levels (~30 min)
```

Each run writes `summary.json` (decisions, FCS failsafes, detection latency, checks), `trajectory.csv`, the A3Sys log `a3sys_log.jsonl` and the SITL output. `run_a3sys_s_all.sh` writes a PASS/FAIL table to `results.txt`. A3Sys runs on the SITL clock, so `SITL_SPEEDUP` does not change the results.

## The craft

| Item | Value |
|---|---|
| Hull | 3.8 × 0.6 × 0.45 m planing hull; it floats about 4 cm deep |
| Wing | 5.5 m span, 1 m chord (aspect ratio 5.5), low on the hull, endplate floats at the tips |
| Tail | T-tail: the horizontal tail is about 1 m above the wing, out of ground effect; elevator and rudder |
| Mass | 91.1 kg, as measured in D8.3 (Gazebo: 89.3 kg hull, plus control surfaces and propellers) |
| Propulsion | Two electric pushers. Gazebo: up to 240 N each, commanded by the throttle. JSBSim: 7 kW motors with 0.75 m propellers. The A-1 water-jet unit is not modelled |
| Controls (ArduPlane outputs) | SERVO1 ailerons, SERVO2 elevator, SERVO3 throttle, SERVO4 rudder |

**Ground effect.** The induced drag of the wing falls with height h above the water by the McCormick factor φ = (16 h/b)² / (1 + (16 h/b)²). The lift slope grows to that of a wing of aspect ratio AR/φ (Helmbold). At the cruise height of 1.5 m (h/b ≈ 0.27) the gain is small. Below 0.5 m it is about 10–40 %. Gazebo computes this in the plugin at each wing half. JSBSim uses tables over `aero/h_b-mac-ft`.

**Water.** The models are not the same in the two simulators:

- **Gazebo:** buoyancy is computed from four displacement boxes (hull, floats, wing), so heel and trim produce righting moments. Above that come hull resistance along and across the hull, planing lift that grows with speed, and heave and rotational damping.
- **JSBSim:** JSBSim has no water. Springs on the keel and floats stand in for the hydrostatic stiffness of the hull. Their compression is the immersion, and the same resistance and planing-lift formulas use it.

**Why not Gazebo's LiftDrag?** Gazebo's LiftDrag system produced large spurious forces on a craft resting or bobbing on the water, where the airflow is slow, vertical or sideways. The simulation blew up. The `WigDynamics` plugin therefore models the aerodynamic surfaces itself:

- lift and drag are linear up to the stall, with a flat-plate model beyond it;
- each control surface is a joint whose position the plugin reads;
- below 3 m/s of airspeed there is no aerodynamic force.

Buoyancy is computed in the same plugin.

## The world

`gazebo/worlds/wig_land_water_air.sdf`, x east, y north, water at z = 0:

| Medium | What is there |
|---|---|
| Water | A calm sea out to 3 km and a seabed 6 m down. The craft starts at (0, 0) |
| Land | A 40 m beach and slipway from y = 120 to 160 m (from 1 m under the water to 1 m above it), and land beyond, with a hangar and a windsock |
| Air | A pier at x = 60 m with its deck 0.8 m above the water (an obstacle at ground-effect height), an islet with a 20 m lighthouse at (600, −300), and buoys at the turns of the circuit |

The home location of SITL is the world origin, `WIG_HOME=43.5,-3.8,0,90`: a placeholder at sea off Santander, heading east. To move it, change `WIG_HOME` before running and `<spherical_coordinates>` in the world. The mission file uses coordinates relative to this home, so it would have to be regenerated too.

## What has been tested

I ran these tests headless in the `airship-sim` image, with `fly_mission.py` connected straight to SITL:

- **Gazebo:** the complete `ige_circuit` mission flies. The craft took off from the water in about 7 s and flew the circuit at 1.5 m and 20 m/s on 33 % throttle. It landed on the water with a sink rate of 0.6 m/s in the flare and disarmed automatically.
- **JSBSim:** take-off from water and the first legs of the circuit at 1.5 m and 20 m/s on about 20 % throttle. The whole mission was not run to the end.
- **At rest in Gazebo:** the craft floats steadily at the computed draft.

The Gazebo GUI, the MAVProxy map and console, and the connection to a ground station have not been tested: the test machine had no display.

## Known limitations

- **Balloon after lift-off.** The hull keeps its full waterplane while planing, so the elevator cannot rotate the craft at `TKOFF_ROTATE_SPD` (13 m/s). It unsticks at about 23 m/s with a lot of excess lift and climbs to 12–15 m before TECS brings it back to 1.5 m. Lowering the take-off pitch and capping the TECS pitch did not cure it. A stepped planing hull, wetted only aft of the step, is the physical fix.
- **No height-above-water sensor in ArduPilot.** SITL fills its simulated rangefinder only for ArduPilot's own physics models, not for the JSON (Gazebo) or JSBSim backends. So the TF02-i-like altimeter is disabled (`RNGFND1_TYPE 0`): ArduPlane holds height with barometer and GPS, and lands without a rangefinder. Adding `rng_1` to the JSON that the ArduPilotPlugin sends would fix this for Gazebo. The `A-1` aircraft does this: its altitude lidar is rangefinder 1 (`params/A-1-gazebo.parm`).
- **Landing point.** ArduPlane flares on the glide slope from the last waypoint, so the craft touches down a few hundred metres short of the LAND waypoint. On open water this does not matter.
- **Calm water only:** no waves, currents or wind. In Gazebo, ground effect is computed against sea level even over land.
- **Not modelled:** the water-jet unit and spray. The coefficients have not been validated against A-1.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Authorization required` or Gazebo does not open a window | On the host: `xhost +local:$HOSTNAME` (as for the development container). With X11 rather than Wayland, also mount `-v /tmp/.X11-unix:/tmp/.X11-unix` |
| `gz-sim-gui-client has stopped unexpectedly`; `gazebo.log` says `OpenGL 3.3 is not supported` and the GUI segfaults in Ogre | The GPU driver (often in a VM) does not offer OpenGL 3.3, which Ogre2 needs. The simulation keeps running; only the window is lost. Run `scripts/run_gazebo.sh --software-gl` (Mesa llvmpipe, slower; add `--no-cameras`), or `--gui-engine ogre` (Ogre 1), or both. `glxinfo -B` (package `mesa-utils`) shows the OpenGL version you have |
| `wxpython needs to be >=4.2.1 on Python >=3.10. Cannot show GUI` | wxPython is missing for the Python that runs MAVProxy. MAVProxy still works at its prompt, without console and map. Install `python3-wxgtk4.0` (Ubuntu 26.04 ships 4.2.4); the ArduPilot venv sees it |
| `mavproxy.py: No such file or directory` | The ArduPilot venv is not on `PATH`. `setup.bash` adds `~/venv-ardupilot/bin` when it exists; otherwise `pip install MAVProxy` in the venv |
| A new run shows an old world, or SITL connects to the wrong Gazebo | A Gazebo server from an earlier run is still alive. Stop it with `pkill -f 'gz sim'` and start again |
| SITL keeps printing `Waiting for connection` | Gazebo is not running, is paused, or did not load the ArduPilotPlugin. Look at `~/sim/run/gazebo/gazebo.log` |
| `Unable to start JSBSim` | `JSBSim` is not in the PATH, or `jsbsim/aircraft/WIG` was not copied (`~/sim/run/jsbsim/aircraft`) |
| `Arm: Accels inconsistent` or `AHRS: waiting for home` | Normal for the first 10–20 s after start. `fly_mission.py` keeps trying to arm |
| A parameter change has no effect | The scripts pass `-w`, which wipes the stored parameters at each start, so the `.parm` files apply. Check that you edited the right file: common, `wig-gazebo` or `wig-jsbsim` |
