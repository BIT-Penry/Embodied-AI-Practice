"""Publish a repeatable, moving calibration pattern at 10 Hz."""

from collections import deque
import math

import cv2
from cv_bridge import CvBridge
import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Image


def calibration_grid():
    frame = np.full((480, 640, 3), (43, 30, 19), np.uint8)
    for x in range(0, 640, 32):
        cv2.line(frame, (x, 96), (x, 416), (67, 50, 34))
    for y in range(96, 417, 32):
        cv2.line(frame, (0, y), (639, y), (67, 50, 34))
    bars = [(239, 241, 238), (48, 213, 242), (209, 201, 46), (119, 184, 50),
            (176, 92, 208), (80, 81, 238), (218, 116, 47), (91, 83, 76)]
    for i, color in enumerate(bars):
        frame[56:92, 16 + i * 76:90 + i * 76] = color
    center = (208, 256)
    for radius in (52, 104, 140):
        cv2.circle(frame, center, radius, (102, 77, 51), 1, cv2.LINE_AA)
    cv2.drawMarker(frame, center, (217, 199, 175), cv2.MARKER_CROSS, 23, 1)
    cv2.ellipse(frame, center, (160, 109), -22, 0, 360, (171, 133, 94), 1, cv2.LINE_AA)
    cv2.putText(frame, 'CAM 01    640 x 480    BGR8', (16, 36),
                cv2.FONT_HERSHEY_SIMPLEX, 0.68, (245, 236, 222), 2, cv2.LINE_AA)
    return frame


class ImagePublisher(Node):
    def __init__(self):
        super().__init__('image_publisher')
        self.publisher = self.create_publisher(Image, '/camera/image_raw', 5)
        self.bridge = CvBridge()
        self.grid = calibration_grid()
        self.trail = deque(maxlen=32)
        self.count = 0
        self.timer = self.create_timer(0.1, self.publish_frame)

    def publish_frame(self):
        frame = self.grid.copy()
        self.count += 1
        phase = 2 * math.pi * self.count / 90
        tilt = math.radians(-22)
        x, y = 160 * math.cos(phase), 109 * math.sin(phase)
        target = (round(208 + x * math.cos(tilt) - y * math.sin(tilt)),
                  round(256 + x * math.sin(tilt) + y * math.cos(tilt)))
        self.trail.append(target)
        for i, point in enumerate(self.trail):
            cv2.circle(frame, point, 2 + i // 8, (160 + 3*i, 90 + 5*i, 28),
                       -1, cv2.LINE_AA)
        cv2.circle(frame, target, 21, (255, 245, 233), 2, cv2.LINE_AA)
        cv2.circle(frame, target, 15, (40, 169, 255), -1, cv2.LINE_AA)
        cv2.circle(frame, target, 6, (43, 30, 19), -1, cv2.LINE_AA)
        cv2.putText(frame, f'FRAME  {self.count:06d}', (432, 36),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.69, (243, 221, 83), 2, cv2.LINE_AA)
        stamp = self.get_clock().now().to_msg()
        cv2.putText(frame, f'ROS time   {stamp.sec}.{stamp.nanosec:09d} s', (16, 455),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.62, (221, 205, 184), 1, cv2.LINE_AA)
        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        msg.header.stamp = stamp
        msg.header.frame_id = 'camera_optical_frame'
        self.publisher.publish(msg)
        if self.count % 10 == 0:
            self.get_logger().info(f'TX {self.count:06d}  640x480 bgr8  /camera/image_raw')


def main(args=None):
    rclpy.init(args=args)
    node = ImagePublisher()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
