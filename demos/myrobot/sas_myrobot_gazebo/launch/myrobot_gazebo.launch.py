# ASLab-UPM - SAS v3 - MyRobot in Gazebo: a Pioneer 2-AT in a mine gallery, Nav2, SAS and
# the console (BSD-3-Clause)
#
#   ros2 launch sas_myrobot_gazebo myrobot_gazebo.launch.py [software_gl:=true] [gui:=false]
#                                                             [rviz:=true] [scenario:=R2] ...
#
# Starts, on simulated time:
#   Gazebo Jetty with worlds/mine_gallery.sdf (the Pioneer 2-AT is in the world file)
#   ros_gz_bridge (config/bridge.yaml), the static transforms of the robot's sensors
#   pointcloud_to_laserscan: the camera's point cloud -> /camera/scan (design nav_camera)
#   Nav2 (nav2_bringup, map server + AMCL + navigation) with config/nav2_params.yaml
#   the robot software node (sas_myrobot_robot): LiDAR driver and PDU, /scan switch,
#       battery, diagnostics, mission manager, fault injection
#   the SAS core with MyRobot (deployment myrobot_m by default) and the SAS Control Console
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument, IncludeLaunchDescription,
                            OpaqueFunction, SetEnvironmentVariable)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

PKG = 'sas_myrobot_gazebo'

# MyRobot hints for the generic console's input fields (as in myrobot_m.launch.py)
CONSOLE_HINTS = {
    'pre_approve_hint': 'power_cycle_lidar use_camera_scan',
    'scenario_hint': 'R2',
    'fault_hint': 'lidar_zeros',
    'fault_help': 'Robot faults: lidar_zeros, lidar_transient, camera_loss, link_loss, link_restore,\n'
                  'battery_drain. clear:<fault> removes one, e.g. clear:lidar_zeros.',
}

# Sensor frames on the robot (model.sdf): base_footprint = base_link on the ground
STATIC_TF = {
    'base_link': ('base_footprint', [0.0, 0.0, 0.0]),
    'laser': ('base_link', [0.13, 0.0, 0.40]),
    'camera_link': ('base_link', [-0.105, 0.0, 0.60]),
    # Gazebo names a sensor's frame after the sensor when it does not read <frame_id> (SDF
    # before 1.12): keep these aliases so the scans and the point cloud transform either way
    'lidar': ('laser', [0.0, 0.0, 0.0]),
    'camera': ('camera_link', [0.0, 0.0, 0.0]),
}


def _truthy(context, name: str) -> bool:
    return LaunchConfiguration(name).perform(context).lower() in ('1', 'true', 'yes', 'on')


def _gazebo(context):
    """gz sim with the world: with or without its window, with software OpenGL if asked."""
    share = get_package_share_directory(PKG)
    world = LaunchConfiguration('world').perform(context) or os.path.join(share, 'worlds', 'mine_gallery.sdf')
    args = ['-r', '-v', LaunchConfiguration('gz_verbosity').perform(context)]
    if not _truthy(context, 'gui'):
        args = ['-s', '--headless-rendering'] + args      # the cameras and the LiDAR still render
    engine = LaunchConfiguration('gui_engine').perform(context)
    if engine:
        args = ['--render-engine-gui', engine] + args
    actions = []
    if _truthy(context, 'software_gl'):
        # Ogre2 needs OpenGL 3.3; Mesa's llvmpipe gives 4.5 in software, at a CPU cost
        actions += [SetEnvironmentVariable('LIBGL_ALWAYS_SOFTWARE', '1'),
                    SetEnvironmentVariable('GALLIUM_DRIVER', 'llvmpipe'),
                    SetEnvironmentVariable('QT_QPA_PLATFORM', 'xcb')]
    actions.append(IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('ros_gz_sim'), 'launch',
                                                   'gz_sim.launch.py')),
        launch_arguments={'gz_args': ' '.join(args + [world]), 'on_exit_shutdown': 'true'}.items()))
    return actions


