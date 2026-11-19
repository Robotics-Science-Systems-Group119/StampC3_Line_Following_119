# 监督会议准备：教师问题、传感器进展与下一步

整理日期：2026-11-19。项目：Group 119 — Line Following。学生：Aliiiaowo。

本页根据用户提供的教师 Meeting Notes 照片及已保存代码、实测与仿真记录整理。
照片页面列出了 5/11/26 和 19/11/26；本页不把每条意见单独归到某一次会议。
“教师要求”“已完成证据”“下一步提案”分别说明，后续实验分工与档位仍需小组确认。

## 1. 老师要求我们准备什么

### Challenges：当前挑战

| 照片中的英文 | 中文理解 |
|---|---|
| Identifying what to measure | 明确究竟要测什么 |
| Measurements from real robot, speed etc | 取得真机测量，例如速度等 |
| How to solve the differences | 如何处理真机与仿真的差异 |
| start with identifying, analysing, visualising them | 先识别、分析并可视化差异，再讨论如何解决 |

### Goals：讨论前要准备的材料

| 照片中的英文 | 我们需要准备的内容 |
|---|---|
| Have simple robot and sim prototype and plot the results as an example for this | 准备简单的真机与仿真原型，并展示一组结果图作为例子 |
| Identify what variables to measure between sim and robot | 明确两端要比较哪些变量，以及变量怎样测量 |
| Be ready to discuss these questions next week | 准备在下一次讨论中回应上述问题 |

老师的重点是建立可测量、可解释的比较，不是先让两条轨迹看起来重合。

## 2. 我的分工，以及 Ass1 和 Ass2 怎样联系

- **Ass1：Surface Reflectance Sensors。** 已完成部分五路表面反射传感器静态测量，分析白底参考、采样波动和独立摆放间变化。
- **Ass2：传感器模型接入与仿真。** 在小组数字孪生中实现逐通道响应与变化模型，研究它们对循迹圈时、速度及行为的影响，并准备与真机比较。
- **与组员衔接。** 保留组员已有电机迟滞模型、当前用车的里程计标定和小组 A3 地图，在比较传感器模型时固定这些条件。

这里的区别是：个人实验提供测量依据，小组工作把这些依据转化为模型并评价其对循迹任务的影响。

## 3. 目前可以展示哪些实际成果

| 工作 | 已有证据 | 能支持的结论 |
|---|---|---|
| 真机传感器静态采集 | 白底 3 次独立摆放，每次 50 个五路快照 | 估计逐通道白底参考，区分短时与摆放间变化 |
| 灰白底探索 | 3 次记录，已标记覆盖范围不确定 | 用于提出问题，未用于完整灰度响应标定 |
| 传感器模型接入 | 逐通道白底 + 快噪声 + 每次运行保持不变的摆放偏移 | 得到可切换、可复现、参数来源可追溯的模型 |
| 仿真比较 | 3 个 BASE_PWM 档位、4 种传感器表示，共 36 次 30 秒仿真 | 比较模型假设对任务指标的影响，保存 108,000 个模型步 |
| 实际 Processing 运行 | 小组地图上的 10、20、30 秒画面及 3,000 行 CSV | 可视化原型可运行，窗口与固定步长工具同配置输出逐字节一致 |
| 白底留出检查 | 每次用两次摆放估计，预测第三次，轮流留出 | 评价静态白底参数与预测分布，未作为动态验证 |
| 拐角诊断 | 蓝色车体/绿色 DN3 轨迹，以及 24 组增益、减速对照 | 区分几何位置与控制目标，记录优化的权衡 |

小组已有真机电机与里程计标定代码和测量，表明相应硬件测试链路已建立。
截至核查 main `155d4a6`，尚未识别出有完整测试条件的正式真机循迹圈时/轨迹记录，
因此当前不能声称已完成同条件动态真机—仿真验证。

