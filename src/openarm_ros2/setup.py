from setuptools import setup
import os
from glob import glob

package_name = 'openarm_ros2'

def collect_data_files():
    data_files = []
    
    # 基本文件
    data_files.append(('share/ament_index/resource_index/packages', ['resource/' + package_name]))
    data_files.append(('share/' + package_name, ['package.xml']))
    
    # 数据文件（轨迹示例）
    data_dir = 'data'
    if os.path.exists(data_dir):
        data_files.append((f'share/{package_name}/data', 
                          [os.path.join(data_dir, f) for f in os.listdir(data_dir) 
                           if os.path.isfile(os.path.join(data_dir, f))]))
    
    # URDF文件
    urdf_files = glob('models/urdf/*.urdf')
    if urdf_files:
        data_files.append((f'share/{package_name}/models/urdf', urdf_files))
    
    # MuJoCo模型文件
    mujoco_files = []
    for root, dirs, files in os.walk('openarm_mujoco_models'):
        for file in files:
            if file.endswith('.xml') or file.endswith('.stl') or file.endswith('.obj'):
                file_path = os.path.join(root, file)
                # 计算安装路径
                rel_path = os.path.relpath(file_path, 'openarm_mujoco_models')
                install_path = os.path.join('share', package_name, 'models', os.path.dirname(rel_path))
                data_files.append((install_path, [file_path]))
    
    # 只复制必要的配置文件（不要复制整个目录）
    config_files = glob('config/*.yaml')
    if config_files:
        data_files.append((f'share/{package_name}/config', config_files))
    
    # launch文件
    launch_files = glob('launch/*.launch.py')
    if launch_files:
        data_files.append((f'share/{package_name}/launch', launch_files))
    
    return data_files
setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=collect_data_files(),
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
            'gripper_controller = openarm_ros2.arm_recorder.gripper_controller:main',
        ],
    },
)
