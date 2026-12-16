# ASLab-UPM - A3Sys v3 - A3Sys-M: A3Sys, mockups and console on one Linux laptop (BSD-3-Clause)
# Baseline: OpsCon v3.0 5.4 (Table 6), CO-10 (no network, hardware or simulator), S14.
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


# A-1 hints for the generic console's input fields
CONSOLE_HINTS = {
    'pre_approve_hint': 'power_cycle_altimeter switch_height_estimator reweight_detection_fusion',
    'scenario_hint': 'S8',
    'fault_hint': 'altimeter_loss',
    'fault_help': 'Mockup faults: altimeter_loss, altimeter_transient, gnss_degradation, fog, fog_dense,\n'
                  'sea_state_rise, thrust_shortfall, link_degradation, link_loss, link_restore, battery_drain,\n'
                  'battery_critical, eo_camera_loss. clear:<fault> removes one. Mock GCS: lower:GCS:1',
}


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('console', default_value='true', description='start the A3Sys Control Console'),
        DeclareLaunchArgument('scenario', default_value='', description='S1..S16 (see a3sys_airship_mockups.scenarios)'),
        DeclareLaunchArgument('seed', default_value='0'),
        DeclareLaunchArgument('log_dir', default_value=''),
        # CO-10: A3Sys-M keeps all ROS 2 traffic on the laptop.
        # ROS_LOCALHOST_ONLY is gone in Lyrical: limit discovery to this host instead.
        SetEnvironmentVariable('ROS_AUTOMATIC_DISCOVERY_RANGE', 'LOCALHOST'),
        Node(package='a3sys', executable='a3sys_core', name='a3sys_core', output='screen',
             parameters=[{'config_package': 'a3sys_airship', 'deployment': 'a3sys_m',
                          'log_dir': LaunchConfiguration('log_dir')}]),
        Node(package='a3sys_airship_mockups', executable='a3sys_airship_mockups', name='a3sys_airship_mockups',
             output='screen',
             parameters=[{'scenario': LaunchConfiguration('scenario'), 'seed': LaunchConfiguration('seed')}]),
        Node(package='a3sys_console', executable='a3sys_console', name='a3sys_console', output='screen',
             parameters=[CONSOLE_HINTS], condition=IfCondition(LaunchConfiguration('console'))),
    ])
