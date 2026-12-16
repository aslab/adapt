# ASLab-UPM - A3Sys v3 (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'a3sys'

setup(
    name=package_name,
    version='3.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='A3Sys v3 - generic core of the Awareness, Anticipation and Adaptation System',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'a3sys_core = a3sys.ros.core_node:main',
            'a3sys_replay = a3sys.replay_tool:main',
            'a3sys_release = a3sys.release_tool:main',
        ],
    },
)
