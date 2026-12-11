# Homework 1-2：终端优化、简易避障仿真可视化与 Git 版本控制

> **日期**：2026-12-11  
> **运行环境**：Ubuntu 24.04.1 LTS (Noble Numbat) | VS Code Remote-SSH | Conda `isaaclab` (Python 3.12.16)  
> **交付物索引**：[主报告](./homework1-2.md) | 源码：[avoid_obstacle.py](./avoid_obstacle.py) | 媒体：`./images/`  
> **Git 仓库地址**：[https://github.com/BIT-Penry/Embodied-AI-Practice](https://github.com/BIT-Penry/Embodied-AI-Practice)

## 0. 任务清单

| 编号 | 任务类型 | 核心内容 | 状态 |
| :---: | :--- | :--- | :---: |
| 1 | 终端优化 | 修改 `~/.bashrc` 配置常用指令 `alias`（别名），并注释说明其执行原理 | 已完成 |
| 2 | 仿真开发 | 在仿真器中新增 `obstacle_pos` 避障停机逻辑、警告日志与可视化输出 | 已完成 |
| 3 | 版本控制 | 初始化 Git 仓库，将代码 Commit 并推送至 Gitee / GitHub | 已完成 |
| 4 | 作业交付 | 整理并提交远程 Git 仓库地址 | 已完成 |

---

## 1. 终端优化：`.bashrc` 配置自定义 `alias`

### 1.1 任务目标

修改 `~/.bashrc` 文件，为日常高频指令设置简洁易用的 `alias`（别名），通过规范注释说明 `.bashrc` 加载机制与 `alias` 词法展开原理，并验证生效。

### 1.2 核心原理
1. `.bashrc` 的简单陈述：
    - 进程内存隔离：每个终端窗口都对应一个独立的 `bash` 进程，别名表存在该进程自己的内存中。
    - 加载：打开新的交互式终端的时候，`bash` 会自动读取 `~/.bashrc` 初始化内存空间。
    - 改完之后要 `source ~/.bashrc`：因为 `source ~/.bashrc` 会刷新当前 `shell` 进程的内存表，可以在当前 `bash` 生效，但如果你用 `bash ~/.bashrc`，相当于是创建了一个子进程去跑脚本，子进程退出后内存释放，当前终端窗口不会刷新内存。

2. `alias` 的执行原理：
    - 输入命令行：`ll /tmp`；
    - 词法划分：拆出第一个词和后续参数；
    - 别名展开：查找当前 `shell` 内存中的别名表，命中 `ll` 替换为 `ls -alF`，然后拼成 `ls -alF /tmp`；
    - 各类展开：`~` 展开、变量（`$VAR`）展开、命令替换；
    - 重定向与管道解析：`>`、`|`、`&&`；
    - 命令查找执行。

3. `alias` 的注意事项：
    - 等号两侧严禁有空格：`alias gpu='nvidia-smi'`，绝对不能写成 `alias gpu = 'nvidia-smi'`，因为解析的时候会把 `=` 当成 `gpu` 的参数。
    - 默认用单引号：`alias t='echo $(date)'`，单引号每次调用都会更新输出，而如果你用`alias t="echo $(date)"`，会在你 `source` 之后就定死，不会更新。
    - 不要盲目覆盖系统核心命令：最典型的反例是设置 `alias rm='rm -i'`，容易养成换机器操作时误删的风险。
    - 非交互脚本默认不生效：比如你自己写了一个脚本，在 `.sh` 里面直接调用 `.bashrc` 里面的别名，会直接报 `command not found`。


### 1.3 新增配置
- **新增配置片段**（摘自 `~/.bashrc`）：

```bash
# 文件浏览与目录导航
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'
alias ..='cd ..'
alias ...='cd ../..'

# GPU监控
alias gpu='nvidia-smi'
alias gpul='watch -n 1 nvidia-smi'

# Git快捷查询
alias gs='git status -sb'
alias gl='git log --oneline --graph -n 10'
```

| 别名 | 展开命令 | 用途说明 |
| :--- | :--- | :--- |
| `ll` | `ls -alF` | 详细列出当前目录全部文件（含隐藏文件与类型标识） |
| `la` | `ls -A` | 列出所有文件（含隐藏文件，排除 `.` 与 `..`） |
| `l` | `ls -CF` | 按列紧凑展示目录内容并标注文件类型 |
| `..` | `cd ..` | 快速返回上一级目录 |
| `...` | `cd ../..` | 快速返回上两级目录 |
| `gpu` | `nvidia-smi` | 查看当前 GPU 显存、功耗与进程占用 |
| `gpul` | `watch -n 1 nvidia-smi` | 每秒刷新实时监控 GPU 状态 |
| `gs` | `git status -sb` | 以紧凑格式查看 Git 工作区与分支状态 |
| `gl` | `git log --oneline --graph -n 10` | 图形化单行查看最近 10 条 Git 提交记录 |

### 1.4 运行与结果验证

复现与校验命令：

```bash
bash -n ~/.bashrc          # 语法预检（无输出表示无语法错误）
source ~/.bashrc           # 在当前 Shell 进程内重载配置
type -a ll gpu             # 验证别名已成功注册到当前进程内存
ll && gpu                  # 实测导航与 GPU 监控别名生效
```

实测结论：`bash -n ~/.bashrc` 无报错通过，`source ~/.bashrc` 重载后，`type -a ll` 与 `type -a gpu` 均正确输出 `is aliased to ...`，执行 `ll` 与 `gpu` 均按预期展开并正常输出目录列表与双卡 GPU 状态。

- **配置与重载过程（6× 倍速动态 GIF）**：

  ![编辑并重载 .bashrc](./images/t1_bashrc_edit.gif)

- **别名生效验证（1.5× 倍速动态 GIF）**：

  ![终端 alias 生效验证](./images/t1_alias_verify.gif)

- **关键终态静态截图（兼顾 PDF 导出与离线审阅）**：

  ![type 校验与 ll 别名实测](./images/t1_alias_ll.png)

  ![gpu 别名实测（nvidia-smi 输出）](./images/t1_alias_gpu.png)

---

## 2. 避障功能开发：障碍物检测停机与可视化输出

### 2.1 任务目标

在 Homework 1-1 简易仿真器基础上，新增 `obstacle_pos` 变量实现障碍物检测与自动停止逻辑，输出清晰警告日志，并增加可视化输出（如终端进度条/轨迹动画或 `matplotlib` 曲线/动画）。

### 2.2 核心原理与实现

源码路径：[avoid_obstacle.py](./avoid_obstacle.py)

- **2D 状态空间与动力学扩展**：
  - 状态向量：$s_t = (\mathbf{p}_t, b_t)$，其中 $\mathbf{p}_t = [x_t, y_t]^\top \in \mathbb{R}^2$ 为平面坐标（初值 `[0.0, 0.0] m`），$b_t \in [0, 100]$ 为电量（初值 `100.0%`）；新增静态障碍物坐标 `obstacle_pos = [6.0, 0.0] m` 与安全检测半径 `detection_range = 1.0 m`。
  - 离散仿真步长 $\Delta t = 0.1\text{ s}$（`10 Hz`），带高斯速度噪声的运动学更新：
    $$\mathbf{p}_{t+1} = \mathbf{p}_t + (\mathbf{v} + \boldsymbol{\epsilon}_t)\Delta t, \quad \boldsymbol{\epsilon}_t \sim \mathcal{N}(\mathbf{0}, 0.1^2 \mathbf{I}_2)$$
    使用局部随机生成器 `np.random.default_rng(seed=42)` 保证结果可复现。
  - **因果避障触发条件**：每步在移动前对**当前位姿** $\mathbf{p}_t$ 执行欧氏测距 $d_t = \|\mathbf{p}_t - \mathbf{p}_{\text{obs}}\|_2$；由于安全半径 `1.0 m` 远大于单步位移约 `0.1 m`，当 $d_t \le 1.0\text{ m}$ 时立即拒绝继续推进并触发急停，打印包含仿真时间 `t`、当前坐标、实测距离、电量及 `Asia/Shanghai` 墙钟时间的警告日志（满足真实传感器因果律且日志字段严格对齐）。
- **可视化方案设计**：
  - 针对无头 Linux 远程服务器显式启用无图形界面后端 `matplotlib.use("Agg")`，在仿真结束后调用 `plot_simulation()` 自动输出 `1×2` 双子图至 `./images/t2_avoid_obstacle.png`：
    - **左子图**：2D 平面带噪轨迹折线、起点（绿点）、急停点（橙星）、障碍物（红叉）及半径 `1.0 m` 的红色虚线警戒圆（设置 `set_aspect("equal", adjustable="datalim")` 防止圆形畸变）。
    - **右子图**：距障碍物距离 $d(t)$ 曲线与安全阈值红虚线，并通过 `twinx()` 在右纵轴叠加电量变化曲线 $b(t)$。

关键核心代码（节选自 [avoid_obstacle.py](./avoid_obstacle.py)）：

```python
def move_forward(
    cur_pos: np.ndarray,
    velocity: np.ndarray,
    dt: float,
    rng: np.random.Generator,
    noise_std: float = 0.1,
) -> np.ndarray:
    velocity_noise = rng.normal(0.0, noise_std, size=cur_pos.shape)
    return cur_pos + (velocity + velocity_noise) * dt


def detect_obstacle(
    cur_pos: np.ndarray,
    obstacle_pos: np.ndarray,
    detection_range: float,
) -> tuple[bool, float]:
    distance = float(np.linalg.norm(cur_pos - obstacle_pos))
    return distance <= detection_range, distance
```

### 2.3 运行与结果验证

复现命令（在 `homework1-2/` 目录下执行）：

```bash
python ./avoid_obstacle.py
```

实测结论：机器人从 `(0.0, 0.0) m` 以名义速度 `(1.0, 0.0) m/s`、`10 Hz` 出发逼近位于 `(6.0, 0.0) m` 的障碍物；在 `t = 5.0 s` 时位于 `(4.98, -0.03) m`（`Dist = 1.02 m`），下一步 `t = 5.1 s` 到达 `(5.08, -0.02) m`（`Dist = 0.92 m <= 1.00 m`，剩余电量 `94.9%`）时精准触发 `WARNING: Obstacle detected!` 并执行急停，同时成功导出 2D 轨迹与曲线图。

- **动态运行日志（1.2× 倍速 GIF）**：

  ![避障仿真动态演示](./images/t2_avoid_obstacle.gif)

- **终态终端日志截图（兼顾 PDF/离线审阅）**：

  ![避障仿真终端日志](./images/t2_avoid_obstacle_log.png)

- **2D 轨迹与安全边界可视化图**：

  ![避障仿真轨迹与距离电量曲线](./images/t2_avoid_obstacle.png)

---

## 3. 版本控制：Git 仓库初始化与远程推送

### 3.1 任务目标

以 `homework/` 为仓库根目录初始化本地 Git 仓库，配置 `.gitignore` 过滤缓存与原始大体积视频，通过 SSH 密钥安全认证并完成规范的 `add` / `commit` / `push` 推送至 GitHub。

### 3.2 核心原理与实现

- **仓库根与 `.gitignore` 策略**：以 `homework/` 为根统一管理 `TEMPLATE.md`、`homework1-1/`、`homework1-2/` 及后续作业；在首次 `git add` 前编写 [`.gitignore`](../.gitignore)，拦截 `__pycache__/`、`*.py[cod]`、`.ruff_cache/`、`.vscode/`、`videos/`、`*.mp4`、`*.mov` 与权重文件，确保不将 23 MB 原始录屏或本地绝对路径配置写入提交历史。
- **鉴权与隐私保护**：使用 `ed25519` SSH 密钥对免密认证 GitHub（`remote` URL 不含明文 Token），提交作者配置 GitHub 隐私邮箱 `166533344+BIT-Penry@users.noreply.github.com`。

关键命令清单：

| 序号 | 执行命令 | 操作说明 |
| :---: | :--- | :--- |
| 1 | `ssh-keygen -t ed25519` & `ssh -T git@github.com` | 生成并绑定 SSH 公钥，验证 GitHub 认证连通 |
| 2 | `git init -b main` | 初始化本地 Git 仓库并将主分支命名为 `main` |
| 3 | 编写 `.gitignore` & `git status` | 过滤缓存与 `videos/*.mp4`，核对待提交文件列表干净 |
| 4 | `git add .` & `git commit -m "feat: ..."` | 暂存并完成首次规范提交 |
| 5 | `git remote add origin git@github.com:BIT-Penry/Embodied-AI-Practice.git` | 通过 SSH 关联远程 GitHub 仓库 |
| 6 | `git push -u origin main` | 推送 `main` 分支至远程并建立上游追踪 |

### 3.3 运行与结果验证

复现与校验命令：

```bash
git log --oneline -n 5
git remote -v
```

实测结论：SSH 认证返回 `Hi BIT-Penry! You've successfully authenticated`，首次提交生成 commit `bbde347`（`feat: initialize homework repo with homework1-1 and homework1-2`），成功推送 23 个对象至 `origin/main`（`git@github.com:BIT-Penry/Embodied-AI-Practice.git`）；GitHub 网页端可见完整目录结构且无多余视频/缓存文件。

- **SSH 验证与 `git init` 过程（1.5× 倍速 GIF）**：

  ![SSH 认证与 Git 初始化演示](./images/t3_git_init.gif)

- **提交、关联远程与推送过程（4× 倍速 GIF）**：

  ![Git 提交与推送至 GitHub 演示](./images/t3_git_push.gif)

- **推送终端终态截图（静态保底）**：

  ![Git 推送终端日志截图](./images/t3_git_push_terminal.png)

- **GitHub 远程仓库页面验证截图**：

  ![GitHub 远程仓库首页截图](./images/t3_github_repo.png)

---

## 4. 交付信息

- **远程仓库平台**：GitHub
- **提交仓库地址**：[https://github.com/BIT-Penry/Embodied-AI-Practice](https://github.com/BIT-Penry/Embodied-AI-Practice)
- **提交分支与初始 Commit**：`main` / `bbde347`（后续增量提交用于归档最终报告与推送验证截图）
