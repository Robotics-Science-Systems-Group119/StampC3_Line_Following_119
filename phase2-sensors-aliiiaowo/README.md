# Aliiiaowo：小组传感器模型接入（2026-11-19）

这份可运行的 Processing 工程基于你提供的最新小组 ZIP。
默认运行**逐通道白底参考 + 短时噪声 + 每次运行的摆放变化**的分层传感器模型，用于你在 Ass2 的传感器建模工作。
组员的电机迟滞模型、里程计标定、控制器与最新赛道保持原样；另增加了传感器采样点的可视化。

## 先打开哪里

1. 在 Processing 4 中打开本目录的 [DigitalTwin/DigitalTwin.pde](DigitalTwin/DigitalTwin.pde)。整个 DigitalTwin 文件夹需一起保留。
2. 点击 Run，Sandbox 自动开始。控制台应显示 `SurfaceSensor model: aliiiaowo_hierarchical_sensor`。
3. `G` 开关曲线、`P` 开关路径、`V` 开关绿色 DN3 轨迹、`C` 清路径、`T` 跟随视角；快捷键使用英文输入法。

完整工程已通过本机 Processing 编译；另已直接执行其 Processing 模型类完成固定步长仿真。
此包提供给小组审阅、复现与接入；GitHub 集成代码同时位于仓库根目录的 DigitalTwin，完整证据位于 phase2-sensors-aliiiaowo。
没有覆盖本机原始下载副本或烧录真机。

## 你修改了哪些代码

| 文件 | 你的实现 |
|---|---|
| [SurfaceSensorCalibration.pde](DigitalTwin/SurfaceSensorCalibration.pde) | 新增逐通道白底参考、各通道噪声 SD、模型模式和随机种子配置 |
| [SurfaceSensorModel.pde](DigitalTwin/SurfaceSensorModel.pde) | 在真实控制器读取的采样路径中生成各通道响应与噪声；并调整传感器显示灰度 |
| [DigitalTwin.pde](DigitalTwin/DigitalTwin.pde) | 启动时打印当前传感器模型，避免把不同版本结果混用 |
| [Simulator.pde](DigitalTwin/Simulator.pde) | 仅增加绿色 DN3 采样轨迹及图例，区分传感器位置与蓝色车体中心轨迹 |

`Controller.pde`、`MotorsModel.pde`、`OdometryCalibration.pde`、`OdometryModel.pde`、
`RobotSimulation.pde` 和地图均与这次 ZIP 中的文件逐字节一致。Simulator 的控制调用、物理积分和时序保持不变。
变更来源与输入 ZIP 的 SHA-256 见 [integration-manifest.json](integration-manifest.json)。

## 你自己的模型是什么

对第 i 路传感器，设图片亮度为 B（0 为黑、255 为白），输出为：

```text
reading_i = max(0, white_i + 1600 × (1 − B / 255) + placement_bias_i + noise_i)
noise_i ~ Normal(0, sigma_i²)
placement_bias_i ~ Normal(0, between_placement_sd_i²)
```

noise 每次采样重新生成；placement_bias 每次创建机器人时生成一次，整次运行保持不变。
这样不会把重新摆放产生的慢变化错误地当成每个 10 ms 周期的抖动。

| 数组索引 | 白底参考 white_i (µs) | 短时噪声 SD sigma_i (µs) |
|---|---:|---:|
| 0 | 974 | 14.125 |
| 1 | 562 | 13.919 |
| 2 | 558.5 | 10.443 |
| 3 | 520 | 9.827 |
| 4 | 879 | 10.941 |

参数来自你 2026-11-05 的三次白底独立摆放，原参数表保存在
[parameters/channel_reference.csv](parameters/channel_reference.csv)。
sigma 采用各次摆放内 SD 的中位数，未把摆放之间的变化当作每个采样时刻的噪声。
每路有独立的随机序列，同一随机种子可重现同一输出。摆放变化 SD 分别为
24.67、19.14、44.53、35.11、13.44 µs，来自三次摆放中位数的 SD。