def generate_launch_description():
    share = get_package_share_directory(PKG)
    sim_time = {'use_sim_time': True}
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('nav2_bringup'), 'launch',
                                                   'bringup_launch.py')),
        launch_arguments={
            'map': os.path.join(share, 'maps', 'mine_gallery.yaml'),
            'params_file': os.path.join(share, 'config', 'nav2_params.yaml'),
            'use_sim_time': 'True', 'autostart': 'True',
            'use_keepout_zones': 'False', 'use_speed_zones': 'False',
        }.items())
    static_tf = [
        Node(package='tf2_ros', executable='static_transform_publisher', name=f'tf_{child}', output='log',
             arguments=['--frame-id', parent, '--child-frame-id', child,
                        '--x', str(xyz[0]), '--y', str(xyz[1]), '--z', str(xyz[2])],
             parameters=[sim_time])
        for child, (parent, xyz) in STATIC_TF.items()]
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', description='open the Gazebo window'),
        DeclareLaunchArgument('software_gl', default_value='false',
                              description='render with Mesa llvmpipe and Qt on X11 (VM without OpenGL 3.3)'),
        DeclareLaunchArgument('gui_engine', default_value='',
                              description='render engine of the Gazebo window: ogre2 (default) or ogre'),
        DeclareLaunchArgument('gz_verbosity', default_value='2'),
        DeclareLaunchArgument('world', default_value='', description='SDF world (default: the mine gallery)'),
        DeclareLaunchArgument('rviz', default_value='false', description='open RViz with the Nav2 view'),
        DeclareLaunchArgument('console', default_value='true', description='start the SAS Control Console'),
        DeclareLaunchArgument('sas', default_value='true', description='start the SAS core'),
        DeclareLaunchArgument('deployment', default_value='myrobot_m', description='myrobot_m | myrobot_soi'),
        DeclareLaunchArgument('scenario', default_value='',
                              description='R1..R4: its faults at their times from the start of the patrol'),
        DeclareLaunchArgument('laps', default_value='2', description='laps of the patrol'),
        DeclareLaunchArgument('log_dir', default_value=''),
        # ROS_LOCALHOST_ONLY is gone in Lyrical: limit discovery to this host instead.
        SetEnvironmentVariable('ROS_AUTOMATIC_DISCOVERY_RANGE', 'LOCALHOST'),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(share, 'models')),
        OpaqueFunction(function=_gazebo),
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='ros_gz_bridge', output='log',
             parameters=[{'config_file': os.path.join(share, 'config', 'bridge.yaml')}, sim_time]),
        *static_tf,
        Node(package='pointcloud_to_laserscan', executable='pointcloud_to_laserscan_node',
             name='pointcloud_to_laserscan', output='log',
             remappings=[('cloud_in', '/camera/points'), ('scan', '/camera/scan')],
             parameters=[sim_time, {
                 'target_frame': 'base_link', 'transform_tolerance': 0.1,
                 'min_height': 0.10, 'max_height': 1.5,             # above the floor, below the roof
                 'angle_min': -0.76, 'angle_max': 0.76, 'angle_increment': 0.0087,
                 'scan_time': 0.2, 'range_min': 0.35, 'range_max': 8.0, 'use_inf': True}]),
        nav2,
        Node(package=PKG, executable='sas_myrobot_robot', name='sas_myrobot_robot', output='screen',
             parameters=[os.path.join(share, 'config', 'mission.yaml'), sim_time,
                         {'scenario': LaunchConfiguration('scenario'), 'laps': ParameterValue(LaunchConfiguration('laps'), value_type=int)}]),
        Node(package='sas', executable='sas_core', name='sas_core', output='screen',
             condition=IfCondition(LaunchConfiguration('sas')),
             parameters=[sim_time, {'config_package': 'sas_myrobot',
                                    'deployment': LaunchConfiguration('deployment'),
                                    'log_dir': LaunchConfiguration('log_dir')}]),
        Node(package='sas_console', executable='sas_console', name='sas_console', output='screen',
             parameters=[CONSOLE_HINTS], condition=IfCondition(LaunchConfiguration('console'))),
        Node(package='rviz2', executable='rviz2', name='rviz2', output='log',
             arguments=['-d', os.path.join(get_package_share_directory('nav2_bringup'), 'rviz',
                                           'nav2_default_view.rviz')],
             parameters=[sim_time], condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
