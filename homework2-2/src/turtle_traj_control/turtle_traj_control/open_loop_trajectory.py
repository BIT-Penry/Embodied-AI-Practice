"""Timed square trajectory with no pose feedback."""

from math import pi
from time import monotonic, sleep

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node


def main(args=None):
    rclpy.init(args=args)
    node = Node('open_loop_trajectory')
    publisher = node.create_publisher(Twist, '/turtle1/cmd_vel', 10)
    try:
        sleep(0.5)  # Allow local DDS discovery before starting the clock.
        start = monotonic()
        tick = 0
        previous = None
        while rclpy.ok():
            sleep(max(0.0, start + tick / 20 - monotonic()))
            elapsed = monotonic() - start
            if elapsed >= 24.0:
                publisher.publish(Twist())
                node.get_logger().info(f't={elapsed:.3f} s  2 laps complete  STOP')
                sleep(0.1)
                break
            edge = int(elapsed // 3)
            turning = elapsed - 3 * edge >= 2.0
            cmd = Twist()
            if turning:
                cmd.angular.z = pi / 2
            else:
                cmd.linear.x = 1.5
            publisher.publish(cmd)
            if previous != (edge, turning):
                phase = 'TURN LEFT  w=1.5708 rad/s' if turning else 'STRAIGHT   v=1.5000 m/s'
                node.get_logger().info(
                    f't={elapsed:6.3f} s  lap {edge // 4 + 1}  edge {edge % 4 + 1}  {phase}')
                previous = edge, turning
            tick = int(elapsed * 20) + 1
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            publisher.publish(Twist())
        node.destroy_node()
        rclpy.try_shutdown()
