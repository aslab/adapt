# ASLab-UPM - A3Sys v3 - A3Sys-M mockups of the A-1 application (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'a3sys_airship_mockups'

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
    description='A3Sys-M mockups of the AIRSHIP systems, scenarios S1-S16 and their headless regression',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'a3sys_airship_mockups = a3sys_airship_mockups.mockup_node:main',
            'a3sys_airship_ci = a3sys_airship_mockups.ci:main',
            'a3sys_airship_console = a3sys_airship_mockups.console:main',
        ],
    },
)
