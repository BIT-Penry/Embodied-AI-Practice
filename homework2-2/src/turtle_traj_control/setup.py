from setuptools import setup

package_name = 'turtle_traj_control'
nodes = ['open_loop_trajectory', 'closed_loop_trajectory', 'pose_recorder']

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Turtle Trajectory Control',
    maintainer_email='maintainer@example.invalid',
    description='Two-lap square controllers and an independent turtlesim observer.',
    license='Unspecified',
    entry_points={'console_scripts': [
        f'{node} = {package_name}.{node}:main' for node in nodes
    ]},
)
