# ASLab-UPM - A3Sys v3 - MyRobot example on mockups: A3Sys, robot mockup and console (BSD-3-Clause)
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# MyRobot hints for the generic console's input fields
CONSOLE_HINTS = {
    'pre_approve_hint': 'power_cycle_lidar use_camera_scan',
    'scenario_hint': 'R2',
    'fault_hint': 'lidar_zeros',
    'fault_help': 'Mockup faults: lidar_zeros, lidar_transient, camera_loss, link_loss, link_restore,\n'
                  'battery_drain. clear:<fault> removes one, e.g. clear:lidar_zeros.',
}


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('console', default_value='true', description='start the A3Sys Control Console'),
        DeclareLaunchArgument('scenario', default_value='', description='R1..R4 (see a3sys_myrobot_mockups.scenarios)'),
        DeclareLaunchArgument('seed', default_value='0'),
        DeclareLaunchArgument('log_dir', default_value=''),
        # ROS_LOCALHOST_ONLY is gone in Lyrical: limit discovery to this host instead.
        SetEnvironmentVariable('ROS_AUTOMATIC_DISCOVERY_RANGE', 'LOCALHOST'),
        Node(package='a3sys', executable='a3sys_core', name='a3sys_core', output='screen',
             parameters=[{'config_package': 'a3sys_myrobot', 'deployment': 'myrobot_m',
                          'log_dir': LaunchConfiguration('log_dir')}]),
        Node(package='a3sys_myrobot_mockups', executable='a3sys_myrobot_mockups', name='a3sys_myrobot_mockups',
             output='screen',
             parameters=[{'scenario': LaunchConfiguration('scenario'), 'seed': LaunchConfiguration('seed')}]),
        Node(package='a3sys_console', executable='a3sys_console', name='a3sys_console', output='screen',
             parameters=[CONSOLE_HINTS], condition=IfCondition(LaunchConfiguration('console'))),
    ])
