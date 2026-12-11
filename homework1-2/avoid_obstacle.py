"""
Author: Penry
Date: 2026-12-11

Function: 2D robot obstacle avoidance simulation with causal range sensing and visualization.
"""

import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

LOCAL_TZ = ZoneInfo("Asia/Shanghai")


def move_forward(
    cur_pos: np.ndarray,
    velocity: np.ndarray,
    dt: float,
    rng: np.random.Generator,
    noise_std: float = 0.1,
) -> np.ndarray:
    """Propagate 2D robot position by one time step with Gaussian velocity noise."""
    velocity_noise = rng.normal(0.0, noise_std, size=cur_pos.shape)
    return cur_pos + (velocity + velocity_noise) * dt


def detect_obstacle(
    cur_pos: np.ndarray,
    obstacle_pos: np.ndarray,
    detection_range: float,
) -> tuple[bool, float]:
    """Check whether the obstacle is within the safety detection radius."""
    distance = float(np.linalg.norm(cur_pos - obstacle_pos))
    return distance <= detection_range, distance


def plot_simulation(
    pos_history: np.ndarray,
    time_history: np.ndarray,
    dist_history: np.ndarray,
    battery_history: np.ndarray,
    obstacle_pos: np.ndarray,
    detection_range: float,
    stop_reason: str,
    save_path: Path,
) -> None:
    """Plot 2D trajectory with safety boundary and distance/battery time series."""
    save_path.parent.mkdir(parents=True, exist_ok=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=150)
    fig.suptitle(f"2D Obstacle Avoidance Simulation ({stop_reason})", fontsize=13, fontweight="bold")

    # Left subplot: 2D X-Y trajectory & circular safety zone
    ax1.plot(pos_history[:, 0], pos_history[:, 1], "-o", color="#1f77b4", markersize=3, linewidth=1.8, label="Robot Trajectory")
    ax1.scatter(pos_history[0, 0], pos_history[0, 1], color="#2ca02c", s=70, zorder=5, label="Start")
    ax1.scatter(pos_history[-1, 0], pos_history[-1, 1], color="#ff7f0e", marker="*", s=150, zorder=6, label="Emergency Stop")
    ax1.scatter(obstacle_pos[0], obstacle_pos[1], color="#d62728", marker="X", s=110, zorder=6, label="Obstacle")

    safety_circle = plt.Circle(
        (obstacle_pos[0], obstacle_pos[1]),
        detection_range,
        color="#d62728",
        fill=True,
        alpha=0.12,
    )
    safety_border = plt.Circle(
        (obstacle_pos[0], obstacle_pos[1]),
        detection_range,
        color="#d62728",
        fill=False,
        linestyle="--",
        linewidth=1.5,
        label=f"Safety Range ({detection_range:.1f} m)",
    )
    ax1.add_patch(safety_circle)
    ax1.add_patch(safety_border)

    ax1.set_title("2D Plane Trajectory & Safety Boundary")
    ax1.set_xlabel("X Position (m)")
    ax1.set_ylabel("Y Position (m)")
    ax1.set_aspect("equal", adjustable="datalim")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="upper left", fontsize=8.5)

    # Right subplot: Distance to obstacle (left y-axis) & Battery level (right y-axis)
    line1 = ax2.plot(time_history, dist_history, color="#1f77b4", linewidth=2.0, label="Distance to Obstacle (m)")
    line2 = ax2.axhline(detection_range, color="#d62728", linestyle="--", linewidth=1.4, label=f"Safety Threshold ({detection_range:.1f} m)")
    ax2.scatter(time_history[-1], dist_history[-1], color="#ff7f0e", marker="*", s=130, zorder=5)
    ax2.set_title("Obstacle Distance & Battery Over Time")
    ax2.set_xlabel("Simulation Time (s)")
    ax2.set_ylabel("Distance to Obstacle (m)", color="#1f77b4")
    ax2.tick_params(axis="y", labelcolor="#1f77b4")
    ax2.grid(True, linestyle=":", alpha=0.6)

    ax2_twin = ax2.twinx()
    line3 = ax2_twin.plot(time_history, battery_history, color="#2ca02c", linestyle="-.", linewidth=1.8, label="Battery Level (%)")
    ax2_twin.set_ylabel("Battery Level (%)", color="#2ca02c")
    ax2_twin.tick_params(axis="y", labelcolor="#2ca02c")
    ax2_twin.set_ylim(0.0, 105.0)

    lines = line1 + [line2] + line3
    labels = [ln.get_label() for ln in lines]
    ax2.legend(lines, labels, loc="center right", fontsize=8.5)

    fig.tight_layout()
    fig.savefig(save_path, bbox_inches="tight")
    plt.close(fig)


