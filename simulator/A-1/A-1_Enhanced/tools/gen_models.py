#!/usr/bin/env python3
"""Generate the AIRSHIP A1 WIG model for Gazebo Classic (11) and Gazebo Harmonic (gz-sim 8).

Frame convention of the new model (REP-103): X forward (nose), Y left, Z up, metres.
Origin = origin of the A1_V10_Cosmetic CAD mesh (mm, Y-up) after rotation by +90 deg about X.
That is exactly the rotation the old world applied with <pose>0 0 0.5 1.57 0 0</pose>, so every
sensor keeps the same physical position and orientation it had in 1762250678559_super.sdf.
"""
import os, math, textwrap

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
NAME = 'A1'
MESH = 'model://A1/meshes/A1_body.dae'

# ---------------------------------------------------------------- inertial (estimate)
MASS = 20.0                                 # from the original SDF
COM = (-0.209, 0.0, 0.115)                  # 60 % shell structure + 40 % payload box at x=0.35
INERTIA = dict(ixx=14.831, ixy=-0.006, ixz=5.427, iyy=25.724, iyz=0.001, izz=37.144)

# ---------------------------------------------------------------- simplified collision
COLLISIONS = [  # name, (x y z r p y), box size
    ('fuselage_fwd', (0.75, 0, 0.01, 0, 0, 0), (2.30, 0.52, 0.62)),
    ('tail_boom',    (-1.40, 0, 0.12, 0, 0.17, 0), (2.00, 0.42, 0.36)),
    ('wing_left',    (0.166, 1.51, 0.01, 0.185, 0, 0), (0.72, 2.50, 0.10)),
    ('wing_right',   (0.166, -1.51, 0.01, -0.185, 0, 0), (0.72, 2.50, 0.10)),
    ('fin_left',     (-2.40, 0.33, 0.64, -0.41, 0, 0), (0.50, 0.04, 0.45)),
    ('fin_right',    (-2.40, -0.33, 0.64, 0.41, 0, 0), (0.50, 0.04, 0.45)),
    ('h_stabilizer', (-2.62, 0, 0.873, 0, 0, 0), (0.60, 2.44, 0.05)),
]

# ---------------------------------------------------------------- cosmetic parts seen in photos,
# not present in the CAD mesh (positions estimated from the photographs)
WHITE = (0.92, 0.93, 0.94); BLACK = (0.03, 0.03, 0.03); GREY = (0.55, 0.56, 0.58)
COSMETIC = []
for side, s in (('left', 1), ('right', -1)):
    y = 0.62 * s
    COSMETIC += [
        (f'nacelle_{side}', (0.80, y, 0.18, 0, math.pi / 2, 0), ('cylinder', 0.075, 0.55), WHITE),
        (f'nacelle_{side}_nose', (1.075, y, 0.18, 0, 0, 0), ('sphere', 0.075), WHITE),
        (f'nacelle_{side}_lens', (1.145, y, 0.18, 0, math.pi / 2, 0), ('cylinder', 0.025, 0.012), BLACK),
        (f'pylon_{side}', (0.78, 0.44 * s, 0.17, 0, 0, 0), ('box', 0.30, 0.30, 0.025), WHITE),
        (f'spinner_{side}', (0.99, y, 0.18, 0, math.pi / 2, 0), ('cylinder', 0.035, 0.05), GREY),
        (f'propeller_{side}', (0.985, y, 0.18, 0.6 * s, 0, 0), ('box', 0.012, 0.56, 0.045), BLACK),
    ]
COSMETIC.append(('nose_sensor_pod', (1.45, 0, 0.30, 0, 0, 0), ('box', 0.22, 0.17, 0.07), BLACK))


def f(v):
    s = f'{v:.6f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def pose(p):
    return '<pose>' + ' '.join(f(v) for v in p) + '</pose>'


