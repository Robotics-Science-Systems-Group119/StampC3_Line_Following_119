# SEMTM0043 / 42 — Digital Twin：Line Following

Bristol SEMTM0043/42 Robotics Science & Systems（CW2026，Paul O'Dowd）小组作业仓库。
**Phase 2 选的是 Line Following**，交付物是 3 页 A4 科学报告 + 代码 + 原始数据。

> **截止：2026-12-03（周四）13:00** —— Assessment 1 和 2 同一个截止。

> **监督会议准备（2026-11-19）：** [教师问题、传感器进展与下一步](docs/supervision-2026-11-19-summary.md)（含中英文汇报、结果图和真机对照方案）。

---

## 仓库

课程仓库 [paulodowd/RoboticsScienceAndSystems](https://github.com/paulodowd/RoboticsScienceAndSystems)（GPL-3.0），
完整保留上游历史。两个 remote：

| remote | 指向 |
|---|---|
| `origin` | 本仓库 |
| `upstream` | 课程仓库（`git fetch upstream` 拿课程更新） |

**`git diff upstream/main` 就是「我们改了什么」** —— 报告要的 attribution 和
「独立开发的代码」这条证据，直接从这里出。

---

## 目录

```
├── StampC3_Template/     ★ 团队基线：真机固件（Arduino）
├── DigitalTwin/          ★ 团队基线：Processing 仿真
├── 课程参考/              课程站链接.md、写作要求-AI.md、printable_materials/（A3 地图）
├── docs/                 团队文档（含上游原始 README、Phase 2 电机模型和里程计参数说明）
├── work/                 Phase 2 实验记录（电机 A/B、continued-motion、里程计旋转/直线标定）
├── ass1-motors-hbx/          Phase 1 个人归档（只读，别再改）
├── ass1-reflectance-aliiiaowo/ Phase 1 反射传感器测量、代码与分析（Aliiiaowo）
└── ass1-odometry-czh/        Phase 1 里程计标定：代码、原始数据与结论（ZiHengCheng777）
```

两个目录是 Phase 2 团队基线。`DigitalTwin/data/` 已由本组加入新 A3 赛道（`7711a1c`），因此不能再称整个目录与课程上游逐字节一致。电机模型已接入 `DigitalTwin/MotorsModel.pde`（四档，见 `docs/motor-model.md`）；里程计几何参数（当前默认为 FallingFrost 那辆车的 r = 16.23 mm、B = 84.8 mm）已接入真机 `StampC3_Template/Controller.cpp` 和仿真 `DigitalTwin/OdometryCalibration.pde`（标定 / 课程默认两档，见 `docs/odometry-model.md`）；传感器逐通道白底参考、快噪声与运行间变化模型已接入（见 `docs/sensor-model.md`），后续模型修改应记录来源和版本。

---

## 怎么跑

### 仿真（Processing 4）

1. 装 [Processing 4](https://processing.org/download/)（**不是** Arduino IDE，两个独立的软件）
2. `File → Open` → `DigitalTwin/DigitalTwin.pde` → 点 ▶ Run
3. 进来是 **Sandbox** 模式，仿真控制器自动开跑。看到 `not connected` 是正常的
4. 按键：`g` 图表（默认开）/ `p` 路径 / `c` 清路径 / `t` 跟随视角 / `+` `-` 缩放 / 方向键平移

### 真机（Arduino IDE）

- 打开 `StampC3_Template/StampC3_Template.ino`
- 板子：**M5Stack StampC3**，FQBN `m5stack:esp32:m5stack_stamp_c3:CDCOnBoot=default,UploadSpeed=115200`
- ⚠️ **`CDCOnBoot=default`（IDE 菜单里显示 "Disabled"）是对的，别改。**
  板子走 CH9102 外置 USB 串口桥，改成 `cdc` 会让 `Serial` 切到 ESP32-C3 原生 USB（GPIO18/19），
  而那两根线没接到 USB-C 口 → 串口一片空白
- 无头编译（验证能不能编过）：

```powershell
& "D:\Program Files (x86)\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" compile `
  --fqbn "m5stack:esp32:m5stack_stamp_c3:CDCOnBoot=default,UploadSpeed=115200" `
  --build-path "$env:TEMP\dt_build" `
  "D:\work space\robotics\StampC3projects\StampC3_Template"
```

> 上面是 FallingFrost 本机的路径。**别人机器上 IDE 装在哪要自己换。**
> 指南里印的 `986377 bytes` 是旧核心的数字，核心 3.3.9 编出来约 `1.00 MB / 76%`，对不上不是错误。

### 两边连起来（Digital Twin 演示）

1. 小车放 A3 测试图起点，按 On/Off 开机（板载 LED 亮，**此时不动**）
2. 电脑连小车热点 `StampC3-hbx`（系统会提示「无 Internet」，正常，别管）
3. Processing 跑 `DigitalTwin` → 按 **`m`** 切 **live**
4. 状态栏应显示 **`TCP: Connected to 192.168.4.1:80`**
5. 按 StampC3 上的按钮，真机开始跑

蓝圈＝仿真机器人，橙圈＝真机。**两边行为不一样是正常的 —— 那正是这门课要研究的东西。**

---

## 地图

Inkscape 画，**1 像素 = 1 毫米**：

- 页面 A3 横向 = `420 × 297 mm`（页尺寸和显示单位都设成 mm）
- 导出 PNG，**DPI 设 25.4** → 正好 420×297 px
- 存成 `DigitalTwin/data/surface.png`（没有 `data/` 就自己建），重启 Processing

---

## 规则


> ⚠️ **只改 `StampC3_Template/` 和 `DigitalTwin/`。** 不要动 `ass1-motors-hbx/` ——
> 那是 Phase 1 的个人归档，改了会让 `git diff upstream/main` 变脏，证据就不干净了。

---

## Phase 1 归档：`ass1-motors-hbx/`

作者 FallingFrost，选了 **Motors** 子系统，7 个练习全部完成。
主入口 → [`ass1-motors-hbx/电机子系统-进度交接.md`](ass1-motors-hbx/电机子系统-进度交接.md)
（环境实参、全部实测结论、命令速查都在里面）

实测结论：死区 **PWM (30, 40]**、饱和拐点 **170→180**、增益 **G = 14.004 cps/PWM**、
非线性 **γ = 1.005**（幂律塌回直线）、动态 **τ = 0.1332 s / S = 4636 cps²**。
**可用区间 = PWM 40 → 170。**

Colab 存档（练习 02–07 的执行版 notebook + 输出图）：
<https://github.com/FallingFrost/robotics-practice/tree/main/notebooks>

> ⚠️ **`ass1-motors-hbx/DemonstrationTest/` 不能用于数字孪生。** 它是 Phase 1 的工作副本，
> 塞了 7 个测量例程，且 `publishTelemetry(...)` 被来回开关过（抓串口 CSV 时要关，
> 验证 WiFi 时临时开）。**做 Digital Twin 一律用 `StampC3_Template/`。**


---

## Phase 1 反射传感器：`ass1-reflectance-aliiiaowo/`

作者 Aliiiaowo，2026-11-05 的实验进度归档，**已完成部分表面反射传感器实验及部分小组仿真工作**。

- [实验首页与五路白底参考](ass1-reflectance-aliiiaowo/README.md)
- [监督会议汇报总结](ass1-reflectance-aliiiaowo/notes/supervision-summary.md)
- [小组协作与仿真接入讨论清单](ass1-reflectance-aliiiaowo/notes/team-handoff.md)
- [Processing 仿真基线、30 秒 CSV 与轨迹图](ass1-reflectance-aliiiaowo/simulation/README.md)
- [组员已有成果与仿真后续计划](ass1-reflectance-aliiiaowo/simulation/repository-review.md)
- [实测分析、箱线图和时间序列](ass1-reflectance-aliiiaowo/analysis/SurfaceSensors02-analysis.md)

白底三次独立摆放，每次 50 个五路快照，白底参考（数组索引 0–4）为
**974、562、558.5、520、879 µs**。灰白底另有三次探索记录，目标表面可能仅覆盖
中间三路，已保留条件限制，正式对照待重测。六批共 1,500 条读数，不等于
1,500 次独立试验。完整固件、六份原始 CSV、分析脚本和执行过的笔记本均在该目录。

这些程序用于 Phase 1 静态传感器采集。小组循迹基线仍从上方团队目录运行。
已复现 Sandbox，并使用提交 `7711a1c` 的新赛道完成一次 30 秒、3,000 行仿真采集。模型参数接入与真机/仿真动态对照属于后续工作。

---

## Phase 1 里程计：`ass1-odometry-czh/`

作者 ZiHengCheng777（程子恒），2026-11-15 至 11-26 的里程计标定与检验归档。主入口 → [`ass1-odometry-czh/README.md`](ass1-odometry-czh/README.md)

直线 100 mm 5 次有效，有效轮子半径 **r = 16.21 mm**（课程默认 16.0）。原地转的有效轮距随转角变化：90° 时 **88.9 mm**、180° 时 **86.3 mm**（差别显著，p = 0.0001），两个方向没有区别。猜想是每次原地起步和停下时车轮会打滑、损失一个大致固定的角度，所以转角越大 B 越小。11-26 的两个检验都支持这个猜想：绕赛道整圈的巡线测试（真实航向每圈正好 360°，右轮每圈比左轮多走 2πB）测得 **B = 84.7 mm**（两轮共 14 圈）；按猜想事先预测原地转 360° 为 85.0 mm（95% 区间 84.4–85.7），实测 **84.9 mm**。巡线时孪生应用 **B = 84.7 mm**（与 r = 16.21 mm 配对）；用 86.3 mm 每圈少算 6.6°，用课程默认 90 mm 每圈少算 21°。测试固件、采集脚本、分析脚本、原始 CSV、分类表和图都在该目录。

---

## Phase 2 — 电机模型（FallingFrost）

`DigitalTwin/MotorsModel.pde` 现在有四档：基线、只加死区、实测静态、**实测迟滞（默认）**。迟滞档区分「起转阈值 45/35/45/45」和「持续运动阈值 25/25/30/25」；30 秒新赛道 A/B 中，迟滞档把单轮零速步数从 **1412/418 降到 0/0**，横向 p95 从 **12.29 mm 降到 8.70 mm**，超过半线宽的时间从 **16.9% 降到 3.2%**（基线 3.6%），同时保持 4.18 圈的真实速度量级。

- [模型说明、A/B 与 continued-motion 结果](docs/motor-model.md)
- [30 秒 A/B 原始 CSV、脚本与 summary](work/motor-ab-hysteresis-2026-11-10/summary.md)
- [continued-motion 实验协议与结果](work/continued-motion/summary.md)

![一圈路径](docs/phase2-one-lap.png)

显示相关：地图上下翻转已修（`Simulator.drawSurfaceViewportCache`）；初始视图对准图心并左移 50 mm；`pixelDensity(1)` 防止高密度屏把地图推出窗口；路径线青色=仿真、橙色=真机 ghost，`P` 开关、`C` 清空；telemetry 默认打开，`G` 隐藏。

---

## Phase 2 — 里程计参数（当前默认：FallingFrost 的车）

真机和仿真都改用实测几何参数，两边各有一个开关，可以切回课程默认值（16.0 / 90.0 mm）：

| 位置 | 开关 | 默认 |
|---|---|---|
| 真机 `StampC3_Template/Controller.cpp` | `USE_CALIBRATED_ODOMETRY` | `true`（r = 16.23、B = 84.8） |
| 仿真 `DigitalTwin/OdometryCalibration.pde` | `OdometryCalibration_c.USE_CALIBRATED` | `true` |

- 2026-11-17 起默认切到 **FallingFrost 的车**：r = 16.23 mm、B = 84.8 mm（9 次直线 + 12 次旋转；数据在 `work/odometry-calibration-hbx/`）。ZiHeng 的 16.21 / 86.0 作为 v1 保留在 `docs/odometry-model.md`。
- 真机：循迹不用里程计，小车怎么跑不变；变的是发给数字孪生和串口的位姿（x、y、θ）。
- 仿真：`Simulator.pde` 用这组 r、B 创建机器人；`MotorsModel.pde` 的 `MM_PER_COUNT` 跟随同一个 r（0.280578 → 0.28461 mm/count），仿真编码器计数仍等于实测计数。同样的轮子运动，仿真小车相对课程默认多转约 7.6%。启动日志会打印 `Odometry geometry: calibrated, r = 16.23 mm, B = 84.8 mm`。
- 11 月 10 日的电机 A/B 是用课程默认几何跑的，要复现就把仿真开关设成 `false`。真机和仿真对比时，两边开关要一致。

参数依据、局限和建议的检验见 [`docs/odometry-model.md`](docs/odometry-model.md)。


---

## Phase 2 — 表面反射传感器模型（Aliiiaowo 原始 + FallingFrost footprint）

Aliiiaowo 完成了传感器代码接入、固定步长仿真、实际 Processing 窗口运行与证据整理。
根目录 `DigitalTwin/SurfaceSensorCalibration.pde` 现在默认选择
**`MODEL_MEASURED_FOOTPRINT`（mode 4，FallingFrost 的车）**：实测逐通道白底/噪声 +
**15.6 mm 空间足迹**（disc average）。Aliiiaowo 的 `MODEL_HIERARCHICAL`（mode 3）等
0–3 档保留，用于复现他的 36 次仿真与 A/B；mode 0 仍是课程理想参照。
同一张小组 A3 地图、电机迟滞与标定里程计、原控制器保持一致。

- [模型说明、mode 4 参数与局限](docs/sensor-model.md)
- [FallingFrost 传感器标定数据（offset / saturation / footprint）](work/sensor-calibration-hbx/README.md)
- [峰值 vs 条宽（探索性 drag）](work/sensor-calibration-hbx/data/drag_peak_vs_width.png)
- [完整代码、复现流程与实测参数来源（Aliiiaowo）](phase2-sensors-aliiiaowo/README.md)
- [36 次仿真、圈时/速度/偏差与原始 CSV（mode 3）](phase2-sensors-aliiiaowo/analysis/results.md)
- [实际 Processing 30 秒截图与连续记录](phase2-sensors-aliiiaowo/evidence/final-visual-run/visual-run-manifest.json)
- [为什么左下角蓝线内切，以及 24 组控制参数优化对照](phase2-sensors-aliiiaowo/corner-check/README.md)
- [三次白底摆放的留出验证与 GitHub 数据核查](phase2-sensors-aliiiaowo/measurement-validation/data-review.md)

蓝线表示车体中心，绿色表示前方约 45 mm 的 DN3 采样点，`V` 开关绿线。
因此蓝线在直角处内切不能直接当作传感器误差。控制参数对照未找到同时满足
车体偏差和速度约束的更优组合，保留了原主控制器。

当前白端、噪声和 15.6 mm 足迹有实测依据（FallingFrost 车）；黑端/灰度跨度仍为假设。
足迹是探索性连续拖动，只测了 DN4；受控 Exercise 07 和 mode 4 的真机对照仍待做。
36 次仿真表使用 mode 3，新默认 mode 4 不能直接混用。
最新 main 已有电机和里程计数据，正式真机循迹圈时/轨迹对照仍需独立实验记录；
本次不把仿真数据或静态白底验证称作动态真机验证。

![传感器模型实际运行](phase2-sensors-aliiiaowo/evidence/final-visual-run/sensor-at-30000ms.png)
