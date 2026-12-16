# AIRSHIP A1 — Gazebo models (Classic 11 and Harmonic)

- **Organisation:** ASLab - Autonomous Systems Laboratory, Universidad Politécnica de Madrid (UPM)
- **Project:** AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
- **System:** A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
- **File:** `simulator/A-1/A-1_Enhanced/README.md` - Gazebo Classic and Harmonic models of the A-1
- **Copyright:** © 2026 Universidad Politécnica de Madrid. BSD-3-Clause license. The A-1 team's source files keep their own terms.

Generated from the contents of `~/Desktop/A1`:

- **Geometry**: `A1_V10_Cosmetic.glb/.dae` (CAD, mm, Y-up), converted to metres, Z-up, X forward.
- **Sensors / plugins**: the `unit_sphere` model in `1762250678559_super.sdf` (Valle Gran Rey port world).
- **Appearance**: the field photos (Finland lake trials, La Gomera port), which give a white airframe with a double blue cheat-line running from the nose and up both canted fins; twin tractor nacelles beside the fuselage; a black sensor pod on the nose.

![preview](A1_preview.png)

## Contents

```
A1_gazebo/
├── classic/
│   ├── A1/            model.config, model.sdf (SDF 1.7, gazebo_ros plugins), meshes/A1_body.dae
│   └── worlds/a1_test.world
├── harmonic/
│   ├── A1/            model.config, model.sdf (SDF 1.10, gz-sensors), meshes/A1_body.dae
│   ├── worlds/a1_test.sdf
│   └── config/a1_bridge.yaml   (ros_gz_bridge to the same ROS 2 topic names)
├── tools/             scripts that regenerate everything from the CAD file
└── A1_preview.png
```

## Running

**Gazebo Classic 11 (ROS 2 + gazebo_ros_pkgs, velodyne_gazebo_plugins for the HDL-32E)**

```bash
export GAZEBO_MODEL_PATH=~/Desktop/A1/A1_gazebo/classic:$GAZEBO_MODEL_PATH
ros2 launch gazebo_ros gazebo.launch.py world:=$HOME/Desktop/A1/A1_gazebo/classic/worlds/a1_test.world
```

To use the model in the port world, swap the inline `unit_sphere` model for:

```xml
<include>
  <name>A1_plane</name>
  <uri>model://A1</uri>
  <pose>0 0 0.5 0 0 0</pose>   <!-- no more 1.57 roll: the mesh is already Z-up -->
</include>
```

**Gazebo Harmonic (gz-sim 8, ROS 2 Jazzy + ros_gz)**

```bash
export GZ_SIM_RESOURCE_PATH=~/Desktop/A1/A1_gazebo/harmonic:$GZ_SIM_RESOURCE_PATH
gz sim -r ~/Desktop/A1/A1_gazebo/harmonic/worlds/a1_test.sdf
ros2 run ros_gz_bridge parameter_bridge --ros-args \
     -p config_file:=$HOME/Desktop/A1/A1_gazebo/harmonic/config/a1_bridge.yaml
```

Teleporting the craft (the Harmonic equivalent of `/set_entity_state`, served by the UserCommands system in the world):

```bash
gz service -s /world/a1_test/set_pose --reqtype gz.msgs.Pose --reptype gz.msgs.Boolean \
  --timeout 300 --req 'name: "A1_plane", position: {x: 10, y: 0, z: 0.5}'
```

The Harmonic world needs these world systems: Physics, UserCommands, SceneBroadcaster, Sensors (ogre2) and NavSat. All are already in `a1_test.sdf`; copy them into any other world that uses the model.

## Frames and sensors

The model frame follows REP-103: X forward, Y left, Z up. Its origin is the CAD origin. The old world reached Z-up by rolling the whole model `+1.57` rad; the new files apply that same rotation (`p_new = Rx(90°)·p_old`) to every sensor link instead. Each sensor therefore keeps exactly the position and orientation it had before, and the data it produces is unchanged.

