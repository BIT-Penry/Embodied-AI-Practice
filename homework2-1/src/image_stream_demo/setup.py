from setuptools import setup

package_name = 'image_stream_demo'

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
    maintainer='Image Stream Demo',
    maintainer_email='maintainer@example.invalid',
    description='Publish a calibration image and visualize Canny edges and delivery timing.',
    license='Unspecified',
    entry_points={
        'console_scripts': [
            'image_publisher = image_stream_demo.image_publisher:main',
            'image_subscriber = image_stream_demo.image_subscriber:main',
        ],
    },
)
