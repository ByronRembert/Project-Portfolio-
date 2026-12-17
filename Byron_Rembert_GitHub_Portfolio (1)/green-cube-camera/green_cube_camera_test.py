#!/usr/bin/env python3
"""Stationary camera-only test: report green cube contour area / image area.
No base, arm, or gripper publishers are created.
"""
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

HSV_LOW = np.array([35, 70, 60], dtype=np.uint8)
HSV_HIGH = np.array([85, 255, 255], dtype=np.uint8)
MIN_CONTOUR_AREA = 300

class GreenCubeCameraTest(Node):
    def __init__(self):
        super().__init__('green_cube_camera_test')
        self.bridge = CvBridge()
        self.create_subscription(Image, '/camera/image_raw', self.on_image, 10)
        self.last_print_ns = 0
        print('Camera-only GREEN test. No robot motion commands. Press Ctrl+C to stop.', flush=True)

    def on_image(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            height, width = frame.shape[:2]
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            mask = cv2.inRange(hsv, HSV_LOW, HSV_HIGH)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            best_area = max((cv2.contourArea(c) for c in contours), default=0.0)
            now = self.get_clock().now().nanoseconds
            if now - self.last_print_ns >= 500_000_000:
                self.last_print_ns = now
                if best_area >= MIN_CONTOUR_AREA:
                    print(f'GREEN cube area fraction: {best_area/(width*height):.4f}  (contour pixels: {best_area:.0f})', flush=True)
                else:
                    print('GREEN cube not detected (or too small)', flush=True)
        except Exception as exc:
            self.get_logger().error(f'Camera processing error: {exc}')

def main():
    rclpy.init()
    node = GreenCubeCameraTest()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
