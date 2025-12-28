#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
import time

class GripperController(Node):
    def __init__(self):
        super().__init__('gripper_controller')
        
        # 夹爪关节名（根据新的XML文件）
        self.left_gripper_joints = [
            'openarm_left_finger_joint1',
            'openarm_left_finger_joint2'
        ]
        
        self.right_gripper_joints = [
            'openarm_right_finger_joint1', 
            'openarm_right_finger_joint2'
        ]
        
        # 发布夹爪控制命令
        self.gripper_pub = self.create_publisher(
            JointTrajectory,
            '/joint_trajectory_controller/joint_trajectory',
            10
        )
        
        # 订阅当前关节状态
        self.joint_state_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )
        
        # 当前夹爪位置
        self.current_left_pos = 0.0  # 0闭合，1打开
        self.current_right_pos = 0.0
        
        self.get_logger().info("夹爪控制器已启动")
        self.get_logger().info("命令:")
        self.get_logger().info("  left_open/left_close - 左夹爪开/闭")
        self.get_logger().info("  right_open/right_close - 右夹爪开/闭")
        self.get_logger().info("  set_left [0-1] - 设置左夹爪位置")
        self.get_logger().info("  set_right [0-1] - 设置右夹爪位置")
    
    def joint_state_callback(self, msg):
        # 记录当前夹爪位置
        for i, name in enumerate(msg.name):
            if name in self.left_gripper_joints:
                self.current_left_pos = msg.position[i] / 0.044  # 归一化到0-1
            elif name in self.right_gripper_joints:
                self.current_right_pos = msg.position[i] / 0.044
    
    def set_gripper(self, side, position):
        """设置夹爪位置
        side: 'left' 或 'right'
        position: 0.0 (完全闭合) 到 1.0 (完全打开)
        """
        if position < 0: position = 0
        if position > 1: position = 1
        
        msg = JointTrajectory()
        
        if side == 'left':
            msg.joint_names = self.left_gripper_joints
        elif side == 'right':
            msg.joint_names = self.right_gripper_joints
        else:
            self.get_logger().error(f"无效的夹爪侧: {side}")
            return
        
        # 将归一化位置转换为实际关节位置（0-0.044米）
        actual_position = position * 0.044
        
        point = JointTrajectoryPoint()
        point.positions = [actual_position, actual_position]  # 两个手指相同位置
        point.time_from_start.sec = 1
        
        msg.points.append(point)
        self.gripper_pub.publish(msg)
        
        self.get_logger().info(f"设置{side}夹爪位置: {position} ({actual_position:.4f}m)")
    
    def open_gripper(self, side):
        """打开夹爪"""
        self.set_gripper(side, 1.0)
    
    def close_gripper(self, side):
        """关闭夹爪"""
        self.set_gripper(side, 0.0)

def main(args=None):
    rclpy.init(args=args)
    controller = GripperController()
    
    try:
        import sys
        if len(sys.argv) > 1:
            command = sys.argv[1]
            
            if command == 'left_open':
                controller.open_gripper('left')
            elif command == 'left_close':
                controller.close_gripper('left')
            elif command == 'right_open':
                controller.open_gripper('right')
            elif command == 'right_close':
                controller.close_gripper('right')
            elif command == 'set_left' and len(sys.argv) > 2:
                pos = float(sys.argv[2])
                controller.set_gripper('left', pos)
            elif command == 'set_right' and len(sys.argv) > 2:
                pos = float(sys.argv[2])
                controller.set_gripper('right', pos)
            else:
                print("使用方法: ros2 run arm_recorder gripper_controller [命令]")
                print("命令:")
                print("  left_open/left_close - 左夹爪开/闭")
                print("  right_open/right_close - 右夹爪开/闭")
                print("  set_left [0-1] - 设置左夹爪位置")
                print("  set_right [0-1] - 设置右夹爪位置")
        
        # 保持节点运行以便可以通过服务或其他方式控制
        rclpy.spin(controller)
    except KeyboardInterrupt:
        controller.get_logger().info("停止夹爪控制器")
    finally:
        controller.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()

