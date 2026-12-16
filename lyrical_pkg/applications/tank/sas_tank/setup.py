# ASLab-UPM - SAS v3 - Tank example application of SAS (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'sas_tank'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.json')),
        (os.path.join('share', package_name, 'config', 'deployments'), glob('config/deployments/*.yaml')),
        (os.path.join('share', package_name, 'config', 'models'), glob('config/models/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='SAS v3 - Tank example: redundant temperature controllers managed by SAS',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'sas_tank_console = sas_tank.console:main',
            'sas_tank_ci = sas_tank.ci:main',
        ],
    },
)
