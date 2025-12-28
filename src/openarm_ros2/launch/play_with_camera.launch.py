from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='openarm_ros2',
            executable='mujoco_player_with_camera',
            name='mujoco_player',
            output='screen'
        ),
        Node(
            package='openarm_ros2',
            executable='camera_detector',
            name='camera_viewer',
            output='screen'
        ),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0.6', '0', '1.2', '0', '0', '0', 'world', 'camera_link'],
            output='screen'
        ),
    ])
