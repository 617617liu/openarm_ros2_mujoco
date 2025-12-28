#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import mujoco
import mujoco.viewer
import json
import time
import os
from pathlib import Path
from ament_index_python.packages import get_package_share_directory

class MuJoCoPlayer(Node):
    def __init__(self):
        super().__init__('mujoco_player')
        
        # 使用包安装路径中的场景文件
        package_path = get_package_share_directory('openarm_ros2')
        model_path = os.path.join(package_path, 'models', 'scene.xml')
        
        if not os.path.exists(model_path):
            self.get_logger().error(f"模型文件不存在: {model_path}")
            return
            
        self.get_logger().info(f"加载MuJoCo模型: {model_path}")
        self.model = mujoco.MjModel.from_xml_path(model_path)
        self.data = mujoco.MjData(self.model)
        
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
    
    def load_trajectory(self, filename):
        if not Path(filename).exists():
            self.get_logger().error(f"轨迹文件不存在: {filename}")
            return None
            
        with open(filename, 'r') as f:
            return json.load(f)
    
    def play_trajectory(self, trajectory, speed=1.0):
        if not trajectory:
            self.get_logger().error("没有轨迹数据")
            return
            
        self.get_logger().info(f"开始播放轨迹，共 {len(trajectory)} 个数据点")
        
        # 计算轨迹的时间范围
        if len(trajectory) > 0:
            start_time = trajectory[0]['time']
            end_time = trajectory[-1]['time']
            total_duration = end_time - start_time
            self.get_logger().info(f"轨迹时间范围: {start_time:.2f} 到 {end_time:.2f} 秒，总时长: {total_duration:.2f}秒")
        
        with mujoco.viewer.launch_passive(self.model, self.data) as viewer:
            # 设置视角
            viewer.cam.lookat = [0.0, 0.0, 0.5]
            viewer.cam.distance = 1.5
            viewer.cam.azimuth = 45
            viewer.cam.elevation = -20
            
            # 等待查看器稳定（减少等待时间）
            for _ in range(5):
                mujoco.mj_step(self.model, self.data)
                viewer.sync()
                time.sleep(0.01)
            
            # 关键修改：不使用时间匹配，直接按顺序播放所有点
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
                viewer.sync()
                
                # 控制播放速度：每50个点显示一次进度
                if i % 50 == 0:
                    progress = (i / len(trajectory)) * 100
                    self.get_logger().info(f"播放进度: {progress:.1f}% ({i}/{len(trajectory)})")
                
                # 添加微小延迟，让播放可见
                time.sleep(0.001 / speed)
            
            self.get_logger().info("轨迹播放完成")
            while viewer.is_running():
                # 保持最后一个姿态
                mujoco.mj_step(self.model, self.data)
                viewer.sync()

def main(args=None):
    rclpy.init(args=args)
    
    player = MuJoCoPlayer()
    
    # 查找最新的轨迹文件
    home = Path.home()
    trajectory_files = list(home.glob('arm_trajectory_*.json'))
    
    if not trajectory_files:
        player.get_logger().error("找不到轨迹文件，请先录制")
        return
        
    # 使用最新的文件
    latest_file = max(trajectory_files, key=lambda x: x.stat().st_mtime)
    player.get_logger().info(f"加载轨迹文件: {latest_file}")
    
    trajectory = player.load_trajectory(latest_file)
    
    if trajectory:
        player.play_trajectory(trajectory, speed=2.0)  # 2倍速播放
    
    player.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
