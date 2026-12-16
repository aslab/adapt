# ASLab-UPM - SAS v3 - MyRobot example application of SAS (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'sas_myrobot'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.json')),
        (os.path.join('share', package_name, 'config', 'deployments'), glob('config/deployments/*.yaml')),
        (os.path.join('share', package_name, 'config', 'models'), glob('config/models/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='SAS v3 - MyRobot example application: observation, evaluation, configuration items',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
)
