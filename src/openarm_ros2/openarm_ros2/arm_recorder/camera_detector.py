import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class AppleDetector(Node):
    def __init__(self):
        super().__init__('apple_detector')
        # 订阅仿真环境发布的图像话题 (根据你的实际话题名称修改！)
        self.subscription = self.create_subscription(
            Image,
            '/camera/rgb/image_raw',  # 请确认这个话题名
            self.image_callback,
            10)
        self.bridge = CvBridge()
        self.get_logger().info('视觉节点已启动，正在寻找红苹果...')

    def image_callback(self, msg):
        try:
            # 1. 将 ROS 图像转换为 OpenCV 格式
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")

            # 2. 颜色识别 (HSV)
            hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
            # 定义红色的范围 (MuJoCo的红色通常比较纯)
            lower_red1 = np.array([0, 100, 100])
            upper_red1 = np.array([10, 255, 255])
            lower_red2 = np.array([160, 100, 100])
            upper_red2 = np.array([180, 255, 255])

            mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
            mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
            mask = mask1 + mask2

            # 3. 寻找轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

            if contours:
                # 找到最大的轮廓 (假设最大的红色块就是苹果)
                c = max(contours, key=cv2.contourArea)
                ((x, y), radius) = cv2.minEnclosingCircle(c)
                
                if radius > 5:
                    # 1. 获取像素坐标 (整数化)
                    u, v = int(x), int(y)
                    
                    # 2. 标定参数 (基于实测数据)
                    # 比例尺: 1像素 ≈ 0.001428 米
                    scale = 0.001428
                    
                    # 基准点 (Ref): 当苹果在 (0.6, 0.0) 时，像素是 (319, 239)
                    u_ref = 319
                    v_ref = 239
                    x_ref = 0.6
                    y_ref = 0.0
                    
                    # 3. [span_0](start_span)坐标转换核心公式 (核心算法)[span_0](end_span)
                    # ---------------------------------------------------------
                    # Y轴计算 :
                    # 像素 v 减小 (向上跑)，真实 Y 增加 (0 -> 0.1)。
                    # 所以是反向关系 (用减号)。
                    real_y = y_ref - (v - v_ref) * scale
                    
                    # X轴计算 :
                    # 假设图像是正向的：像素 u 增加 (向右跑)，代表离机器人越远 (+X)。
                    # 如果发现抓取时前后反了，把下面的 '+' 改成 '-' 即可。
                    real_x = x_ref + (u - u_ref) * scale
                    
                    # Z轴: 固定高度 (桌面高度 + 苹果半径)
                    real_z = 0.33 
                    # ---------------------------------------------------------
                    # 4. 可视化增强
                    # 画绿色轮廓圆
                    cv2.circle(cv_image, (u, v), int(radius), (0, 255, 0), 2)
                    # 画红色中心点
                    cv2.circle(cv_image, (u, v), 3, (0, 0, 255), -1)
                    # 在图上直接写坐标 (白色文字)
                    text_coord = f"X:{real_x:.2f} Y:{real_y:.2f}"
                    cv2.putText(cv_image, text_coord, (u + 10, v), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)

                    # 5. 终端日志 (用于调试误差)
                    self.get_logger().info(
                        f'定位数据 | 像素:({u:3d}, {v:3d}) -> 真实坐标: X={real_x:.3f}, Y={real_y:.3f}'
                    )

            # 4. 显示图像 (可选，调试用)
            cv2.imshow("Camera View", cv_image)
            cv2.waitKey(1)

        except Exception as e:
            self.get_logger().error(f'图像处理出错: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = AppleDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
    cv2.destroyAllWindows()

