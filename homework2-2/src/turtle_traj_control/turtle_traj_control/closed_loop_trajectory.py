"""Follow square waypoints with pose feedback and restore the initial yaw."""

from math import atan2, cos, hypot, sin
from time import monotonic, sleep

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from turtlesim.msg import Pose


def wrap(angle):
    return atan2(sin(angle), cos(angle))


def clip(value, low, high):
    return max(low, min(value, high))


class ClosedLoop(Node):
    def __init__(self):
        super().__init__('closed_loop_trajectory')
        self.publisher = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.create_subscription(Pose, '/turtle1/pose', self.receive, 10)
        self.pose = None
        self.index = 0
        self.done = False
        self.create_timer(0.05, self.control)

    def receive(self, pose):
        if self.pose is None:
            x, y = pose.x, pose.y
            self.theta0 = pose.theta
            self.waypoints = [(x + 3, y), (x + 3, y + 3), (x, y + 3), (x, y)] * 2
            self.start = monotonic()
        self.pose = pose

    def control(self):
        p = self.pose
        if p is None:
            return
        cmd = Twist()
        while self.index < len(self.waypoints):
            x, y = self.waypoints[self.index]
            dx, dy = x - p.x, y - p.y
            distance = hypot(dx, dy)
            if distance >= 0.025:
                error = wrap(atan2(dy, dx) - p.theta)
                if abs(error) <= 0.10:
                    cmd.linear.x = clip(1.8 * distance * cos(error), 0.12, 1.8)
                break
            self.get_logger().info(
                f't={monotonic()-self.start:6.3f} s  lap {self.index // 4 + 1}  '
                f'waypoint {self.index % 4 + 1}  error={distance:.5f} m')
            self.index += 1
        else:
            error = wrap(self.theta0 - p.theta)
            if abs(error) < 0.015:
                self.publisher.publish(cmd)
                self.done = True
                self.get_logger().info(
                    f't={monotonic()-self.start:.3f} s  2 laps complete  yaw aligned  STOP')
                return
        cmd.angular.z = clip(4.0 * error, -2.0, 2.0)
        self.publisher.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = ClosedLoop()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node)
        sleep(0.1)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if rclpy.ok() and not node.done:
            node.publisher.publish(Twist())
        node.destroy_node()
        rclpy.try_shutdown()
