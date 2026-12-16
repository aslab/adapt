# ASLab-UPM - A3Sys v3 - MyRobot example: A3Sys core on the robot (BSD-3-Clause)
# The robot's own software (Nav2, drivers, diagnostics, the effect-point servers) is started
# separately; the console runs on the operator station (ros2 launch a3sys_console console.launch.py).
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('deployment', default_value='myrobot_soi', description='myrobot_m | myrobot_soi'),
        DeclareLaunchArgument('log_dir', default_value=''),
        Node(package='a3sys', executable='a3sys_core', name='a3sys_core', output='screen',
             parameters=[{'config_package': 'a3sys_myrobot',
                          'deployment': LaunchConfiguration('deployment'),
                          'log_dir': LaunchConfiguration('log_dir')}]),
    ])
