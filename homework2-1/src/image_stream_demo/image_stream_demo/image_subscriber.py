"""Measure frame delivery, visualize Canny edges and republish the result."""

from collections import deque
from time import monotonic_ns

import cv2
from cv_bridge import CvBridge, CvBridgeError
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import Image

WINDOW = 'Image subscriber'


class ImageSubscriber(Node):
    def __init__(self):
        super().__init__('image_subscriber')
        self.bridge = CvBridge()
        self.arrivals = deque(maxlen=21)
        self.count = 0
        self.publisher = self.create_publisher(Image, '/camera/image_processed', 5)
        self.subscription = self.create_subscription(Image, '/camera/image_raw', self.receive, 5)
        cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE | cv2.WINDOW_GUI_NORMAL)

    def receive(self, msg):
        received = self.get_clock().now()
        arrival = monotonic_ns()
        latency = (received - Time.from_msg(msg.header.stamp)).nanoseconds / 1e6
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8').copy()
        except (CvBridgeError, ValueError, TypeError) as error:
            self.get_logger().error(f'Image decode failed: {error}')
            return
        self.arrivals.append(arrival)
        self.count += 1
        elapsed = self.arrivals[-1] - self.arrivals[0]
        fps = (len(self.arrivals) - 1) * 1e9 / elapsed if elapsed else 0.0
        self.overlay(frame, fps, latency)
        processed = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        processed.header = msg.header
        self.publisher.publish(processed)
        cv2.imshow(WINDOW, frame)
        cv2.waitKey(1)
        if self.count % 10 == 0:
            self.get_logger().info(f'RX {self.count:06d}  {fps:.2f} Hz  {latency:.3f} ms')

    @staticmethod
    def overlay(frame, fps, latency):
        # The inset shows the orbit area, leaving the source target unobscured.
        if frame.shape[:2] != (480, 640):
            frame[cv2.Canny(frame, 60, 140) != 0] = (255, 230, 48)
            return
        preview = cv2.resize(frame[96:416, :416], (208, 160), interpolation=cv2.INTER_AREA)
        edges = cv2.Canny(cv2.cvtColor(preview, cv2.COLOR_BGR2GRAY), 35, 80)
        preview //= 3
        preview[edges != 0] = (255, 230, 48)
        frame[145:305, 416:624] = preview
        cv2.rectangle(frame, (415, 144), (624, 305), (144, 118, 86), 1)
        for label, y in [('CANNY EDGES', 131), (f'RX    {fps:5.2f} Hz', 349),
                         (f'LAG   {latency:5.2f} ms', 387)]:
            cv2.putText(frame, label, (418, y), cv2.FONT_HERSHEY_SIMPLEX,
                        0.63, (255, 229, 96), 2, cv2.LINE_AA)


def main(args=None):
    rclpy.init(args=args)
    node = ImageSubscriber()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.try_shutdown()
