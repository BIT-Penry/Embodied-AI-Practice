"""Record each pose with the most recently received velocity command."""

import argparse
import csv
from pathlib import Path
import sys
from time import monotonic

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.utilities import remove_ros_args
from turtlesim.msg import Pose


class PoseRecorder(Node):
    def __init__(self, file):
        super().__init__('pose_recorder')
        self.writer = csv.writer(file)
        self.writer.writerow(['t_rel', 'x', 'y', 'theta', 'linear_v', 'angular_v'])
        self.start = None
        self.cmd = Twist()
        self.create_subscription(Twist, '/turtle1/cmd_vel', self.command, 10)
        self.create_subscription(Pose, '/turtle1/pose', self.record, 10)

    def command(self, cmd):
        self.cmd = cmd

    def record(self, pose):
        now = monotonic()
        if self.start is None:
            self.start = now
            self.get_logger().info(f'Start pose: {pose.x:.6f} {pose.y:.6f} {pose.theta:.6f}')
        self.writer.writerow([f'{now-self.start:.9f}', pose.x, pose.y, pose.theta,
                              self.cmd.linear.x, self.cmd.angular.z])


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_path', type=Path)
    argv = sys.argv if args is None else [sys.argv[0], *args]
    path = parser.parse_args(remove_ros_args(args=argv)[1:]).csv_path
    with path.open('x', newline='', buffering=1) as file:
        rclpy.init(args=args)
        node = PoseRecorder(file)
        try:
            rclpy.spin(node)
        except (KeyboardInterrupt, ExternalShutdownException):
            pass
        finally:
            node.destroy_node()
            rclpy.try_shutdown()
