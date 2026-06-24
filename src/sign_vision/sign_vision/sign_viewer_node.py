#!/usr/bin/env python3
import cv2

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class SignViewer(Node):

    def __init__(self):
        super().__init__("sign_viewer")
        self.bridge = CvBridge()

        self.declare_parameter("image_topic", "image_annotated")
        self.declare_parameter("window_name", "Sign Language View")

        image_topic = self.get_parameter("image_topic").get_parameter_value().string_value
        self.window_name = self.get_parameter("window_name").get_parameter_value().string_value

        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)

        self.img_sub = self.create_subscription(
            Image, image_topic, self.image_callback, qos_profile=qos_profile_sensor_data
        )

        self.get_logger().info(f"✓ 手語顯示節點已成功初始化")

    def image_callback(self, msg: Image):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
            cv2.imshow(self.window_name, frame)
            cv2.waitKey(1)

        except Exception as e:
            self.get_logger().error(f"無法解碼或顯示影像: {e}")

    def destroy_node(self):
        cv2.destroyAllWindows()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = SignViewer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