def geom(g):
    if g[0] == 'box':
        return f'<box><size>{f(g[1])} {f(g[2])} {f(g[3])}</size></box>'
    if g[0] == 'cylinder':
        return f'<cylinder><radius>{f(g[1])}</radius><length>{f(g[2])}</length></cylinder>'
    if g[0] == 'sphere':
        return f'<sphere><radius>{f(g[1])}</radius></sphere>'


def mat(rgb):
    a = tuple(c * 0.8 for c in rgb)
    return (f'<material><ambient>{f(a[0])} {f(a[1])} {f(a[2])} 1</ambient>'
            f'<diffuse>{f(rgb[0])} {f(rgb[1])} {f(rgb[2])} 1</diffuse>'
            f'<specular>0.2 0.2 0.2 1</specular></material>')


def tiny_inertial():
    return ('<inertial><mass>0.001</mass><inertia><ixx>1e-6</ixx><ixy>0</ixy><ixz>0</ixz>'
            '<iyy>1e-6</iyy><iyz>0</iyz><izz>1e-6</izz></inertia></inertial>')


def base_link():
    I = INERTIA
    out = [f'''    <link name="link">
      <inertial>
        {pose(COM + (0, 0, 0))}
        <mass>{f(MASS)}</mass>
        <inertia><ixx>{f(I['ixx'])}</ixx><ixy>{f(I['ixy'])}</ixy><ixz>{f(I['ixz'])}</ixz><iyy>{f(I['iyy'])}</iyy><iyz>{f(I['iyz'])}</iyz><izz>{f(I['izz'])}</izz></inertia>
      </inertial>
      <visual name="body_visual">
        <geometry><mesh><uri>{MESH}</uri></mesh></geometry>
      </visual>''']
    for n, p, g, c in COSMETIC:
        out.append(f'      <visual name="{n}_visual">{pose(p)}<geometry>{geom(g)}</geometry>{mat(c)}</visual>')
    for n, p, s in COLLISIONS:
        out.append(f'      <collision name="{n}_collision">{pose(p)}<geometry>{geom(("box",) + s)}</geometry></collision>')
    out.append('    </link>')
    return '\n'.join(out)


def joint(child):
    return (f'    <joint name="{child}_joint" type="fixed"><parent>link</parent>'
            f'<child>{child}</child></joint>')


# ------------------------------------------------------------------ sensor links
# link poses converted from the old Y-up model frame: p_new = Rx(90) p_old, R_new = Rx(90) R_old
L = {
    'camera_link_FPV':     (1.7, 0, 0.23, 0, 0, 0),
    'lidar_link':          (1.8, 0, -0.1, 1.570796, 1.570796, 0),
    'altitude_lidar_link': (0, 0, -0.3, math.pi, 0, 0),
    'camera_left_link':    (0.5, 0.86, -0.1, 0, 0, 0),
    'camera_right_link':   (0.5, -0.86, -0.1, 0, 0, 0),
    'gps_link':            (0, 0, 0.2, 0, 0, 0),
    'radar_frame':         (2.0, 0, 0, math.pi, 0, 0),
}
VIS = {  # small marker visuals as in the original file
    'camera_link_FPV': (('box', 0.02, 0.02, 0.02), 'Black', (0.05, 0.05, 0.05)),
    'lidar_link': (('cylinder', 0.006, 0.05), 'Orange', (1, 0.5, 0)),
    'altitude_lidar_link': (('cylinder', 0.1, 0.05), 'Red', (0.8, 0.05, 0.05)),
    'camera_left_link': (('box', 0.025, 0.025, 0.025), 'Red', (0.8, 0.05, 0.05)),
    'camera_right_link': (('box', 0.025, 0.025, 0.025), 'Green', (0.05, 0.7, 0.05)),
    'gps_link': (('box', 0.02, 0.02, 0.01), 'Grey', (0.5, 0.5, 0.5)),
    'radar_frame': (('box', 0.0098, 0.0472, 0.025), 'SkyBlue', (0.5, 0.8, 1.0)),
}


