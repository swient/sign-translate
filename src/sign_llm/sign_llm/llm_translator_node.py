#!/usr/bin/env python3

import ollama

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from sign_llm.llm_utils import get_config_path


class LLMTranslatorNode(Node):
    """LLM 服務節點類別"""

    def __init__(self):
        super().__init__("llm_translator_node")

        # 宣告與讀取參數
        self.model_name = self.declare_parameter("model_name", "llama3.2:1b").get_parameter_value().string_value
        self.temperature = self.declare_parameter("temperature", 0.0).get_parameter_value().double_value

        # 建立發佈者和訂閱者
        self.speech_text_pub = self.create_publisher(String, "speech_text", 10)
        self.user_text_sub = self.create_subscription(String, "user_text", self.user_text_callback, 10)

        self.get_logger().info("✓ LLM 翻譯節點已初始化")
        self.get_logger().info(f"  模型名稱: {self.model_name}")
        self.get_logger().info(f"  模型溫度: {self.temperature}")

    def user_text_callback(self, msg):
        """處理接收到的使用者文字訊息"""
        user_text = msg.data.strip()
        self.get_logger().info(f"Received user text: {user_text}")

        if not user_text:
            return

        translated_text = self._llm_translate_text(user_text)
        output_msg = String()
        output_msg.data = translated_text
        self.speech_text_pub.publish(output_msg)

    def _llm_translate_text(self, text):
        """使用 Ollama LLM 進行翻譯"""
        prompt = "You are a helpful assistant that translates user input into speech text."
        prompt_path = get_config_path("prompt.txt")
        if prompt_path:
            with open(prompt_path, "r", encoding="utf-8") as f:
                prompt = f.read()

        input_msg = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": "HHAREYY"},
            {"role": "assistant", "content": "How are you?"},
            {"role": "user", "content": "URBEAUTIFUL"},
            {"role": "assistant", "content": "You are beautiful."},
            {"role": "user", "content": "HIHOWAREU"},
            {"role": "assistant", "content": "Hi, how are you?"},
            {"role": "user", "content": "NAMEEYOURWHATTPLEASE"},
            {"role": "assistant", "content": "What is your name, please?"},
            {"role": "user", "content": "IWWILLGOOTOOTAIPEINEXTTWEEKK"},
            {"role": "assistant", "content": "I will go to Taipei next week."},
            {"role": "user", "content": text},
        ]

        try:
            response = ollama.chat(
                model=self.model_name,
                messages=input_msg,
                options={
                    "temperature": self.temperature,
                    "num_ctx": 1024,
                    "num_predict": 64,
                },
            )
            return response["message"]["content"].strip()
        except Exception as e:
            self.get_logger().error(f"Error during translation request: {e}")
            return ""


def main(args=None):
    rclpy.init(args=args)
    node = LLMTranslatorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
