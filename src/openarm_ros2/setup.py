from setuptools import setup
import os
from glob import glob

package_name = 'openarm_ros2'

# 收集模型文件
def collect_model_files():
    model_files = []
    
    # 添加XML文件
    xml_files = glob('openarm_mujoco_models/*.xml')
    for xml_file in xml_files:
        rel_path = os.path.relpath(xml_file, '.')
        model_files.append((os.path.join('share', package_name, 'models'), [rel_path]))
    
    # 添加mesh文件
    mesh_files = glob('openarm_mujoco_models/meshes/**/*', recursive=True)
    for mesh_file in mesh_files:
        if os.path.isfile(mesh_file):
            rel_path = os.path.relpath(mesh_file, '.')
            install_dir = os.path.join('share', package_name, 'models', os.path.dirname(rel_path))
            model_files.append((install_dir, [rel_path]))
    
    return model_files

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        *collect_model_files(),
    ],
    install_requires=['setuptools'],
    zip_safe=False,
    maintainer='liu',
    maintainer_email='liu@example.com',
    description='OpenArm ROS2 package with MuJoCo simulation',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'joint_recorder = openarm_ros2.arm_recorder.joint_recorder:main',
            'mujoco_player = openarm_ros2.arm_recorder.mujoco_player:main',
            'mujoco_player_with_camera = openarm_ros2.arm_recorder.mujoco_player_with_camera:main',
            'camera_detector = openarm_ros2.arm_recorder.camera_detector:main',
        ],
    },
)