def sensor_link(name, sensor_xml, classic):
    g, script, rgb = VIS[name]
    m = (f'<material><script><uri>file://media/materials/scripts/gazebo.material</uri>'
         f'<name>Gazebo/{script}</name></script></material>') if classic else mat(rgb)
    return (f'    <link name="{name}">\n      {pose(L[name])}\n      {tiny_inertial()}\n'
            f'      <visual name="{name}_visual"><geometry>{geom(g)}</geometry>{m}</visual>\n'
            + textwrap.indent(sensor_xml.strip('\n'), '      ') + '\n    </link>\n' + joint(name))


# ---------- Gazebo Classic sensor blocks (plugins/topics kept as in the original world)
C_SENS = {
'camera_link_FPV': '''
<sensor type="camera" name="cameraFPV">
  <update_rate>30.0</update_rate>
  <camera name="FPV">
    <horizontal_fov>1.3962634</horizontal_fov>
    <image><width>800</width><height>800</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>700</far></clip>
    <noise><type>gaussian</type><mean>0.0</mean><stddev>0.007</stddev></noise>
  </camera>
  <plugin name="camera_controller_FPV" filename="libgazebo_ros_camera.so">
    <ros><namespace>/</namespace><remapping>~/out:=image_raw_FPV</remapping></ros>
    <camera_name>FPV</camera_name>
    <frame_name>camera_link_FPV</frame_name>
    <hack_baseline>0.07</hack_baseline>
  </plugin>
</sensor>''',
'lidar_link': '''
<sensor name="laser" type="ray">
  <pose>0 0 0 1.57079633 0 1.65806</pose>
  <always_on>1</always_on>
  <update_rate>20</update_rate>
  <visualize>false</visualize>
  <ray>
    <scan>
      <horizontal><samples>300</samples><resolution>1</resolution><min_angle>-1.5708</min_angle><max_angle>1.5708</max_angle></horizontal>
      <vertical><samples>60</samples><resolution>1</resolution><min_angle>-0.0872665</min_angle><max_angle>0.0872665</max_angle></vertical>
    </scan>
    <range><min>0.06</min><max>250</max><resolution>0.01</resolution></range>
    <noise><type>gaussian</type><mean>0.0</mean><stddev>0.02</stddev></noise>
  </ray>
  <plugin name="LaserPlugin" filename="libgazebo_ros_ray_sensor.so">
    <ros><namespace>/</namespace><remapping>~/out:=scan</remapping></ros>
    <min_distance>0.2</min_distance>
    <max_distance>250.0</max_distance>
    <output_type>sensor_msgs/PointCloud2</output_type>
    <frame_name>lidar_link</frame_name>
  </plugin>
</sensor>''',
'altitude_lidar_link': '''
<sensor name="alt_laser" type="ray">
  <pose>0 0 0.03 0 -1.570796 0</pose>
  <always_on>1</always_on>
  <update_rate>20</update_rate>
  <visualize>true</visualize>
  <ray>
    <scan>
      <horizontal><samples>640</samples><resolution>1</resolution><min_angle>-0.0523599</min_angle><max_angle>0.0523599</max_angle></horizontal>
      <vertical><samples>1</samples><resolution>1</resolution><min_angle>0</min_angle><max_angle>0</max_angle></vertical>
    </scan>
    <range><min>0.08</min><max>30.0</max><resolution>0.01</resolution></range>
    <noise><type>gaussian</type><mean>0.0</mean><stddev>0.02</stddev></noise>
  </ray>
  <plugin name="AltitudeLaserPlugin" filename="libgazebo_ros_ray_sensor.so">
    <ros><namespace>/</namespace><remapping>~/out:=altitude_scan</remapping></ros>
    <min_distance>0.1</min_distance>
    <max_distance>100.0</max_distance>
    <output_type>sensor_msgs/LaserScan</output_type>
    <frame_name>altitude_lidar_link</frame_name>
  </plugin>
</sensor>''',
'camera_left_link': '''
<sensor name="left_camera_sensor" type="camera">
  <always_on>true</always_on>
  <update_rate>30</update_rate>
  <camera>
    <horizontal_fov>1.3962634</horizontal_fov>
    <image><width>2464</width><height>2056</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>100</far></clip>
  </camera>
  <plugin name="left_camera_plugin" filename="libgazebo_ros_camera.so">
    <ros><namespace>wig_airship</namespace></ros>
    <camera_name>left</camera_name>
    <frame_name>camera_left_link</frame_name>
  </plugin>
</sensor>''',
'camera_right_link': '''
<sensor name="right_camera_sensor" type="camera">
  <always_on>true</always_on>
  <update_rate>30</update_rate>
  <camera>
    <horizontal_fov>1.3962634</horizontal_fov>
    <image><width>2464</width><height>2056</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>100</far></clip>
  </camera>
  <plugin name="right_camera_plugin" filename="libgazebo_ros_camera.so">
    <ros><namespace>wig_airship</namespace></ros>
    <camera_name>right</camera_name>
    <frame_name>camera_right_link</frame_name>
    <hack_baseline>1.52</hack_baseline>
  </plugin>
</sensor>''',
'gps_link': '''
<sensor name="gps_sensor" type="gps">
  <always_on>true</always_on>
  <update_rate>10.0</update_rate>
  <plugin name="gps_controller" filename="libgazebo_ros_gps_sensor.so">
    <ros><namespace>/wig_airship</namespace><remapping>~/out:=gps/data</remapping></ros>
    <frame_name>gps_link</frame_name>
  </plugin>
</sensor>''',
'radar_frame': '''
<sensor name="velodyne2-HDL32E" type="ray">
  <visualize>false</visualize>
  <update_rate>10</update_rate>
  <always_on>1</always_on>
  <ray>
    <scan>
      <horizontal><samples>220</samples><resolution>1</resolution><min_angle>-0.872665</min_angle><max_angle>0.872665</max_angle></horizontal>
      <vertical><samples>32</samples><resolution>1</resolution><min_angle>-0.0349066</min_angle><max_angle>0.0349066</max_angle></vertical>
    </scan>
    <range><min>0.2</min><max>1500.0</max><resolution>0.001</resolution></range>
    <noise><type>gaussian</type><mean>0.008</mean><stddev>0.0</stddev></noise>
  </ray>
  <plugin name="gazebo_ros_laser_controller" filename="libgazebo_ros_velodyne_laser.so">
    <ros><namespace>/radar</namespace><remapping>~/out:=radar_points2</remapping></ros>
    <frame_name>radar_frame</frame_name>
    <organize_cloud>false</organize_cloud>
    <min_range>0.2</min_range>
    <max_range>1500.0</max_range>
    <gaussian_noise>0.008</gaussian_noise>
  </plugin>
</sensor>''',
}

