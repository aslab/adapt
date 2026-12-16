# ASLab-UPM - A3Sys v3 - A3Sys Control Console on its own computer (BSD-3-Clause)
# Baseline: OpsCon v3.0 5.3.2 and CO-11 (the console is independent of A3Sys).
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package='a3sys_console', executable='a3sys_console', name='a3sys_console', output='screen'),
        # Without a DISPLAY the console runs headless and prints the banner and events.
    ])
