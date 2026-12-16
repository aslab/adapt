# ASLab-UPM - SAS v3 - generic launch of the SAS core (BSD-3-Clause)
# Baseline: OpsCon v3.0 5.4 - one package, deployment selected by its configuration (DP-01)
# The configuration items belong to an application package (e.g. sas_myrobot), e.g.
#   ros2 launch sas sas_core.launch.py config_package:=sas_myrobot deployment:=myrobot_m
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('config_package', description='application package holding config/ (e.g. sas_myrobot)'),
        DeclareLaunchArgument('deployment', description='deployment configuration in config/deployments/'),
        DeclareLaunchArgument('log_dir', default_value=''),
        Node(package='sas', executable='sas_core', name='sas_core', output='screen',
             parameters=[{'config_package': LaunchConfiguration('config_package'),
                          'deployment': LaunchConfiguration('deployment'),
                          'log_dir': LaunchConfiguration('log_dir')}]),
    ])