# ---------- Gazebo Harmonic sensor blocks (gz-sensors; bridged to the same ROS names, see a1_bridge.yaml)
H_SENS = {
'camera_link_FPV': '''
<sensor type="camera" name="cameraFPV">
  <always_on>true</always_on>
  <update_rate>30</update_rate>
  <topic>FPV/image_raw</topic>
  <gz_frame_id>camera_link_FPV</gz_frame_id>
  <camera name="FPV">
    <camera_info_topic>FPV/camera_info</camera_info_topic>
    <horizontal_fov>1.3962634</horizontal_fov>
    <image><width>800</width><height>800</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>700</far></clip>
    <noise><type>gaussian</type><mean>0.0</mean><stddev>0.007</stddev></noise>
  </camera>
</sensor>''',
'lidar_link': '''
<sensor name="laser" type="gpu_lidar">
  <pose>0 0 0 1.57079633 0 1.65806</pose>
  <always_on>true</always_on>
  <update_rate>20</update_rate>
  <visualize>false</visualize>
  <topic>scan_raw</topic>
  <gz_frame_id>lidar_link</gz_frame_id>
  <lidar>
    <scan>
      <horizontal><samples>300</samples><resolution>1</resolution><min_angle>-1.5708</min_angle><max_angle>1.5708</max_angle></horizontal>
      <vertical><samples>60</samples><resolution>1</resolution><min_angle>-0.0872665</min_angle><max_angle>0.0872665</max_angle></vertical>
    </scan>
    <range><min>0.2</min><max>250</max><resolution>0.01</resolution></range>
    <noise><type>gaussian</type><mean>0.0</mean><stddev>0.02</stddev></noise>
  </lidar>
</sensor>''',
'altitude_lidar_link': '''
<sensor name="alt_laser" type="gpu_lidar">
  <pose>0 0 0.03 0 -1.570796 0</pose>
  <always_on>true</always_on>
  <update_rate>20</update_rate>
  <visualize>true</visualize>
  <topic>altitude_scan</topic>
  <gz_frame_id>altitude_lidar_link</gz_frame_id>
  <lidar>
    <scan>
      <horizontal><samples>640</samples><resolution>1</resolution><min_angle>-0.0523599</min_angle><max_angle>0.0523599</max_angle></horizontal>
      <vertical><samples>1</samples><resolution>1</resolution><min_angle>0</min_angle><max_angle>0</max_angle></vertical>
    </scan>
    <range><min>0.1</min><max>30.0</max><resolution>0.01</resolution></range>
    <noise><type>gaussian</type><mean>0.0</mean><stddev>0.02</stddev></noise>
  </lidar>
</sensor>''',
'camera_left_link': '''
<sensor name="left_camera_sensor" type="camera">
  <always_on>true</always_on>
  <update_rate>30</update_rate>
  <topic>wig_airship/left/image_raw</topic>
  <gz_frame_id>camera_left_link</gz_frame_id>
  <camera name="left">
    <camera_info_topic>wig_airship/left/camera_info</camera_info_topic>
    <horizontal_fov>1.3962634</horizontal_fov>
    <image><width>2464</width><height>2056</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>100</far></clip>
  </camera>
</sensor>''',
'camera_right_link': '''
<sensor name="right_camera_sensor" type="camera">
  <always_on>true</always_on>
  <update_rate>30</update_rate>
  <topic>wig_airship/right/image_raw</topic>
  <gz_frame_id>camera_right_link</gz_frame_id>
  <camera name="right">
    <camera_info_topic>wig_airship/right/camera_info</camera_info_topic>
    <horizontal_fov>1.3962634</horizontal_fov>
    <image><width>2464</width><height>2056</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>100</far></clip>
  </camera>
</sensor>''',
'gps_link': '''
<sensor name="gps_sensor" type="navsat">
  <always_on>true</always_on>
  <update_rate>10</update_rate>
  <topic>wig_airship/gps/data</topic>
  <gz_frame_id>gps_link</gz_frame_id>
</sensor>''',
'radar_frame': '''
<sensor name="velodyne2-HDL32E" type="gpu_lidar">
  <always_on>true</always_on>
  <update_rate>10</update_rate>
  <visualize>false</visualize>
  <topic>radar/radar_scan</topic>
  <gz_frame_id>radar_frame</gz_frame_id>
  <lidar>
    <scan>
      <horizontal><samples>220</samples><resolution>1</resolution><min_angle>-0.872665</min_angle><max_angle>0.872665</max_angle></horizontal>
      <vertical><samples>32</samples><resolution>1</resolution><min_angle>-0.0349066</min_angle><max_angle>0.0349066</max_angle></vertical>
    </scan>
    <range><min>0.2</min><max>1500.0</max><resolution>0.001</resolution></range>
    <noise><type>gaussian</type><mean>0.008</mean><stddev>0.0</stddev></noise>
  </lidar>
</sensor>''',
}

