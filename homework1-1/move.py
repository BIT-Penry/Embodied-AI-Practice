"""
Author: Penry
Date: 2026-12-11

Function: Define a simple movement function for a robot.
"""

import random
import time
from datetime import datetime
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Asia/Shanghai")


def move_forward(cur_pos, speed):
    """
    Moves the robot forward by a certain speed, with some random noise added to simulate real-world conditions.

    Parameters:
    cur_pos (float): The current position of the robot.
    speed (float): The speed at which the robot is moving.
    """
    noise = random.uniform(-0.1, 0.1)
    move_distance = speed + noise
    new_pos = cur_pos + move_distance
    return new_pos


def main(
        robot_name: str = "robot_learn",
        cur_pos: float = 0.0,
        battery_level: float = 100.0,
        is_running: bool = True,
        cost_battery: float = 5,
        speed: float = 1.0
):
    print(f'{robot_name} starts at {cur_pos}m.')
    while is_running:
        now_time = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        if battery_level <= 20.0:
            print(f"Warning: {robot_name} has been out of power | Time: {now_time}")
            is_running = False
            break

        cur_pos = move_forward(cur_pos, speed)
        battery_level -= cost_battery

        print(f"Status: Moving | Pos: {cur_pos:.2f}m | Battery: {battery_level:.1f}% | Time: {now_time}")

        time.sleep(1)


if __name__ == "__main__":
    main()