# ASLab-UPM - A3Sys v3 - generic launch of the A3Sys core (BSD-3-Clause)
# Baseline: OpsCon v3.0 5.4 - one package, deployment selected by its configuration (DP-01)
# The configuration items belong to an application package (e.g. a3sys_myrobot), e.g.
#   ros2 launch a3sys a3sys_core.launch.py config_package:=a3sys_myrobot deployment:=myrobot_m
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('config_package', description='application package holding config/ (e.g. a3sys_myrobot)'),
        DeclareLaunchArgument('deployment', description='deployment configuration in config/deployments/'),
        DeclareLaunchArgument('log_dir', default_value=''),
        Node(package='a3sys', executable='a3sys_core', name='a3sys_core', output='screen',
             parameters=[{'config_package': LaunchConfiguration('config_package'),
                          'deployment': LaunchConfiguration('deployment'),
                          'log_dir': LaunchConfiguration('log_dir')}]),
    ])