HEADER = '''<?xml version="1.0"?>
<!--
  AIRSHIP A1 Wing-In-Ground UAV - {flavour}
  Generated from A1_V10_Cosmetic (CAD) + 1762250678559_super.sdf (sensors) + field photographs.
  Frame: X forward (nose), Y left, Z up, metres. Origin = CAD origin (keeps all sensor poses of the old world).
  Mass/inertia: estimate (20 kg as in the old file; 60 % shell structure, 40 % payload box at x=0.35). Replace with measured values.
  Nacelles, propellers and nose sensor pod are cosmetic primitives placed from the photos (not in the CAD).
-->
<sdf version="{ver}">
  <model name="{name}">
    <static>false</static>
    <self_collide>false</self_collide>
'''

HARMONIC_PLUGINS = '''
    <!-- Ground-truth state (replaces reading the pose through gazebo_ros_state) -->
    <plugin filename="gz-sim-odometry-publisher-system" name="gz::sim::systems::OdometryPublisher">
      <odom_frame>odom</odom_frame>
      <robot_base_frame>link</robot_base_frame>
      <odom_publish_frequency>50</odom_publish_frequency>
      <odom_topic>wig_airship/odom</odom_topic>
      <dimensions>3</dimensions>
    </plugin>
    <plugin filename="gz-sim-pose-publisher-system" name="gz::sim::systems::PosePublisher">
      <publish_link_pose>true</publish_link_pose>
      <publish_sensor_pose>false</publish_sensor_pose>
      <publish_nested_model_pose>false</publish_nested_model_pose>
      <use_pose_vector_msg>true</use_pose_vector_msg>
      <static_publisher>true</static_publisher>
      <static_update_frequency>1</static_update_frequency>
    </plugin>
'''

