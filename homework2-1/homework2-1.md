# Homework 2-1：ROS 2 环境验证、海龟控制与视觉数据流

> **日期**　2026-12-31<br>
> **运行环境**　Ubuntu 24.04.1 LTS | ROS 2 Jazzy LTS | Python 3.12.3 | TigerVNC / noVNC，DISPLAY=:1<br>
> **交付物索引**　[主报告](./homework2-1.md) | [PDF](./homework2-1.pdf) | [ZIP](./homework2-1.zip) | [源码包](./src/image_stream_demo/) | [实验图](./images/)

## 0. 任务清单

| 编号 | 任务类型 | 核心内容 | 状态 |
| :---: | :--- | :--- | :---: |
| 1 | 环境部署 | 验证节点发现与跨语言消息收发 | 已完成 |
| 2 | 仿真控制 | 键盘走折线，命令行发布速度走圆 | 已完成 |
| 3 | 视觉通信 | 发布、解码、处理、显示与通信图核验 | 已完成 |
| 4 | 作业交付 | 整理报告、原图、源码和压缩包 | 已完成 |

---

## 1. 环境部署

### 1.1 任务目标与版本选择

题目中的 `roscore` 来自 ROS 1。ROS 1 的最后一个发行版 [Noetic 已于 2025 年 5 月 31 日结束支持](https://index.ros.org/r/rosconsole/)。本机运行 Ubuntu 24.04.1 LTS，采用[支持 Ubuntu Noble 的 ROS 2 Jazzy](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Installation/Ubuntu-Install-Debs.rst)。

ROS 1 节点向 Master 注册并查询连接信息。实验中的 ROS 2 使用 Fast DDS。[节点发现](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Basic/About-Discovery.rst)由中间件自动完成，参与者发现后交换端点信息，话题、类型和 QoS 兼容时建立通信。无需启动 `roscore`。ROS 2 CLI 守护进程缓存计算图，便于查询；图像和其他业务消息不经它转发。

### 1.2 环境与复现命令

各终端先加载系统 Python 环境，并将发现范围限制在本机。

```bash
unset CONDA_PREFIX CONDA_DEFAULT_ENV CONDA_SHLVL PYTHONPATH PYOPENGL_PLATFORM
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export DISPLAY=:1 XDG_RUNTIME_DIR=/tmp/runtime-root QT_X11_NO_MITSHM=1
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
printenv | grep -E "ROS_DISTRO|ROS_VERSION|ROS_AUTOMATIC_DISCOVERY_RANGE"
ros2 daemon status
```

实测 `ROS_VERSION=2`、`ROS_DISTRO=jazzy`、`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`。初始返回 `The daemon is not running`，测试期间启动 CLI 守护进程后返回 `The daemon is running`。结束后恢复初始状态。

### 1.3 运行与结果验证

在两个终端分别运行 `ros2 run demo_nodes_cpp talker` 和 `ros2 run demo_nodes_py listener`。第三个终端运行 `ros2 node list` 和 `ros2 topic list`，查到节点 `/listener`、`/talker`，话题 `/chatter`、`/parameter_events`、`/rosout`。发布和接收日志中编号 2、3 均一一对应。

```text
[1798724534.783741722] [talker]: Publishing: 'Hello World: 3'
[1798724534.784567871] [listener]: I heard: [Hello World: 3]
```

![图 1 环境变量、节点发现及同编号消息的发布和接收](./images/t1_ros2_env.png)

---

## 2. Turtlesim 例程

以下动图为同一实验配置的补充实录。原始位姿和图像收发统计以静态截图及对应日志为准。

### 2.1 键盘控制

在独立终端运行 `ros2 run turtlesim turtlesim_node` 和 `ros2 run turtlesim turtle_teleop_key`。通过伪终端向后者依次发送 ↑、←、↑、←、↑、→、↑、→、↑ 的按键序列。向前运动和原地转向交替，形成折线。

**窗口实录**（2× 播放，10 fps）

![键盘控制折线](./images/t2_turtle_teleop.gif)

![图 2 键盘控制轨迹与停止后的位姿](./images/t2_turtle_teleop.png)

### 2.2 命令行发布速度

停止键盘节点并重置画布。ROS 2 的 `ros2 topic pub` 对应 ROS 1 的 `rostopic pub`。以 1 Hz 重复发送恒定速度指令，线速度为 2.0 m/s，角速度为 1.8 rad/s。由速度可得理想圆半径和周期。

$$
r=\frac{v}{\omega}\approx1.111\ \mathrm{m},\qquad
T=\frac{2\pi}{\omega}\approx3.491\ \mathrm{s}.
$$

发布频率与转圈频率含义不同。

```bash
ros2 service call /reset std_srvs/srv/Empty {}
ros2 topic pub --rate 1 /turtle1/cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 2.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 1.8}}"
```

**窗口实录**（2× 播放，10 fps）

![发布速度指令画圆](./images/t2_turtle_topic_pub.gif)

![图 3 恒速圆轨迹与运动中的一次位姿采样](./images/t2_turtle_topic_pub.png)

### 2.3 运行与结果验证

另开终端执行 `ros2 topic echo /turtle1/pose --once` 和 `ros2 topic info /turtle1/cmd_vel`。两次速度话题类型均为 `geometry_msgs/msg/Twist`，发布者与订阅者各 1 个。下表记录各截图对应的最后一次读取，圆轨迹采样发生在发布期间。

| 操作 | $x$ (m) | $y$ (m) | $\theta$ (rad) | 线速度 (m/s) | 角速度 (rad/s) |
|---|---:|---:|---:|---:|---:|
| 键盘折线 | 6.771496295928955 | 9.554503440856934 | −0.03200000151991844 | 0 | 0 |
| 话题画圆 | 6.292661666870117 | 5.848865032196045 | 0.7440146803855896 | 2.0 | 1.7999999523162842 |

---

## 3. 视觉数据流

### 3.1 节点与接口

[发布节点](./src/image_stream_demo/image_stream_demo/image_publisher.py)生成带标定网格、色条、运动目标、帧号和时间戳的测试图。[订阅节点](./src/image_stream_demo/image_stream_demo/image_subscriber.py)在回调入口记录到达时间，解码后在右侧小窗绘制 Canny 边缘，并叠加帧率和延迟，随后发布和显示处理结果。

| 话题 | 发布者 | 接收或用途 | 消息类型 |
|---|---|---|---|
| `/camera/image_raw` | `/image_publisher` | `/image_subscriber` | `sensor_msgs/msg/Image` |
| `/camera/image_processed` | `/image_subscriber` | 下游处理接口 | `sensor_msgs/msg/Image` |

两路实测图像均为 640 × 480，编码 `bgr8`，坐标系 `camera_optical_frame`，每行 1,920 字节，每帧像素数据 921,600 字节。发布周期 0.1 s，对应 10 Hz。处理结果沿用原始消息头，便于按时间戳关联。图中虚线表示发现和匹配，实线表示数据流。

![图 4 ROS 2 视觉链路及两代 ROS 发现机制](./images/t3_ros2_vision_pipeline.png)

### 3.2 核心实现与复现

发布端将 OpenCV 数组转为图像消息并设置时间戳和坐标系。

```python
msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
msg.header.stamp = stamp
msg.header.frame_id = 'camera_optical_frame'
self.publisher.publish(msg)
```

订阅端关键语句如下，省略异常处理和帧率窗口更新。

```python
received = self.get_clock().now()
latency = (received - Time.from_msg(msg.header.stamp)).nanoseconds / 1e6
frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8').copy()
self.overlay(frame, fps, latency)
processed = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
processed.header = msg.header
self.publisher.publish(processed)
cv2.imshow(WINDOW, frame)
```

将[源码包](./src/image_stream_demo/)放入工作区的 src 目录，在工作区根目录构建。各终端加载第 1 节环境和工作区后，分别执行最后三条命令。

```bash
colcon build --packages-select image_stream_demo
source install/setup.bash
ros2 run image_stream_demo image_publisher
ros2 run image_stream_demo image_subscriber
rqt_graph
```

### 3.3 运行与结果验证

订阅端每 10 帧输出一次统计。帧率用最近最多 21 个到达时刻计算。

$$
f=\frac{n-1}{t_n-t_1}.
$$

延迟从发布端生成 ROS 时间戳算至订阅回调入口，包含部分制帧、转换和传输时间，不含后续边缘处理、窗口刷新及 VNC 显示时间。

**窗口实录**（2× 播放，10 fps）

![实时图像、边缘预览与接收统计](./images/t3_image_pubsub.gif)

![图 5 订阅端实时图像、Canny 局部预览与收发日志](./images/t3_image_pubsub.png)

| 观测范围 | 统计条数 | 平均帧率 (Hz) | 平均延迟 (ms) | 低于 10 ms |
|---|---:|---:|---:|---:|
| 截图内第 70 至 110 帧，每 10 帧采样 | 5 | 10.00 | **1.137** | **5/5** |
| 全程第 10 至 360 帧，每 10 帧采样 | 36 | 10.006 | 1.777 | 34/36 |

截图中的五次延迟依次为 0.943、1.025、1.305、1.303、1.111 ms，帧率均为 10.00 Hz。全程第 270、290 帧分别出现 11.517、11.727 ms 的瞬时峰值。日志只能说明已记录的采样分布，无法证明每帧延迟均低于 10 ms，也无法仅凭两次峰值定位原因。

在 rqt_graph 选择 Nodes/Topics (all)，取消隐藏末端话题。计算图完整显示了两个节点和两路话题。`ros2 node list` 同时列出工具节点 `/rqt_gui_py_node_515105`，`ros2 topic list` 还列出 `/parameter_events` 与 `/rosout`。退出后 `ros2 node list --no-daemon` 返回空列表。

![图 6 发布节点、原始图像话题、订阅节点及处理结果话题](./images/t3_rqt_graph.png)

---

## 4. 交付打包

- [PDF 报告](./homework2-1.pdf)共 6 页，依次展示实验概览、环境与发现、两种海龟控制、视觉架构、实时图像与计算图、代码与测量结果。
- [ZIP 压缩包](./homework2-1.zip)以 homework2-1 为根目录，包含 PDF、Markdown、[6 张 PNG 和 3 段 GIF](./images/)及 [7 个 ROS 2 包文件](./src/image_stream_demo/)，合计 18 个文件。解压后保留目录结构即可离线阅读报告和查看源码。
