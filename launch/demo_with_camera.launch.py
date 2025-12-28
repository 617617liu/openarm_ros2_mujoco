#!/usr/bin/env python3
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
    ])