白端参考和短时 SD 有实测依据；1600 是沿用课程响应跨度的**建模假设**。
因此这是“白底标定的加性偏移 + 噪声”模型，不能声称已经标定黑端、饱和、非线性、空间足迹或运动噪声。
同型号小车可共用这个模型结构，参数转移到小组正式用车后的准确程度需要检查。
灰白覆盖不完整的数据没有用于拟合，先前黑底截图的 2933 也没有被当成已验证的饱和值。

## 模型开关与公平比较

在 `SurfaceSensorCalibration.pde` 中设置 `MODEL_MODE`，修改后重新运行：

| 模式 | 用途 |
|---|---|
| `MODEL_HIERARCHICAL`，默认 | 你的逐通道白底参考、短时噪声及运行间变化模型 |
| `MODEL_WHITE_OFFSET_NOISE` | 仅逐通道白底参考与短时噪声，作为模型简化对照 |
| `MODEL_WHITE_OFFSET` | 仅逐通道白底参考，用来分离偏移效应和噪声效应 |
| `MODEL_IDEAL` | 小组未修改的理想传感器，作为受控比较参照 |

原理想模型不作为这份工程的默认运行模型。保留参照是为了回答“你的修改带来了什么变化”。
比较传感器模型时，电机、里程计、控制增益、起点和赛道保持一致，不同时重新调控制器。

## 已经跑出的仿真数据

执行了 3 个 BASE_PWM 档位（45/55/65）：理想参照、仅白底偏移各 1 次，偏移+快噪声、分层模型各 5 个种子。
共 **36 次仿真、每次 30 秒、108,000 个 10 ms 模型步**。
带噪声的种子重复描述模型随机性，不是 5 次真机实验。

- [结果表与两张图](analysis/results.md)
- [每次运行的指标 CSV](analysis/run-summary.csv)
- [36 份原始模型运行 CSV](experiments/integrated/)
- [实际执行日志与实验配置](experiments/experiment-manifest.json)

读结果时注意：**现有假设下，白底偏移和短时噪声对圈时的影响较小**。
这不代表代码没有生效，也不代表它已经更接近真机；下一步应看真机数据是否支持这些假设。
圈时差异可能与实际计时分辨率或试次间波动相当。正式实验应先检查各通道响应是否更接近真机，
再判断圈时差异能否可靠分辨，而不能只因模型变复杂就声称更好。

## 用现有实测数据检查模型是否合理

已同步小组 GitHub main `155d4a6` 并核查 96 份 CSV。
当前有电机、里程计标定及仿真 A/B 记录，尚未找到正式真机循迹圈时/轨迹数据。
详见[数据核查与留出验证](measurement-validation/data-review.md)。

用三次白底摆放做“每次留一整次摆放”的验证：课程固定白端的留出 MAE 为 305.56 µs，
逐通道参考为 30.69 µs。加入摆放变化后，预测分布的平均负对数似然从 10.287 降为 5.803，
名义 95% 区间的实测覆盖从 44.1% 提高到 74.8%。这支持区分快、慢变化，仍不足以证明通用的 95% 覆盖。
两种不确定度模型的点预测相同，不能把区间变宽说成均值更准确。
这些结果只针对静态白底，未作为“动态循迹已经贴合真机”的证据。

## 里程计、计时和速度分别是什么

- 计时器提供开始与过线时刻，直接得到圈时。
- 里程计根据编码器与轮子几何估计位移、姿态和轨迹，可辅助识别一圈；它本身不是独立位置真值。
- 仅用累计角度除以 2π，不能保证机器人真的完成了沿赛道的一圈；本次分析使用几何 START 过门及进度检查。
- 仅测圈时也能定义“有效赛道速度”=固定赛道中心线长度/圈时，不必增加里程计才能测。
- 模型内部的“路径长度/时间”是真实模拟路径速度；与前一个指标定义不同，比较真机时必须统一。

本次中心线周长约 888.407 mm。完整圈计时在 START 的 y=0 处向下过门，
交点须满足 |x|≤30 mm，沿中心线投影的净进度须达到至少一圈的 90%；时间在相邻步间插值。
未完成的尾圈不计入完整圈周期。横向偏差采用车体中心到解析中心线的距离（t≥1 s），只是比较代理量。

