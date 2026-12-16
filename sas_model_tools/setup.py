# ASLab-UPM - SAS v3 (BSD-3-Clause)

from setuptools import find_packages, setup

package_name = 'sas_model_tools'

setup(
    name=package_name,
    version='3.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='SAS model tools: SysML v2 to self-model YAML, YAML to SysML, self-model to OWL',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={'console_scripts': [
        'sas_sysml2yaml = sas_model_tools.sysml2yaml:main',
        'sas_yaml2sysml = sas_model_tools.yaml2sysml:main',
        'sas_selfmodel2owl = sas_model_tools.selfmodel2owl:main',
    ]},
)
