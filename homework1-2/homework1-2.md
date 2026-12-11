# Homework 1-2：终端优化、简易避障仿真可视化与 Git 版本控制

> **日期**：2026-12-11  
> **运行环境**：Ubuntu 24.04.1 LTS (Noble Numbat) | VS Code Remote-SSH | Conda `isaaclab` (Python 3.12.16)  
> **交付物索引**：[主报告](./homework1-2.md) | 源码：[avoid_obstacle.py](./avoid_obstacle.py) | 媒体：`./images/`  
> **Git 仓库地址**：`[待填充：https://github.com/... 或 https://gitee.com/...]`

## 0. 任务清单

| 编号 | 任务类型 | 核心内容 | 状态 |
| :---: | :--- | :--- | :---: |
| 1 | 终端优化 | 修改 `~/.bashrc` 配置常用指令 `alias`（别名），并注释说明其执行原理 | 已完成 |
| 2 | 仿真开发 | 在仿真器中新增 `obstacle_pos` 避障停机逻辑、警告日志与可视化输出 | 待完成 |
| 3 | 版本控制 | 初始化 Git 仓库，将代码 Commit 并推送至 Gitee / GitHub | 待完成 |
| 4 | 作业交付 | 整理并提交远程 Git 仓库地址 | 待完成 |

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

- **状态空间与参数扩展**：
  - 状态向量：$s_t = (x_t, b_t)$；新增静态障碍物位置参数 `obstacle_pos`（单位 `m`）与安全距离阈值 `safe_dist`（可选）。
  - 避障触发条件：`[待填充：写明检测条件，例如预测下一步位置或当前距障碍物距离 <= safe_dist，即 x_t >= obstacle_pos - safe_dist 时触发急停。]`
  - 保护逻辑：检测到障碍物后立即置停止标志并打印警告日志（含当前位置、障碍物位置与本地时间戳），阻止碰撞继续推进。
- **可视化方案设计**：
  - `[待填充：说明你采用的可视化方式，例如终端实时 1D 轨道字符渲染 / matplotlib 位移-电量-障碍物位置图，并简述实现逻辑。]`

关键核心代码（节选自 [avoid_obstacle.py](./avoid_obstacle.py)）：

```python
# [待填充：贴入避障判断与可视化输出的核心代码片段]
```

### 2.3 运行与结果验证

复现命令（在 `homework1-2/` 目录下执行）：

```bash
python ./avoid_obstacle.py
```

实测结论：`[待填充：记录起始位置、obstacle_pos 设定值、触发避障停机的步数/位置及警告日志表现。]`

- **动态演示**（可选，若录制运行过程，统一转 `1100px` / `10 fps` / `2×` GIF）：

  <!-- 可选：./images/t2_avoid_obstacle.gif -->
  ![避障仿真动态演示](./images/t2_avoid_obstacle.gif)

- **终态静态截图 / 可视化结果图**：

  <!-- 完成后将截图或导出的图表保存为 ./images/t2_avoid_obstacle.png -->
  ![避障仿真日志与可视化结果](./images/t2_avoid_obstacle.png)

---

## 3. 版本控制：Git 仓库初始化与远程推送

### 3.1 任务目标

初始化本地 Git 仓库，配置合理的 `.gitignore` 规则，完成规范的 `add` / `commit` 提交，并将作业仓库推送至 Gitee / GitHub。

### 3.2 核心原理与实现

关键命令清单：

| 序号 | 执行命令 | 操作说明 |
| :---: | :--- | :--- |
| 1 | `git init` | 初始化本地 Git 仓库 |
| 2 | `git status` / `.gitignore` | 检查跟踪状态，忽略 `__pycache__/`、`.vscode/`、大体积视频等产物 |
| 3 | `git add .` & `git commit -m "..."` | 暂存并提交本次作业代码与报告 |
| 4 | `git remote add origin <repo_url>` | 关联 Gitee / GitHub 远程仓库 |
| 5 | `git push -u origin main` | 推送主分支至远程仓库并建立上游追踪 |

### 3.3 运行与结果验证

复现与校验命令：

```bash
git log --oneline -n 5
git remote -v
```

实测结论：`[待填充：记录 commit hash、推送分支及远程仓库访问确认结果。]`

- **推送与远程仓库截图**：

  <!-- 完成后将截图保存为 ./images/t3_git_push.png -->
  ![Git 提交日志与远程仓库验证](./images/t3_git_push.png)

---

## 4. 交付信息

- **远程仓库平台**：`[待填充：GitHub / Gitee]`
- **提交仓库地址**：`[待填充：https://...]`
- **提交分支与最新 Commit**：`[待填充：main / <commit_hash>]`