传感器实现及完整证据已上传到[PR #1](https://github.com/Robotics-Science-Systems-Group119/StampC3_Line_Following_119/pull/1)。
发布提交为 `0527074`，合并状态以 PR 页面为准。

![小组地图上的实际 Processing 运行](supervision-2026-11-19-assets/processing-30s.png)

## 4. 问题一：我们究竟要测什么？

建议以**相同控制输入下的完整圈周期**作为主要任务指标，同时观察传感器读数和恢复行为。
以下为提案，不把 45/55/65 或重复次数说成教师已经规定的方案。

| 变量/指标 | 真机怎么测 | 仿真怎么测 | 比较时注意 |
|---|---|---|---|
| 完整圈周期，s | 用视频或外部 START 标记确定同一车体参考点的连续过线时刻；机器人时钟配合记录 | START 过门与模型时间戳 | 起点、方向、参考点和成功/失败定义一致，未完成圈单独记录 |
| 有效赛道速度，mm/s | 固定中心线周长 L / 完整圈周期 T | 同样使用 L/T | 这是任务进度指标，不等于机器人实际走过路径的平均速度 |
| 左右轮估计速度，mm/s | 编码器增量 × 标定 mm/count / 时间增量 | 模型轮速或同样的计数差分 | 真机值仍是编码器推算，不是独立地面速度真值 |
| 五路传感器读数，µs | 原始遥测或独立静态/边界测试 | 模型逐通道记录 | 核对顺序、单位、采样时刻和表面覆盖；有姿态偏差时，时间序列误差可能混合多个因素 |
| SEARCHING 时长与恢复次数 | 建议在真机日志中增加明确的控制状态/事件 | 模型 controller_mode | 当前标准真机遥测没有显式 mode；不能把 PWM 推断当成精确状态真值 |
| 停止/未完成 | 记录超时、停住、碰触和中断原因 | 记录 STOPPED 和是否完成过门 | 保留失败试次，不只比较成功样本 |
| 轨迹/横向偏差，mm | 若有视频标定或外部定位，测量同一参考点 | 模型位置到赛道中心线的距离 | 真机编码器位姿是里程计估计，不能同时当作独立实际轨迹 |

**里程计与圈时的关系：**计时器直接测时间；里程计提供位移、姿态和累计转角估计，
可以辅助判断进度。只用 Δθ/2π 或路径长度/周长，不能保证真的完成了沿赛道的一圈。

本次仿真中心线周长约 888.407 mm。模型完整圈采用 START 的 y=0 线向下过门，
|x|≤30 mm，并检查沿中心线投影的净进度；在相邻 10 ms 步之间插值计时。
真机比较需要先明确对应的实际过线参考点。

### 必须固定或记录的条件

同一辆正式用车、A3 纸与打印比例、起点/方向、控制器版本、BASE_PWM、增益、阈值、恢复策略、
电机模式和里程计参数；记录光照、离地高度/摆放、电池与测试表面。
当前仿真使用组员电机迟滞档及 r=16.23 mm、B=84.8 mm，不混用旧车或课程默认几何。
BASE_PWM 是输入设置，不能直接称为某个固定 mm/s。

## 5. 问题二：我们有哪些结果，缺什么真机测量？

### 一个可展示的仿真例子

以下是默认分层传感器模型，固定小组其他模型与控制参数的结果。
每个档位使用 5 个噪声种子，每次运行 30 秒；这是模型随机性检查，不是 5 次真机实验。

| BASE_PWM | 完整圈平均周期（各次运行均值），s | 模型平均实际路径速度，mm/s | 车体中心偏差 p95（各次运行均值），mm |
|---:|---:|---:|---:|
| 45 | 6.548 | 126.632 | 9.100 |
| 55 | 5.426 | 156.238 | 6.777 |
| 65 | 4.869 | 174.418 | 6.356 |

表中的路径速度=模型实际累计路径长度/30 秒，不能与真机仅由 L/T 算出的有效赛道速度混用。
不同指标的定义、原始 CSV、误差条含义和完整比较表均在[仿真结果](https://github.com/Robotics-Science-Systems-Group119/StampC3_Line_Following_119/blob/052707463da6d0c12b491cca851e80acbe7fe253/phase2-sensors-aliiiaowo/analysis/results.md)中。

![不同传感器表示的仿真比较](supervision-2026-11-19-assets/sensor-model-comparison.png)

### 一个可展示的真机测量例子

三次独立白底摆放的逐通道参考为 974、562、558.5、520、879 µs。
留一整次摆放验证中，课程固定白端 400 的 MAE 为 305.56 µs，逐通道参考为 30.69 µs。
只考虑短时噪声时，名义 95% 区间实际覆盖为 44.1%；加入摆放间变化后提高到 74.8%。
这支持区分“每次采样的快噪声”和“重新摆放时的慢变化”，仍不足以声称普遍的 95% 覆盖。
两个不确定度模型的点预测相同，区间改善不能说成均值更准确。

这些是真实静态测量与模型检查，**不是已经完成的真机跑圈对照**。
下一步需要正式用车在同一赛道和控制设置下的独立循迹记录。

## 6. 问题三：差异大时怎样分析、可视化，再优化？

1. **先确认比较对象相同。** 版本、地图、用车、轮径/轮距、起点、控制参数和指标定义必须对应。
2. **检查数据质量与时间。** 对齐启动信号，检查缺包/重复/缓存读数；真机约 50 ms 遥测与模型 10 ms 步不能按行号直接配对。
3. **把差异画出来。** 同时展示传感器时间序列、任务指标和位置参考；标清均值、重复次数和变异来源。
4. **定位差异属于哪一层。** 分别检查传感器读数、纸面电机负载/动态、里程计与外部定位、以及控制规则，不让传感器参数吸收所有误差。
5. **一次只改一个主要因素。** 固定其余条件，保留修改前模型；记录参数来源与模型假设。
6. **用未用于调参的完整试次或档位检验。** 不把一条连续轨迹随机拆行后当作独立训练/验证。

当前传感器模型有白端与静态变化幅度的测量依据，灰度跨度仍沿用名义值；黑端、饱和、空间足迹、
动态响应、通道相关性和参数跨车适用性尚未完成检验。模型复杂度增加本身不代表更贴合真机。
只有获得独立真机圈时后，才能报告相应的绝对误差 |T_sim−T_real| 与相对误差。

## 7. 左下角蓝线为什么不贴黑线？优化发现了什么？

蓝线是**车体中心轨迹**；绿色是 DN3 采样点，位于车体中心前方约 45 mm。
左下角为直角弯，前置传感器沿线时，车体中心可能内切，所以两条轨迹不必重合。
不能通过改传感器位置、地图或画线来让结果看起来更好。

![车体中心和 DN3 采样点的区别](supervision-2026-11-19-assets/body-vs-dn3.png)

独立副本测试了 6 档增益 × 4 档拐弯减速，共 24 个组合，固定传感器、电机、里程计、地图、
起点与种子。以下是同一个种子、PWM45 的控制器诊断，不与前表的五种子均值混用。

| 设置 | 全程车体偏差 p95 | FOLLOWING 时 DN3 偏差 p95 | SEARCHING 时长 |
|---|---:|---:|---:|
| 原增益 0.01，不减速 | 9.03 mm | 8.84 mm | 1.73 s |
| 增益 0.03，不减速 | 11.86 mm | 2.16 mm | 0.98 s |

更大增益使传感器更贴线、恢复时间变短，但车体中心偏差变大。
在同时约束整体车体偏差、路径速度与不停止的条件下，没有找到优于原设置的组合，因此保留原控制器。
这是一个需要解释的权衡，不把单个指标改善写成全面优化成功。
完整过程、选择条件与 24 份原始记录见[拐角诊断](https://github.com/Robotics-Science-Systems-Group119/StampC3_Line_Following_119/blob/052707463da6d0c12b491cca851e80acbe7fe253/phase2-sensors-aliiiaowo/corner-check/README.md)。

## 8. 下一步小组讨论清单

| 待确认事项 | 建议安排 | 应交付的证据 |
|---|---|---|
| 正式实验问题 | 是否比较传感器表示对圈时及循迹行为的预测能力 | 一句话问题、主要指标和控制条件 |
| 真机测试负责人 | 由小组确认；我配合传感器与记录定义 | 同车、同图、相同参数下的原始数据和外部计时 |
| 测试档位与重复 | 建议先 PWM45，再按组内确认增加 55/65；每档建议 5 次独立重摆 | 每次运行一个文件，保留失败及条件说明 |
| 数据划分 | 留出整次运行或一个档位作独立评估 | 调参与评估文件清单，避免用同一轨迹证明自己拟合成功 |
| 我的下一步 | 对齐两端记录，比较各通道与任务指标，再决定更新响应跨度、边界或其他因素 | 修改前/后/真机比较图和局限说明 |
| 组员配合 | 电机和里程计负责人检查自己的参数在正式工况下是否适用 | 用车、纸面条件、参数版本与适用范围 |

分工和实验档位是建议，尚不代表小组已商定；贡献按实际工作记录。
一条运行中的多个圈或 3,000 个采样步，也不等于同样数量的独立实验。

## 9. English speaking notes

Our project is line following. My Ass1 subsystem is the surface reflectance sensors, and my Ass2 contribution is sensor-model integration and simulation.

I implemented channel-specific white references, short-term noise and a persistent variation component between runs. I kept the team's motor model, calibrated odometry, map and main controller fixed. I recorded thirty-six simulations, saved actual Processing frames and CSV data, and checked the static white response by leaving out whole placements.

To address the meeting questions, I propose complete-lap period as the main task metric, together with sensor traces and recovery behaviour. Timing comes from timestamps; odometry supplies an estimated pose and is not independent ground truth. Real and simulated trials need matching settings and a consistent START definition.

The lower-left corner also illustrates why we should analyse differences before trying to remove them: the blue path is the body centre, while DN3 is forty-five millimetres ahead. A separate control sweep improved sensor tracking at the cost of body-centre error, so I retained the original controller.

Our next step is paired physical line-following trials and an independent evaluation. The existing motor and odometry measurements do not yet establish agreement in lap time or trajectory.

## 10. 证据入口与记录范围

- [传感器贡献 PR #1](https://github.com/Robotics-Science-Systems-Group119/StampC3_Line_Following_119/pull/1)
- [代码、原始仿真数据、截图与复现入口](https://github.com/Robotics-Science-Systems-Group119/StampC3_Line_Following_119/tree/052707463da6d0c12b491cca851e80acbe7fe253/phase2-sensors-aliiiaowo)
- [实测数据核查与留出验证](https://github.com/Robotics-Science-Systems-Group119/StampC3_Line_Following_119/blob/052707463da6d0c12b491cca851e80acbe7fe253/phase2-sensors-aliiiaowo/measurement-validation/data-review.md)

本页是教师问题的学生准备材料，不替代正式评分要求或教师确认的会议纪要。
教师意见来自用户提供的照片；结果来自已有记录，原始测量没有被修改。
文字、代码与分析由 Codex 辅助，学生需核实实验条件并理解结论。
