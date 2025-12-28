#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
import json
import time
from pathlib import Path

class JointRecorder(Node):
    def __init__(self):
        super().__init__('joint_recorder')
        self.subscription = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )
        self.recording = True
        self.data = []
        self.start_time = None  # 不立即初始化
        self.get_logger().info("开始录制关节状态，按Ctrl+C停止并保存")
    
    def joint_state_callback(self, msg):
        if not self.recording:
            return
        
        # 如果是第一次收到消息，记录起始时间
        if self.start_time is None:
            self.start_time = self.get_clock().now()
            self.get_logger().info("检测到关节数据，开始录制计时")
        
        current_time = self.get_clock().now()
        elapsed = (current_time - self.start_time).nanoseconds * 1e-9
        
        record = {
            'time': elapsed,
            'joint_names': list(msg.name),
            'positions': list(msg.position),
            'velocities': list(msg.velocity) if msg.velocity else [],
            'effort': list(msg.effort) if msg.effort else []
        }
        self.data.append(record)
    
    def save_data(self):
        if not self.data:
            self.get_logger().warning("没有录制到数据")
            return
        
        home = str(Path.home())
        filename = f"{home}/arm_trajectory_{time.strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(filename, 'w') as f:
            json.dump(self.data, f, indent=2)
        
        self.get_logger().info(f"已保存 {len(self.data)} 条记录到 {filename}")

def main(args=None):
    rclpy.init(args=args)
    node = JointRecorder()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("正在停止录制...")
        node.recording = False
        node.save_data()
    finally:
        try:
            node.destroy_node()
            rclpy.try_shutdown()
        except:
            pass
if __name__ == '__main__':
    main()