def main(
    robot_name: str = "robot1",
    initial_pos: np.ndarray | None = None,
    velocity: np.ndarray | None = None,
    obstacle_pos: np.ndarray | None = None,
    battery_level: float = 100.0,
    min_battery: float = 10.0,
    cost_battery: float = 0.1,
    dt: float = 0.1,
    detection_range: float = 1.0,
    max_steps: int = 500,
    seed: int | None = 42,
    realtime: bool = True,
) -> Path:
    """Run 2D causal obstacle-avoidance simulation and export visualization plot."""
    cur_pos = np.array([0.0, 0.0], dtype=float) if initial_pos is None else np.asarray(initial_pos, dtype=float).copy()
    vel = np.array([1.0, 0.0], dtype=float) if velocity is None else np.asarray(velocity, dtype=float).copy()
    obs_pos = np.array([6.0, 0.0], dtype=float) if obstacle_pos is None else np.asarray(obstacle_pos, dtype=float).copy()
    rng = np.random.default_rng(seed)

    print(f"Starting {robot_name} at {cur_pos.tolist()} | velocity={vel.tolist()} m/s | dt={dt}s")
    print(f"Obstacle at {obs_pos.tolist()} | safety range={detection_range:.2f}m | seed={seed}")

    pos_history: list[np.ndarray] = []
    time_history: list[float] = []
    dist_history: list[float] = []
    battery_history: list[float] = []
    stop_reason = "Max steps reached"

    for step in range(max_steps + 1):
        sim_t = step * dt
        now_str = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        is_blocked, cur_dist = detect_obstacle(cur_pos, obs_pos, detection_range)

        pos_history.append(cur_pos.copy())
        time_history.append(sim_t)
        dist_history.append(cur_dist)
        battery_history.append(battery_level)

        if is_blocked:
            stop_reason = f"Obstacle Emergency Stop at t={sim_t:.1f}s"
            print(
                f"WARNING: Obstacle detected! | t={sim_t:.1f}s | "
                f"Pos=({cur_pos[0]:.2f}, {cur_pos[1]:.2f})m | "
                f"Dist={cur_dist:.2f}m <= {detection_range:.2f}m | "
                f"Battery={battery_level:.1f}% | Time={now_str}"
            )
            print(f"Emergency stop executed for {robot_name}.")
            break

        if battery_level <= min_battery:
            stop_reason = f"Low Battery Stop at t={sim_t:.1f}s"
            print(
                f"WARNING: {robot_name} battery low ({battery_level:.1f}% <= {min_battery:.1f}%) | "
                f"t={sim_t:.1f}s | Time={now_str}. Stopping."
            )
            break

        print(
            f"Status: Moving | t={sim_t:.1f}s | "
            f"Pos=({cur_pos[0]:.2f}, {cur_pos[1]:.2f})m | "
            f"Dist={cur_dist:.2f}m | Battery={battery_level:.1f}% | Time={now_str}"
        )

        cur_pos = move_forward(cur_pos, vel, dt, rng)
        battery_level = max(0.0, battery_level - cost_battery)

        if realtime:
            time.sleep(dt)

    save_path = Path(__file__).resolve().parent / "images" / "t2_avoid_obstacle.png"
    plot_simulation(
        pos_history=np.asarray(pos_history),
        time_history=np.asarray(time_history),
        dist_history=np.asarray(dist_history),
        battery_history=np.asarray(battery_history),
        obstacle_pos=obs_pos,
        detection_range=detection_range,
        stop_reason=stop_reason,
        save_path=save_path,
    )
    print(f"Visualization saved to: {save_path}")
    return save_path


if __name__ == "__main__":
    main()
