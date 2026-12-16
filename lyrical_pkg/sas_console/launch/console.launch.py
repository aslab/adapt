# ASLab-UPM - SAS v3 - SAS Control Console on its own computer (BSD-3-Clause)
# Baseline: OpsCon v3.0 5.3.2 and CO-11 (the console is independent of SAS).
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package='sas_console', executable='sas_console', name='sas_console', output='screen'),
        # Without a DISPLAY the console runs headless and prints the banner and events.
    ])