## 实际窗口截图、连续数据与左下角诊断

已在 Processing 4 可视化运行默认分层模型，使用小组原地图，由 Processing 自身保存 10、20、30 秒画面。
记录器另存了完整 3,000 行 CSV。相同种子的窗口运行与固定步长工具输出逐字节一致；
两者均使用 Processing 的 `loadImage()` 解码地图，避免通用图像库对灰度 PNG 的色彩转换改变边缘读数。

- [30 秒原生渲染画面（蓝色车体与绿色 DN3）](evidence/final-visual-run/sensor-at-30000ms.png)
- [窗口运行原始 CSV](evidence/final-visual-run/sensor-ui-30s.csv)
- [截图与数据配置核对](evidence/final-visual-run/visual-run-manifest.json)
- [左下角几何解释、轨迹叠图与 24 组控制参数对照](corner-check/README.md)

蓝线是车体中心，DN3 在其前方 45 mm；左下直角处内切不自动表示传感器模型错误。
控制参数试验没有找到同时满足车体偏差和速度约束的更优组合，故未改主控制器。
这次对照与传感器拟合分开保存，不把调控制器说成传感器模型更准确。

## 你接下来与组员配合什么

1. **确认正式比较指标。** 建议以完整圈周期为主要指标，辅以恢复状态时间；如果有独立轨迹参考，再比较横向偏差。
2. **同一辆正式用车、同一张 A3 纸、同一起点和朝向。** 保留组员当前标定值 r=16.23、B=84.8 mm 和电机迟滞档。
3. **先从 BASE_PWM=45 做真机对照，再按组内协议增加档位。** 45/55/65 是本次探索档位，不等于已确定的正式实验方案。
4. **真机每档建议做 5 次独立重摆。** 记录原始遥测、纸面/光照/电池条件和失败试次；建议用视频或外部 START 标记确定过门时间。
5. **用同一批独立真机试验评估三个仿真假设。** 不因切换仿真模型就改变真机控制增益或阈值。
6. 如果偏移/噪声不足以解释差异，再测边界扫描或更多灰度，决定是否加入空间足迹、非线性或动态响应。

你的 Ass2 分工可以表述为：“负责表面反射传感器模型接入与仿真，对比不同传感器表示对循迹圈时和行为的影响，
并与组员的真机试验进行比较。”个人实验提供参数依据，模型修改与任务验证属于团队工作。

## 复现与检查

安装 Python 依赖可使用 `parameters/requirements.txt`。命令行工具需要已有 Processing 4 Java Mode。
在本目录下运行，工作目录和输出目录请选择不存在的新目录：

```powershell
python tools/run_sensor_experiments.py --processing-home "C:/Program Files/Processing" --work "C:/path/to/new-sensor-build" --output "C:/path/to/new-sensor-results"
python tools/analyse_sensor_experiments.py --runs "C:/path/to/new-sensor-results/integrated" --output "C:/path/to/new-analysis"
```

工具使用 Processing 的预处理器和本项目的模型类，采用固定 10 ms 步直接执行，
不运行网络或窗口绘图，也不以 Python 替代机器人动力学。
实验副本只把 BASE_PWM 从 final 字段变为可赋值字段，以便运行三个输入档位；这不会修改主工程控制器文件。

验证结果：完整工程编译通过；白端/黑端相对跨度/图外响应检查通过；噪声均值、SD、随机种子重放及整次运行偏移不变检查通过；
三档理想模式的 3,000 行输出分别与这次 ZIP 中未修改的模型逐字节一致。

CSV 的 `pose_x/y/theta` 是该步积分后状态，`sensor_pose_x/y/theta` 是该步传感器采样使用的积分前状态，
避免把读数与相差一个模型步的位置混为一谈。`simulation_time_ms` 是模型时钟。

课程和小组既有代码、测量和赛道归各自原作者；本次三份文件修改、实验工具和分析由 Codex 辅助完成，
学生需要理解模型、参数来源与结论。许可沿用 GPL-3.0。
