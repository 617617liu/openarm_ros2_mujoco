from launch import LaunchDescription
from launch_ros.actions import Node, ExecuteProcess
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    ld = LaunchDescription()
    
    # 1. 启动机器人状态发布器
    urdf_path = os.path.join(
        get_package_share_directory('openarm_ros2'),
        'models/urdf/robot/v10.urdf.xacro'
    )
    
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': Command([
                'xacro ', urdf_path
            ])
        }]
    )
    
    # 2. 启动关节状态发布器
    joint_state_publisher = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui',
        name='joint_state_publisher_gui',
        output='screen'
    )
    
    # 3. 启动MuJoCo播放器
    mujoco_player = Node(
        package='openarm_ros2',
        executable='mujoco_player_with_camera',
        name='mujoco_player',
        output='screen'
    )
    
    # 4. 启动摄像头检测
    camera_detector = Node(
        package='openarm_ros2',
        executable='camera_detector',
        name='camera_detector',
        output='screen'
    )
    
    # 5. TF发布器
    tf_publisher = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['0.6', '0', '1.2', '0', '0', '0', 'world', 'camera_link'],
        output='screen'
    )
    
    ld.add_action(robot_state_publisher)
    ld.add_action(joint_state_publisher)
    ld.add_action(mujoco_player)
    ld.add_action(camera_detector)
    ld.add_action(tf_publisher)
    
    return ld
