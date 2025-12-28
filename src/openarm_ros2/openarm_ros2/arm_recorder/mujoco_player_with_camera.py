#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, JointState
from cv_bridge import CvBridge
import mujoco
import mujoco.viewer
import json
import time
from pathlib import Path
import numpy as np
import cv2

class MuJoCoPlayerWithCamera(Node):
    def __init__(self):
        super().__init__('mujoco_player_with_camera')
        self.image_pub = self.create_publisher(Image, '/camera/rgb/image_raw', 10)
        self.joint_pub = self.create_publisher(JointState, '/joint_states', 10)
        self.bridge = CvBridge()
        package_path = get_package_share_directory('openarm_ros2')
        model_path = os.path.join(package_path, 'models', 'scene.xml')
        # 使用v1目录中的场景文件
        model_path = Path.home() / 'openarm_mujoco' / 'v1' / 'scene.xml'
        
        if not model_path.exists():
            self.get_logger().error(f"模型文件不存在: {model_path}")
            return
            
        self.get_logger().info(f"加载MuJoCo模型: {model_path}")
        self.model = mujoco.MjModel.from_xml_path(str(model_path))
        self.data = mujoco.MjData(self.model)
        
        # 设置摄像头渲染器
        self.camera_name = "rgb_camera"
        self.renderer = mujoco.Renderer(self.model, height=480, width=640)
        
        self.joint_map = {}
        self.initialize_joint_mapping()
        
    def initialize_joint_mapping(self):
        # 打印所有关节以供参考
        self.get_logger().info(f"模型关节数量: {self.model.njnt}")
        
        for i in range(self.model.njnt):
            jnt_name = mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_JOINT, i)
            if jnt_name:
                self.get_logger().info(f"关节 {i}: {jnt_name}")
                self.joint_map[jnt_name] = i
    
    def publish_camera_image(self):
        """获取并发布摄像头图像"""
        try:
            # 更新渲染器场景
            self.renderer.update_scene(self.data, camera=self.camera_name)
            # 获取RGB图像
            rgb_image = self.renderer.render()
            
            # 转换并发布到ROS
            msg = self.bridge.cv2_to_imgmsg(rgb_image, encoding="rgb8")
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = "camera_link"
            self.image_pub.publish(msg)
            
            # 发布关节状态
            joint_msg = JointState()
            joint_msg.header.stamp = self.get_clock().now().to_msg()
            joint_msg.position = self.data.qpos.tolist()
            self.joint_pub.publish(joint_msg)
            
        except Exception as e:
            self.get_logger().error(f"摄像头图像发布失败: {e}")
    
    def load_trajectory(self, filename):
        if not Path(filename).exists():
            self.get_logger().error(f"轨迹文件不存在: {filename}")
            return None
            
        with open(filename, 'r') as f:
            return json.load(f)
    
    def play_trajectory(self, trajectory, speed=2.0):
        if not trajectory:
            self.get_logger().error("没有轨迹数据")
            return
            
        self.get_logger().info(f"开始播放轨迹，共 {len(trajectory)} 个数据点")
        
        # 减少等待时间
        point_delay = 0.001 / speed  # 速度控制
        
        with mujoco.viewer.launch_passive(self.model, self.data) as viewer:
            # 快速设置视角
            viewer.cam.lookat = [0.0, 0.0, 0.5]
            viewer.cam.distance = 1.5
            viewer.cam.azimuth = 45
            viewer.cam.elevation = -20
            
            # 减少初始化等待
            for _ in range(5):
                mujoco.mj_step(self.model, self.data)
                viewer.sync()
                time.sleep(0.005)
            
            self.get_logger().info("开始播放...")
            
            for i, point in enumerate(trajectory):
                # 设置关节位置
                if 'joint_names' in point and 'positions' in point:
                    for j, name in enumerate(point['joint_names']):
                        if name in self.joint_map and j < len(point['positions']):
                            jnt_id = self.joint_map[name]
                            qpos_addr = self.model.jnt_qposadr[jnt_id]
                            self.data.qpos[qpos_addr] = point['positions'][j]
                
                # 步进仿真
                mujoco.mj_step(self.model, self.data)
                
                # 发布摄像头图像
                self.publish_camera_image()
                
                # 同步查看器
                viewer.sync()
                
                # 减少进度显示频率
                if i % 100 == 0:
                    progress = (i / len(trajectory)) * 100
                    self.get_logger().info(f"播放进度: {progress:.1f}%")
                
                # 使用更小的延迟
                time.sleep(point_delay)
            
            self.get_logger().info("轨迹播放完成")
            
            # 播放完成后保持一段时间
            for _ in range(50):
                self.publish_camera_image()
                viewer.sync()
                time.sleep(0.01)

def main(args=None):
    rclpy.init(args=args)
    
    player = MuJoCoPlayerWithCamera()
    
    try:
        # 首先尝试使用包内的示例轨迹
        package_path = get_package_share_directory('openarm_ros2')
        example_trajectory = os.path.join(package_path, 'data', 'arm_trajectory_example.json')
        
        if os.path.exists(example_trajectory):
            player.get_logger().info(f"使用示例轨迹文件: {example_trajectory}")
            trajectory = player.load_trajectory(example_trajectory)
        else:
            # 如果示例不存在，查找用户主目录的最新文件
            home = Path.home()
            trajectory_files = list(home.glob('arm_trajectory_*.json'))
            
            if not trajectory_files:
                player.get_logger().error("找不到轨迹文件，请先录制")
                return
                
            # 使用最新的文件
            latest_file = max(trajectory_files, key=lambda x: x.stat().st_mtime)
            player.get_logger().info(f"加载轨迹文件: {latest_file}")
            trajectory = player.load_trajectory(latest_file)
    except Exception as e:
        player.get_logger().error(f"加载轨迹失败: {e}")
        return
    if trajectory:
        player.play_trajectory(trajectory, speed=2.0)
    
    player.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
