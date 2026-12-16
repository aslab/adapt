# ASLab-UPM - A3Sys v3 - A3Sys-S: A3Sys over the A3Sys SIL simulator (BSD-3-Clause)
# Baseline: OpsCon v3.1 5.4 Table 6; the SIL (simulator/: ArduPlane SITL with Gazebo or JSBSim, FMS software)
# is started by its own launch files; this starts A3Sys and its FCS bridge.
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('log_dir', default_value=''),
        Node(package='a3sys', executable='a3sys_core', name='a3sys_core', output='screen',
             parameters=[{'config_package': 'a3sys_airship', 'deployment': 'a3sys_s',
                          'log_dir': LaunchConfiguration('log_dir')}]),
        Node(package='a3sys_airship', executable='a3sys_fcs_bridge', name='a3sys_fcs_bridge', output='screen'),
    ])
