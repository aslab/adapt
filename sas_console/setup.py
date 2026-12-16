# ASLab-UPM - SAS v3 (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'sas_console'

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
    description='SAS Control Console',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={'console_scripts': ['sas_console = sas_console.console_node:main']},
)
