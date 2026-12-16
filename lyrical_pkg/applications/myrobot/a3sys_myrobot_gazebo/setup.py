# ASLab-UPM - A3Sys v3 - MyRobot example in Gazebo: a simulated Pioneer 2-AT (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'a3sys_myrobot_gazebo'
share = os.path.join('share', package_name)

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        (share, ['package.xml', 'README.md']),
        (os.path.join(share, 'launch'), glob('launch/*.launch.py')),
        (os.path.join(share, 'config'), glob('config/*.yaml')),
        (os.path.join(share, 'maps'), glob('maps/*')),
        (os.path.join(share, 'worlds'), glob('worlds/*.sdf')),
        (os.path.join(share, 'models', 'pioneer2at'), glob('models/pioneer2at/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='MyRobot example of A3Sys on a Pioneer 2-AT simulated in Gazebo Jetty, with Nav2',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'a3sys_myrobot_robot = a3sys_myrobot_gazebo.robot_node:main',
        ],
    },
)