| Link | Pose in new model frame (x y z / rpy) | Where it lands on the craft | ROS 2 topic |
|---|---|---|---|
| `camera_link_FPV` | 1.7 0 0.23 / 0 0 0 | top of nose, looking forward | `/FPV/image_raw`, `/FPV/camera_info` |
| `lidar_link` (+ sensor pose) | 1.8 0 −0.1 / 1.5708 1.5708 0 | nose, 300×60 rays, 180°×10° | `/scan` (PointCloud2) |
| `altitude_lidar_link` | 0 0 −0.3 / π 0 0 | hull bottom, looking down | `/altitude_scan` (LaserScan) |
| `camera_left_link` | 0.5 0.86 −0.1 / 0 0 0 | left wing leading edge | `/wig_airship/left/image_raw` |
| `camera_right_link` | 0.5 −0.86 −0.1 / 0 0 0 | right wing leading edge | `/wig_airship/right/image_raw` |
| `gps_link` | 0 0 0.2 / 0 0 0 | fuselage | `/wig_airship/gps/data` |
| `radar_frame` | 2.0 0 0 / π 0 0 | nose tip, HDL-32E model | `/radar/radar_points2` |

Harmonic adds `/wig_airship/odom` (OdometryPublisher, ground truth) and link poses via PosePublisher.

## Changes from the old SDF, and points to check

1. **Free-floating links fixed.** `camera_link_FPV` (its joint was commented out) and `gps_link` had no joint. In Classic they were separate bodies that fell away from the plane. Both are now fixed to `link`.
2. **Stereo baseline mismatch.** The cameras sit at y = ±0.86 m, a 1.72 m baseline, but `hack_baseline` is 1.52. An old comment suggests ±0.76 was intended. I kept the poses as they were, so fix one value or the other.
3. **Two sensors are mounted upside-down**: the forward lidar (its frame Z axis points down, boresight +5° up) and the radar (rolled π). I preserved this so existing consumers see the same data. If it was unintended, the clean poses are `lidar_link: 1.8 0 -0.1 0 0.0873 0` (5° down) and `radar_frame: 2.0 0 0 0 0 0`.
4. **ROS 2 camera topics.** The ROS 2 `gazebo_ros_camera` ignores `~/out` remaps and `imageTopicName`/`image_topic_name`, so the topics are `<ns>/<camera_name>/image_raw`. The Harmonic bridge uses those same names. Check with `ros2 topic list` on your Classic setup and edit the yaml if they differ.
5. **`libgazebo_ros_state.so`** is a world plugin. It was removed from the model and is loaded in the Classic test world. Address the craft as `A1_plane` / `A1_plane::link`.
6. **Inertia is an estimate.** It keeps the 20 kg from the old file, spread as 60 % thin-shell airframe and 40 % payload box at x = 0.35 m. Resulting CoM ≈ (−0.21, 0, 0.12) m, Ixx ≈ 14.8, Iyy ≈ 25.7, Izz ≈ 37.1 kg·m². Replace with measured mass and CG. 20 kg is light for a 5.5 m span × 4.9 m craft.
7. **Collision** uses 7 boxes (fuselage, boom, two dihedral wing panels, two canted fins, T-tail stabiliser) instead of the old 1×0.1×1 m box.
8. **Cosmetic parts from the photos** are simple primitive visuals with no collision: nacelles, 2-blade props, the nose camera lens and the black nose sensor pod. They are not in the CAD. Their positions (nacelle axis at x 0.53–1.08 m, y ±0.62, z 0.18) were estimated from the photographs.
9. Gravity behaves as in the old model: the link is dynamic, so the craft only stays airborne while it is being teleported, or once lift/thrust is added. Next step for free flight: Classic `libLiftDragPlugin.so` / Harmonic `gz-sim-lift-drag-system` on each wing panel, plus thrust on the nacelles.
10. The Harmonic lidar `range/min` values were raised to the effective `min_distance` filters of the Classic plugins (0.2 m and 0.1 m), because gz-sensors has no separate filter.

## Regenerating

```bash
cd tools
pip install trimesh numpy scipy
python3 build_mesh.py                       # colour the CAD mesh  -> parts.pkl
python3 write_dae.py ../classic/A1/meshes/A1_body.dae
cp ../classic/A1/meshes/A1_body.dae ../harmonic/A1/meshes/
python3 gen_models.py                       # writes both model.sdf / model.config
```

`gen_models.py` holds a single spec (sensor poses, collision boxes, cosmetic parts, inertia) used to write both flavours, so edit it there.
