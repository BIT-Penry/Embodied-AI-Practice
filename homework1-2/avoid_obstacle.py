"""
Author: Penry
Date: 2026-12-11

Function: 2D robot obstacle avoidance simulation with causal range sensing and visualization.
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

LOCAL_TZ = ZoneInfo("Asia/Shanghai")


@dataclass(frozen=True)
class SimConfig:
    """Immutable physical and simulation parameters."""

    name: str = "robot1"
    start_pos: tuple[float, float] = (0.0, 0.0)
    velocity: tuple[float, float] = (1.0, 0.0)
    obstacle_pos: tuple[float, float] = (6.0, 0.0)
    detection_range: float = 1.0
    dt: float = 0.1
    noise_std: float = 0.1
    battery: float = 100.0
    min_battery: float = 10.0
    cost_battery: float = 0.1
    max_steps: int = 500
    seed: int | None = 42
    realtime: bool = True


@dataclass
class Trajectory:
    """Recorded time series of a single simulation rollout."""

    times: list[float] = field(default_factory=list)
    pos_list: list[np.ndarray] = field(default_factory=list)
    dists: list[float] = field(default_factory=list)
    batteries: list[float] = field(default_factory=list)
    stop_reason: str = "Max steps reached"

    def record(self, sim_t: float, pos: np.ndarray, dist: float, battery: float) -> None:
        self.times.append(sim_t)
        self.pos_list.append(pos.copy())
        self.dists.append(dist)
        self.batteries.append(battery)

    @property
    def positions(self) -> np.ndarray:
        return np.asarray(self.pos_list)


class Robot2D:
    """2D planar mobile robot with noisy kinematics and range sensing."""

    def __init__(self, cfg: SimConfig) -> None:
        self.cfg = cfg
        self.pos = np.array(cfg.start_pos, dtype=float)
        self.vel = np.array(cfg.velocity, dtype=float)
        self.battery = cfg.battery
        self._rng = np.random.default_rng(cfg.seed)

    @property
    def is_low_battery(self) -> bool:
        return self.battery <= self.cfg.min_battery

    def dist_to(self, target: np.ndarray) -> float:
        return float(np.linalg.norm(self.pos - target))

    def detect_obstacle(self, obstacle: np.ndarray) -> tuple[bool, float]:
        dist = self.dist_to(obstacle)
        return dist <= self.cfg.detection_range, dist

    def step(self) -> None:
        noise = self._rng.normal(0.0, self.cfg.noise_std, size=self.pos.shape)
        self.pos = self.pos + (self.vel + noise) * self.cfg.dt
        self.battery = max(0.0, self.battery - self.cfg.cost_battery)


def simulate(cfg: SimConfig) -> Trajectory:
    """Run causal sense-decide-act loop until emergency stop or timeout."""
    robot = Robot2D(cfg)
    obstacle = np.array(cfg.obstacle_pos, dtype=float)
    traj = Trajectory()

    print(f"Starting {cfg.name} at {cfg.start_pos} | vel={cfg.velocity} m/s | dt={cfg.dt}s")
    print(f"Obstacle at {cfg.obstacle_pos} | safety range={cfg.detection_range:.2f}m | seed={cfg.seed}")

    for step_idx in range(cfg.max_steps + 1):
        sim_t = step_idx * cfg.dt
        now = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        blocked, dist = robot.detect_obstacle(obstacle)
        traj.record(sim_t, robot.pos, dist, robot.battery)

        state_str = (
            f"t={sim_t:.1f}s | Pos=({robot.pos[0]:.2f}, {robot.pos[1]:.2f})m | "
            f"Dist={dist:.2f}m | Battery={robot.battery:.1f}% | Time={now}"
        )
        if blocked:
            traj.stop_reason = f"Obstacle Emergency Stop at t={sim_t:.1f}s"
            print(f"WARNING: Obstacle detected! | {state_str} (<= {cfg.detection_range:.2f}m)")
            print(f"Emergency stop executed for {cfg.name}.")
            break

        if robot.is_low_battery:
            traj.stop_reason = f"Low Battery Stop at t={sim_t:.1f}s"
            print(f"WARNING: {cfg.name} battery low! | {state_str}")
            break

        print(f"Status: Moving | {state_str}")
        robot.step()
        if cfg.realtime:
            time.sleep(cfg.dt)

    return traj


def plot_result(cfg: SimConfig, traj: Trajectory, save_path: Path) -> None:
    """Render 2D trajectory with safety circle and distance/battery time series."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    pos = traj.positions

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=150)
    fig.suptitle(f"2D Obstacle Avoidance Simulation ({traj.stop_reason})", fontsize=13, fontweight="bold")

    # Left: 2D trajectory & circular safety boundary
    ax1.plot(pos[:, 0], pos[:, 1], "-o", color="#1f77b4", ms=3, lw=1.8, label="Robot Trajectory")
    ax1.scatter(*pos[0], color="#2ca02c", s=70, zorder=5, label="Start")
    ax1.scatter(*pos[-1], color="#ff7f0e", marker="*", s=150, zorder=6, label="Emergency Stop")
    ax1.scatter(*cfg.obstacle_pos, color="#d62728", marker="X", s=110, zorder=6, label="Obstacle")
    ax1.add_patch(
        plt.Circle(
            cfg.obstacle_pos,
            cfg.detection_range,
            facecolor=(0.84, 0.15, 0.16, 0.12),
            edgecolor="#d62728",
            ls="--",
            lw=1.5,
            label=f"Safety Range ({cfg.detection_range:.1f} m)",
        )
    )
    ax1.set(title="2D Plane Trajectory & Safety Boundary", xlabel="X Position (m)", ylabel="Y Position (m)")
    ax1.set_aspect("equal", adjustable="datalim")
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="upper left", fontsize=8.5)

    # Right: Obstacle distance (left axis) & battery level (right axis)
    l1 = ax2.plot(traj.times, traj.dists, color="#1f77b4", lw=2.0, label="Distance to Obstacle (m)")
    l2 = ax2.axhline(cfg.detection_range, color="#d62728", ls="--", lw=1.4, label=f"Safety Threshold ({cfg.detection_range:.1f} m)")
    ax2.scatter(traj.times[-1], traj.dists[-1], color="#ff7f0e", marker="*", s=130, zorder=5)
    ax2.set(title="Obstacle Distance & Battery Over Time", xlabel="Simulation Time (s)", ylabel="Distance to Obstacle (m)")
    ax2.yaxis.label.set_color("#1f77b4")
    ax2.tick_params(axis="y", labelcolor="#1f77b4")
    ax2.grid(True, ls=":", alpha=0.6)

    ax2_r = ax2.twinx()
    l3 = ax2_r.plot(traj.times, traj.batteries, color="#2ca02c", ls="-.", lw=1.8, label="Battery Level (%)")
    ax2_r.set(ylabel="Battery Level (%)", ylim=(0.0, 105.0))
    ax2_r.yaxis.label.set_color("#2ca02c")
    ax2_r.tick_params(axis="y", labelcolor="#2ca02c")

    lines = l1 + [l2] + l3
    ax2.legend(lines, [ln.get_label() for ln in lines], loc="center right", fontsize=8.5)

    fig.tight_layout()
    fig.savefig(save_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    cfg = SimConfig()
    traj = simulate(cfg)
    save_path = Path(__file__).resolve().parent / "images" / "t2_avoid_obstacle.png"
    plot_result(cfg, traj, save_path)
    print(f"Visualization saved to: {save_path}")


if __name__ == "__main__":
    main()
