#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
import time

class SimpleGripper(Node):
    def __init__(self):
        super().__init__('simple_gripper')
        
        # 创建发布器
        self.publisher = self.create_publisher(
            JointState,
            '/joint_states',  # 发布到关节状态话题
            10
        )
        
        # 定义夹爪关节名
        self.gripper_joints = [
            'openarm_left_finger_joint1',
            'openarm_left_finger_joint2', 
            'openarm_right_finger_joint1',
            'openarm_right_finger_joint2'
        ]
        
        self.get_logger().info("夹爪控制器已启动")
        self.get_logger().info("使用方法: open/close")
    
    def set_gripper(self, position):
        """设置夹爪位置
        position: 0.0 = 闭合, 0.5 = 半开, 1.0 = 全开"""
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        
        # 设置关节名和位置
        # 这里我们发布一个包含夹爪关节的状态
        # 注意：这只会在有订阅者时影响相关控制器
        msg.name = self.gripper_joints
        msg.position = [position] * len(self.gripper_joints)
        
        self.publisher.publish(msg)
        self.get_logger().info(f"设置夹爪位置: {position}")

def main(args=None):
    rclpy.init(args=args)
    node = SimpleGripper()
    
    try:
        # 等待节点初始化
        time.sleep(1)
        
        # 根据命令行参数设置夹爪
        import sys
        if len(sys.argv) > 1:
            if sys.argv[1] == 'open':
                node.set_gripper(0.8)  # 打开
            elif sys.argv[1] == 'close':
                node.set_gripper(0.0)  # 闭合
            else:
                try:
                    pos = float(sys.argv[1])
                    node.set_gripper(pos)
                except ValueError:
                    print("使用方法: ros2 run arm_recorder simple_gripper [open|close|0.0-1.0]")
        else:
            print("使用方法: ros2 run arm_recorder simple_gripper [open|close|0.0-1.0]")
        
        # 短暂保持让消息发送
        time.sleep(0.5)
        
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
