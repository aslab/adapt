# ASLab-UPM - A3Sys v3 - A3Sys-C on the FMS (HIL/ironbird bench or A-1) (BSD-3-Clause)
# Baseline: OpsCon v3.0 5.4 Tables 6 and 9. The console runs at the ground station
# (ros2 launch a3sys_console console.launch.py).
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('deployment', default_value='a3sys_c_a1', description='a3sys_c_a1 | a3sys_c_hil'),
        DeclareLaunchArgument('log_dir', default_value=''),
        Node(package='a3sys', executable='a3sys_core', name='a3sys_core', output='screen',
             parameters=[{'config_package': 'a3sys_airship', 'deployment': LaunchConfiguration('deployment'),
                          'log_dir': LaunchConfiguration('log_dir')}]),
        Node(package='a3sys_airship', executable='a3sys_fcs_bridge', name='a3sys_fcs_bridge', output='screen'),
    ])
