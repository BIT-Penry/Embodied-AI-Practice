# Homework 2-2：Turtlesim 方形轨迹的开环与闭环控制

> **日期**　2026-12-31<br>
> **运行环境**　Ubuntu 24.04.1 LTS | ROS 2 Jazzy LTS | Python 3.12.3 | TigerVNC / noVNC，DISPLAY=:1<br>
> **交付物索引**　[主报告](./homework2-2.md) | [开环控制](./src/turtle_traj_control/turtle_traj_control/open_loop_trajectory.py) | [闭环控制](./src/turtle_traj_control/turtle_traj_control/closed_loop_trajectory.py) | [独立记录器](./src/turtle_traj_control/turtle_traj_control/pose_recorder.py) | [分析脚本](./src/analyze_open_vs_closed.py) | [数据](./data/) | [实验图](./images/)<br>
> **Git 仓库地址**　[https://github.com/BIT-Penry/Embodied-AI-Practice](https://github.com/BIT-Penry/Embodied-AI-Practice)

## 0. 任务清单

| 编号 | 任务类型 | 核心内容 | 状态 |
| :---: | :--- | :--- | :---: |
| 1 | 开环控制 | 按时间执行两圈方形轨迹，验证无位姿订阅 | 已完成 |
| 2 | 闭环控制 | 按航点反馈跟踪并恢复初始航向 | 已完成 |
| 3 | 实验分析 | 比较无扰动与同一时刻施扰的误差和恢复过程 | 已完成 |
| 4 | 版本控制 | 整理源码、原始数据、图件与 Git 提交记录 | 已完成 |

---

## 1. 开环轨迹控制

两段方形轨迹动图为控制器重新运行时的窗口实录。量化结果与扰动回放均使用原始 CSV。

### 1.1 任务目标与运动学

海龟从重置位姿出发，逆时针走两圈边长 3.0 m 的正方形，并在最后一次左转后停车。令 $v$ 为沿机体前向的线速度， $\omega$ 为角速度。将前向速度投影到世界坐标系，得到独轮车模型

$$
\dot{x}=v\cos\theta,\qquad \dot{y}=v\sin\theta,\qquad \dot{\theta}=\omega.
$$

直行与原地左转分别使用以下速度和持续时间。

$$
v=1.5\ \mathrm{m/s},\qquad \omega=0,\qquad t_{\mathrm{line}}=\frac{L}{v}=2.0\ \mathrm{s}.
$$

$$
v=0,\qquad \omega=\frac{\pi}{2}\ \mathrm{rad/s},\qquad t_{\mathrm{turn}}=\frac{\pi/2}{\omega}=1.0\ \mathrm{s}.
$$

两圈共 8 组直行和转向，总时长为 24.0 s。

### 1.2 核心实现

[开环节点](./src/turtle_traj_control/turtle_traj_control/open_loop_trajectory.py)以单调时钟计算经过时间，按 20 Hz 向 `/turtle1/cmd_vel` 发布 `geometry_msgs/msg/Twist`。每 3 s 切换一条边，最后发布零速度并退出。

```python
edge = int(elapsed // 3)
turning = elapsed - 3 * edge >= 2.0
cmd = Twist()
if turning:
    cmd.angular.z = pi / 2
else:
    cmd.linear.x = 1.5
publisher.publish(cmd)
```

### 1.3 运行与结果验证

把 [turtle_traj_control](./src/turtle_traj_control/) 放入 ROS 2 工作区的 src 目录。各终端均使用系统 Python，加载 Jazzy 和工作区。构建只需执行一次。

```bash
unset CONDA_PREFIX CONDA_DEFAULT_ENV CONDA_SHLVL PYTHONPATH PYOPENGL_PLATFORM
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export DISPLAY=:1 XDG_RUNTIME_DIR=/tmp/runtime-root QT_X11_NO_MITSHM=1
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
colcon build --packages-select turtle_traj_control
source install/setup.bash
```

先在独立终端运行 `ros2 run turtlesim turtlesim_node`。每组先重置，再启动记录器，收到初始位姿后从另一终端启动控制器。记录器独占创建新文件，复现时请使用未占用的输出路径。

```bash
ros2 service call /reset std_srvs/srv/Empty {}
ros2 run turtle_traj_control pose_recorder /tmp/open_loop_replay.csv
# 在另一终端运行
ros2 run turtle_traj_control open_loop_trajectory
# 运动期间从第三个终端检查
ros2 node info /open_loop_trajectory
```

实测 `Subscribers` 为空，`Publishers` 包含 `/turtle1/cmd_vel`。读取位姿的是独立记录器，控制器没有接收测量值。两圈在 24.000 s 完成，停止后位置与起点相同。

**窗口实录**（4× 播放，10 fps）

![开环控制两圈方形轨迹](./images/t1_open_loop_turtlesim.gif)

![图 1 开环第二圈的八个运动阶段与终态位姿](./images/t1_open_loop_turtlesim.png)

---

## 2. 闭环轨迹控制与开环、闭环对比

### 2.1 参考航点与反馈律

[闭环节点](./src/turtle_traj_control/turtle_traj_control/closed_loop_trajectory.py)订阅 `/turtle1/pose`。从第一帧读取初始位姿。重置后两种控制器的起始位姿相同。

$$
(x_0,y_0,\theta_0)=(5.544444561004639,5.544444561004639,0).
$$

每圈依次跟踪以下四个航点，重复两轮。

$$
(x_0+3,y_0)\ \rightarrow\ (x_0+3,y_0+3)\ \rightarrow\ (x_0,y_0+3)\ \rightarrow\ (x_0,y_0).
$$

每 0.05 s 计算目标相对位移及目标方位与当前航向之差。用正弦和余弦将角差折回 $[-\pi,\pi]$ 区间，避免跨越角度边界时沿长弧旋转。

$$
\alpha=\mathrm{atan2}(d_y,d_x)-\theta.
$$

$$
e_d=\sqrt{d_x^2+d_y^2},\qquad
e_\theta=\mathrm{atan2}(\sin\alpha,\cos\alpha).
$$

角速度按航向误差比例调节，并限制在允许范围内。

$$
\omega=\mathrm{clip}(4e_\theta,-2,2).
$$

偏航过大时原地对准，其他情况下按目标在前向的投影调节速度。

$$
v=\begin{cases}
0,& |e_\theta|>0.10\ \mathrm{rad},\\
\mathrm{clip}(1.8e_d\cos e_\theta,0.12,1.8),& |e_\theta|\leq0.10\ \mathrm{rad}.
\end{cases}
$$

当 $e_d<0.025\ \mathrm{m}$ 时切换航点。最后一个航点到达后保持线速度为零，沿用角速度反馈恢复初始航向，满足以下条件后停车。

$$
\left|\mathrm{wrap}(\theta_0-\theta)\right|<0.015\ \mathrm{rad}.
$$

复现实验时重新重置并启动新记录器，改为运行 `ros2 run turtle_traj_control closed_loop_trajectory`。

**窗口实录**（4× 播放，10 fps）

![闭环跟踪八个航点并恢复初始航向](./images/t2_closed_loop_turtlesim.gif)

![图 2 闭环的八次航点到达记录与最终航向](./images/t2_closed_loop_turtlesim.png)

### 2.2 独立测量与误差定义

[记录器](./src/turtle_traj_control/turtle_traj_control/pose_recorder.py)同时监听位姿与速度话题。每次位姿回调保存相对时间、位置、航向和最近一次速度指令。速度列代表指令，不能当作独立测速结果。统计窗口从首条非零指令对应的位姿开始，到末次运动后的首个停车样本结束，排除启动和拍照停留。

[分析脚本](./src/analyze_open_vs_closed.py)将各位置 $p_i$ 投影到四条有限参考边，取到最近线段的欧氏距离。线段外的投影截断到端点，避免把越过角点的运动误判为沿边运动。

$$
e_{\perp,i}=\min_{j=1,\ldots,4}\mathrm{dist}(p_i,S_j),\qquad
\mathrm{RMSE}_{\perp}=\sqrt{\frac{1}{N}\sum_{i=1}^N e_{\perp,i}^2}.
$$

航点误差按直行转为原地转向的时刻，与顺序对应的目标角点比较。第四、八个航点分别给出两圈闭合误差。最终位置误差为起终点距离，航向误差为折回后的绝对角差。用含 NumPy、Matplotlib 和指定字体的绘图环境，在本作业目录运行 `python3 src/analyze_open_vs_closed.py` 可重建两份 JSON 和两张对比图。

### 2.3 无扰动实验

[开环原始记录](./data/open_loop_trace.csv) | [闭环原始记录](./data/closed_loop_trace.csv) | [全精度指标](./data/comparison_metrics.json)

| 指标 | 开环 | 闭环 |
|---|---:|---:|
| 终点位置误差 (m) | **0.000000** | 0.024843 |
| 航向误差 (rad) | **1.43592e-08** | 0.012036 |
| 航向误差 (°) | **8.22722e-07** | 0.689623 |
| 横向 RMSE (m) | 0.016622 | **0.006353** |
| 最大横向误差 (m) | 0.037698 | **0.022035** |
| 平均航点误差 (m) | **0.018850** | 0.024172 |
| 最大航点误差 (m) | 0.037699 | **0.024843** |
| 第一圈闭合误差 (m) | **0.000000** | 0.024657 |
| 第二圈闭合误差 (m) | **0.000000** | 0.024843 |
| 运动时长 (s) | **24.000069** | 30.847728 |
| 有效样本数 | 1501 | 1929 |

![图 3 两圈轨迹、起点局部放大、横向误差和终态比较](./images/t2_open_vs_closed_comparison.png)

闭环将横向 RMSE 降低 **61.78%**。开环两圈都回到了原点，但两次经过左上角时，横坐标相对起点均约为 −0.03770 m。相对边的位移在本次对称时序中抵消，所以终点误差为零仍可伴随明显的沿途偏差。仅看终点会漏掉这部分误差。

闭环在距航点不足 0.025 m 时就开始转向，终点残差 0.024843 m 落在容差内。最后的原地对齐只修正航向。提前切换使最大航点误差下降，但平均航点误差高于本次开环。闭环还要在接近目标时降速并等待航向收敛，实际用时更长。

### 2.4 同一时刻的外部扰动

两组均保留原控制器和两圈协议。独立计时程序以记录器首次观测到非零速度指令为时间原点，提前完成服务发现，将以下命令的实际请求安排在 $t=4.0\ \mathrm{s}$ 时刻，每组仅调用一次。

```bash
ros2 service call /turtle1/teleport_relative turtlesim/srv/TeleportRelative \
  "{linear: 0.4, angular: 0.45}"
```

开环、闭环请求分别在 4.000072 s 和 4.000077 s 发出。两条轨迹中首次检测到位置跳变的时刻为 4.015808 s 和 4.016424 s。图中虚线表示预定时刻，空心圆表示跳变后首个采样位置。两组的进度不同，施扰前的纵坐标分别约为 7.080 m 和 5.918 m，因此比较的是同一时刻的相同相对扰动。闭环在 4.064 s 暂停直行以纠偏，脚本排除跳变后 0.15 s 内的临时停车，保留 8 次实际航点到达。

[受扰开环记录](./data/open_loop_disturbed_trace.csv) | [受扰闭环记录](./data/closed_loop_disturbed_trace.csv) | [全精度指标](./data/disturbance_metrics.json)

| 指标 | 开环 | 闭环 |
|---|---:|---:|
| 终点位置误差 (m) | 1.129421 | **0.024839** |
| 航向误差 (rad) | 0.450000 | **0.013222** |
| 航向误差 (°) | 25.783100 | **0.757569** |
| 横向 RMSE (m) | 0.373334 | **0.034300** |
| 最大横向误差 (m) | 0.798054 | **0.189482** |
| 平均航点误差 (m) | 0.866726 | **0.024423** |
| 最大航点误差 (m) | 1.178985 | **0.024839** |
| 第一圈闭合误差 (m) | 1.129421 | **0.024836** |
| 第二圈闭合误差 (m) | 1.129421 | **0.024839** |
| 运动时长 (s) | **23.999994** | 31.151839 |
| 有效样本数 | 1501 | 1948 |

**实测数据回放**（4× 播放，10 fps）　两组按同一时间轴推进，箭头指示航向，方块表示该组已结束。

![扰动前后的轨迹与横向误差同步回放](./images/t2_disturbance_rejection.gif)

![图 4 施扰后开环轨迹持续偏移，闭环重新贴近参考边](./images/t2_disturbance_rejection.png)

开环继续执行原时间表，方向偏移一直保留到结束。第二圈回到偏移后的同一位置，两圈闭合误差均为 1.129421 m。曲线短暂接近零，是因为偏移轨迹穿过了参考边。闭环根据新位姿重新计算指向当前航点的方向，从 5.936 s 起，横向误差始终低于 0.025 m，最终位置误差为 0.024839 m。

### 2.5 工程讨论

- **模型准确性。** 开环依赖速度标定、执行周期和摩擦条件。对一条 3 m 的直线，小航向偏差 $\delta\theta$ 会产生约 $3\delta\theta$ m 的侧向偏差。对称抵消只说明本次终点重合，无法保证受到外力后仍能闭合。
- **反馈与时延。** 闭环依靠下一次位姿测量发现偏移。距离很小时，同样的横向噪声会引起更大的目标方位变化。测量滞后也会使转向指令继续作用，增加过冲和阈值附近反复切换的风险。
- **从仿真到实机。** 本实验直接读取仿真位姿，未模拟定位漂移、轮胎打滑和执行器加速度限制。迁移到实机时应先同步里程计和控制时钟，设置过期位姿停车保护，再用重复试验分别改变观测延迟、噪声和扰动相位，比较恢复时间与峰值误差。每个条件目前各有一次运行，不能由此推断不同地面或负载下的成功率。

---

## 3. 版本控制与交付

远端 [BIT-Penry/Embodied-AI-Practice](https://github.com/BIT-Penry/Embodied-AI-Practice) 对应 `origin`，提交分支为 `main`。仓库中保留两份作业的源码、图件和报告，以及本实验的四份 CSV 和两份 JSON。构建目录、运行缓存和临时日志不纳入提交。

```bash
git status -sb
git log -n 5 --oneline
git rev-parse HEAD
git ls-remote --heads origin
```

核验时将本地 HEAD 与远端 `refs/heads/main` 对照，并检查工作区是否干净。

### 3.1 首次推送核验记录

2026-12-31，执行 `git log -n 2 --oneline` 可定位两项交付。

- [8e02fd25c28fd1d56b755429c19142ec8d80f16e](https://github.com/BIT-Penry/Embodied-AI-Practice/commit/8e02fd25c28fd1d56b755429c19142ec8d80f16e) 提交 Homework 2-1 的图像节点、截图、报告、PDF 与 ZIP。
- [ee2339202cc2ef9241f4313c2b0d60c7b8725a04](https://github.com/BIT-Penry/Embodied-AI-Practice/commit/ee2339202cc2ef9241f4313c2b0d60c7b8725a04) 提交 Homework 2-2 的控制器、原始轨迹、分析脚本、对比图与报告。

首次 `git push origin main` 成功，回执为 `cba2bf7..ee23392  main -> main`。当时 `git ls-remote --heads origin main` 返回的完整哈希与第二项提交一致，工作区干净。本节作为后续文档提交单独记录，最新提交以仓库分支为准。
