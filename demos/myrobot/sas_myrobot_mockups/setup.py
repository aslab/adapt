# ASLab-UPM - SAS v3 - MyRobot example application: mockups and scenarios (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'sas_myrobot_mockups'

setup(
    name=package_name,
    version='1.0.0',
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
    description='SAS-M of the MyRobot example: robot mockup, scenarios after the SysSelf article, regression',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'sas_myrobot_mockups = sas_myrobot_mockups.mockup_node:main',
            'sas_myrobot_ci = sas_myrobot_mockups.ci:main',
            'sas_myrobot_console = sas_myrobot_mockups.console:main',
        ],
    },
)