CLASSIC_NOTE = '''
    <!-- libgazebo_ros_state.so is a WORLD plugin: load it in the world (see worlds/a1_test.world),
         then move this model with /set_entity_state using entity name of the include (e.g. A1_plane::link). -->
'''


def model_sdf(classic):
    parts = [HEADER.format(flavour='Gazebo Classic 11 / gazebo_ros_pkgs (ROS 2)' if classic else
                           'Gazebo Harmonic (gz-sim 8) / ros_gz', ver='1.7' if classic else '1.10', name=NAME),
             base_link()]
    sens = C_SENS if classic else H_SENS
    for n in L:
        parts.append(sensor_link(n, sens[n], classic))
    parts.append(CLASSIC_NOTE if classic else HARMONIC_PLUGINS)
    parts.append('  </model>\n</sdf>\n')
    return '\n'.join(parts)


def model_config(classic):
    ver = '1.7' if classic else '1.10'
    return f'''<?xml version="1.0"?>
<model>
  <name>{NAME}</name>
  <version>1.0</version>
  <sdf version="{ver}">model.sdf</sdf>
  <author>
    <name>ASLab - Universidad Politecnica de Madrid</name>
  </author>
  <description>
    AIRSHIP A1 Wing-In-Ground (WIG) unmanned vehicle for {'Gazebo Classic 11' if classic else 'Gazebo Harmonic'}.
    Visual mesh from A1_V10_Cosmetic, coloured after field photos (white airframe, double blue cheat-line).
    Sensors: FPV camera, forward lidar, altitude lidar, stereo cameras, GPS, HDL-32E radar/lidar.
  </description>
</model>
'''


if __name__ == '__main__':
    for flav, classic in (('classic', True), ('harmonic', False)):
        d = os.path.join(OUT, flav, NAME)
        os.makedirs(os.path.join(d, 'meshes'), exist_ok=True)
        open(os.path.join(d, 'model.sdf'), 'w').write(model_sdf(classic))
        open(os.path.join(d, 'model.config'), 'w').write(model_config(classic))
        print('wrote', d)
