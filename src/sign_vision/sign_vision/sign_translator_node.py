#!/usr/bin/env python3
import cv2
import time
import threading
import numpy as np
import mediapipe as mp
from ultralytics import YOLO

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge

from sign_vision.sign_utils import get_model_path

mp_solutions = getattr(mp, "solutions")
mp_hands = mp_solutions.hands
mp_drawing = mp_solutions.drawing_utils


class SignTranslator(Node):

    def __init__(self):
        super().__init__("sign_translator")

        self.declare_parameter("image_topic", "image_raw")
        self.declare_parameter("text_topic", "user_text")
        self.declare_parameter("annotated_topic", "image_annotated")
        self.declare_parameter("model_name", "best.pt")
        self.declare_parameter("show_skeleton", False)
        self.declare_parameter("processing_period", 0.1)

        image_topic = self.get_parameter("image_topic").get_parameter_value().string_value
        text_topic = self.get_parameter("text_topic").get_parameter_value().string_value
        annotated_topic = self.get_parameter("annotated_topic").get_parameter_value().string_value
        processing_period = self.get_parameter("processing_period").get_parameter_value().double_value
        self.model_name = self.get_parameter("model_name").get_parameter_value().string_value
        self.show_skeleton = self.get_parameter("show_skeleton").get_parameter_value().bool_value

        self.bridge = CvBridge()
        self.hands = mp_hands.Hands(
            model_complexity=0,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
            max_num_hands=2,
        )

        self.has_appended = False
        self.sentence = ""
        self.keeptime = 0
        self.oldtext = ""
        self.old_x = 0

        self.latest_frame = None
        self.prev_time = time.time()
        self.frame_lock = threading.Lock()

        self._init_yolo_model()

        self.img_sub = self.create_subscription(
            Image, image_topic, self.image_callback, qos_profile=qos_profile_sensor_data
        )

        self.text_pub = self.create_publisher(String, text_topic, 10)
        self.annotated_img_pub = self.create_publisher(Image, annotated_topic, 10)

        self.process_timer = self.create_timer(processing_period, self.process_latest_frame)

        self.get_logger().info("✓ 手語翻譯節點已成功初始化")

    def _init_yolo_model(self):
        model_path = get_model_path(self.model_name)

        if not model_path:
            self.get_logger().error(f"無法取得模型文件路徑: {self.model_name}")
            return

        self.model = YOLO(model_path)
        img_init = np.zeros((416, 416, 3), dtype=np.uint8)
        self.model.predict(img_init, imgsz=416, verbose=False)[0]

    def image_callback(self, msg: Image):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
            with self.frame_lock:
                self.latest_frame = frame
        except Exception as e:
            self.get_logger().error(f"影像轉換失敗: {e}")

    def process_latest_frame(self):
        frame = None
        with self.frame_lock:
            if self.latest_frame is not None:
                frame = self.latest_frame.copy()
                self.latest_frame = None

        if frame is None:
            return

        h, w = frame.shape[:2]
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(image_rgb)

        newtext = " "

        if results.multi_hand_landmarks:
            x_list = []
            y_list = []
            for hand_landmarks in results.multi_hand_landmarks:
                if self.show_skeleton:
                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS,
                    )

                for landmark in hand_landmarks.landmark:
                    x_list.append(int(landmark.x * w))
                    y_list.append(int(landmark.y * h))

            if x_list and y_list:
                x_min = max(0, min(x_list) - 50)
                x_max = min(w, max(x_list) + 50)
                y_min = max(0, min(y_list) - 50)
                y_max = min(h, max(y_list) + 50)

                if y_min < y_max and x_min < x_max:
                    cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), (0, 255, 0), 2)

                    img2 = frame[y_min:y_max, x_min:x_max]

                    if img2.size > 0:
                        img2 = cv2.resize(img2, (416, 416))
                        img2 = cv2.cvtColor(img2, cv2.COLOR_BGR2RGB)
                        r = self.model.predict(img2, imgsz=416, verbose=False)[0]
                        newtext = r.names[r.probs.top1]  # type: ignore
                        top1_conf = float(r.probs.top1conf) * 100  # type: ignore
                        text_display = f"{newtext} {top1_conf:.0f}%"
                        cv2.putText(
                            frame,
                            text_display,
                            (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1.0,
                            (0, 255, 50),
                            2,
                            cv2.LINE_AA,
                        )

        if self.oldtext == newtext:
            self.keeptime += 1
        else:
            self.oldtext = newtext
            self.keeptime = 0
            self.has_appended = False

        required_time = 10 if newtext == " " else 5

        if self.keeptime >= required_time:
            if newtext != " ":
                if not self.has_appended:
                    self.sentence += newtext
                    self.has_appended = True
                    self.get_logger().info(f"偵測到字元: '{newtext}' -> 目前句子: '{self.sentence}'")
            else:
                if self.sentence.strip():
                    msg_out = String()
                    msg_out.data = self.sentence.strip()
                    self.text_pub.publish(msg_out)
                    self.get_logger().info(f"✓ 句子結束，已發送給 LLM: '{self.sentence}'")
                    self.sentence = ""

        current_time = time.time()
        fps = 1.0 / (current_time - self.prev_time) if (current_time - self.prev_time) > 0 else 0.0
        self.prev_time = current_time

        fps_text = f"FPS: {fps:.1f}"
        cv2.putText(
            frame,
            fps_text,
            (w - 130, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 0),
            2,
            cv2.LINE_AA,
        )

        if self.annotated_img_pub.get_subscription_count() > 0:
            try:
                annotated_msg = self.bridge.cv2_to_imgmsg(frame, encoding="bgr8")
                self.annotated_img_pub.publish(annotated_msg)
            except Exception as e:
                self.get_logger().error(f"發布標註影像失敗: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = SignTranslator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
