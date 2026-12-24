# 宇树 G1 网页动作回放指南

在云服务器上运行 GMR，把人体拳击动作转换成 G1 的关节轨迹。在笔记本浏览器打开三维场景，就能旋转视角、逐帧查看动作和调节关节。服务器无需图形桌面，笔记本无需安装 Python 或 MuJoCo。

**已经安装过？** 在 VS Code 远程终端运行下面两行，然后按[打开网页](#打开网页)中的步骤访问。

```bash
cd ~/GMR
.venv/bin/python web_viewer/web_viewer.py
```

下文假设仓库位于 `~/GMR`。如果克隆时用了其他目录名，请把 `cd ~/GMR` 换成实际路径。所有脚本命令均从仓库根目录执行。

## 首次安装

适用于 Linux x86_64 云服务器。准备好 Git、Bash 和网络连接。如果没有安装 uv，需要可运行的 `python3 -m pip`。首次安装会下载数 GB 依赖。

**新服务器**先下载本项目。已有完整仓库的同学跳过克隆步骤。

```bash
cd ~
git clone https://github.com/MilesMengLab/GMR.git
cd ~/GMR
```

**只需安装一次**，执行下面这条命令。

```bash
bash web_viewer/install.sh
```

脚本创建 Python 3.10 虚拟环境 `.venv`，安装 PyTorch 2.6.0、MuJoCo 3.17.0 和 GMR，检查 GPU 是否可用。若没有 `retargeting_data/g1/boxing.pkl`，会从自带的 BVH 文件生成拳击动作。已有的同名文件会保留。

看到 `Ready. Run:` 后启动查看器。

```bash
.venv/bin/python web_viewer/web_viewer.py
```

如果已执行 `source .venv/bin/activate`，也可以用 `python web_viewer/web_viewer.py`。重启同一台实例后，只要项目与环境仍在，直接启动即可。

## 打开网页

1. 保持运行查看器的远程终端打开。服务默认监听服务器的 `127.0.0.1:8080`。
2. 在 VS Code 底部的 **端口** 面板查看是否已自动转发 `8080`。如果没有，点击 **添加端口** 并输入 `8080`。
3. 在笔记本上打开 [http://127.0.0.1:8080](http://127.0.0.1:8080)。若面板显示其他本地端口，请使用面板里的转发地址。

首次打开需要下载模型和动作。左上角出现 `Unitree G1 · g1_mocap · 29 DoF` 且机器人开始运动，说明加载成功。浏览器会缓存未变化的资源，普通刷新用 F5 即可。

停止查看器时，在运行它的终端按 **Ctrl+C**。这只会停止网页服务。如需关闭云实例，请到云平台控制台操作。

## 切换动作

默认播放拳击。切换前先按 **Ctrl+C** 停止原服务，启动新动作后刷新网页。

| 动作 | 来源 | 时长 | 数据文件 |
|---|---|---|---|
| 拳击 | 自带 Xsens BVH 经 GMR 重定向 | 约 35.4 秒，120 FPS | `retargeting_data/g1/boxing.pkl` |
| 深蹲 | 逆运动学生成，双脚位置固定 | 4 秒，60 FPS | `retargeting_data/g1/squat.pkl` |

**深蹲**首次使用时执行第一行生成动作。以后直接执行第二行。

```bash
.venv/bin/python web_viewer/squat_demo.py
.venv/bin/python web_viewer/web_viewer.py --motion retargeting_data/g1/squat.pkl
```

**拳击**可直接使用默认启动命令。若要重新生成拳击动作，执行下列命令。手动运行动作生成脚本会覆盖对应的默认输出文件。

```bash
.venv/bin/python web_viewer/boxing_headless.py
```

**其他动作**可通过 `--motion` 指定文件。只加载可信来源的 pickle 文件。当前查看器使用 G1 29 自由度模型，文件需包含 `fps`、`root_pos`（N×3）、`root_rot`（N×4，xyzw 顺序）和 `dof_pos`（N×29，按模型关节顺序，单位为弧度）。

## 查看与调节

| 操作 | 功能 |
|---|---|
| 鼠标左键拖动、右键拖动、滚轮 | 旋转、平移、缩放 |
| 空格、左右方向键 | 播放或暂停、逐帧查看 |
| Simulation → History / Speed | 拖动进度、调节倍速 |
| Joint → 关节滑块 | 暂停并预览姿态。继续播放后恢复原轨迹 |
| Visualization → Ground feet | 开关足底贴地校正 |
| Tab / Shift+Tab | 切换两侧面板 / 单独切换右侧面板 |
| Esc / F1 / F2 | 重置视角 / 帮助 / 运行信息 |

**实验时请区分参考动作与动力学控制。** 查看器按关节轨迹回放，未执行强化学习策略，也未验证机器人能否保持平衡。拳击示例默认把最低脚底对齐地面，校正仅影响显示。评估原始离地高度或检查腾空动作时，请关闭 `Ground feet`。

## 常见问题

| 现象 | 处理方法 |
|---|---|
| 找不到 `web_viewer/install.sh` | 用 `pwd` 和 `ls web_viewer` 确认当前目录和项目版本。请使用包含网页查看器的课题组仓库 |
| 缺少 JS 文件 | 检查 `web_viewer/static/` 下的 `three.module.min.js`、`OrbitControls.js` 和 `LICENSE`。迁移时保留整个目录 |
| 端口 8080 已占用 | 先查看是否已有服务。要同时开第二个窗口，可运行 `.venv/bin/python web_viewer/web_viewer.py --port 8081` 并转发 8081 |
| 浏览器黑屏或一直加载 | 确认远程终端没有退出，核对 VS Code 转发地址，在支持 WebGL 的浏览器中刷新 |
| 找不到动作文件 | 先运行对应动作生成脚本，再核对 `--motion` 路径。自采动作需单独备份和迁移 |
| 显示 `xrobotoolkit_sdk not found` | 拳击和深蹲回放不使用实时 XR 数据流。若安装脚本已输出 `Ready. Run:`，可继续 |

## 文件索引

- [install.sh](install.sh) 创建环境并准备默认示例。
- [boxing_headless.py](boxing_headless.py) 和 [squat_demo.py](squat_demo.py) 生成动作。
- [web_viewer.py](web_viewer.py) 读取模型和轨迹，提供本地 HTTP 服务。
- [g1_viewer.html](g1_viewer.html) 在浏览器中绘制 WebGL 场景并处理交互。
- [static/](static/) 随项目提供 Three.js 和 OrbitControls，保留[原始许可证](static/LICENSE)。
