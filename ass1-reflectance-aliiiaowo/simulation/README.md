# 仿真基线运行与采集记录

Aliiiaowo · Group 119 · Line Following · 2026-11-05（Europe/London）。

## 已完成的工作

已在 Processing 4.5.7 中运行小组 GitHub 的 DigitalTwin 基线，观察到 Sandbox 小车运动，
打开五路传感器、左右电机 PWM 与编码器曲线。随后同步组员新赛道，使用独立采集副本完成
**一次 30 秒模拟时间的记录，共 3,000 行、每行一个 10 ms 模型步**。

这属于基线复现与数据采集贡献。模型参数尚未用本人的传感器测量或组员的电机测量重新标定，
本次没有连接真机，也没有完成真机与仿真的定量验证。

## 两个地图版本

| 版本 | 记录内容 |
|---|---|
| 最初下载的矩形赛道 | 原始 Sandbox 运行截图；地图 420×297 px，SHA-256 见清单 |
| 组员新 A3 赛道 | 对应小组提交 `7711a1c`，含 PNG、SVG、PDF；独立采集一次 30 秒 CSV |

十份 PDE 的文本经统一换行后与审核版本一致。下载副本与 Git 工作副本有换行符差异，
不能据此声称原始字节完全一致；地图内容确实不同。
完整版本与 SHA-256 记录见 [baseline-manifest.json](baseline-manifest.json)。

## 数据与结果

- [原始 30 秒 CSV](data/baseline-30s.csv)
- [对应实际采样地图](data/surface.png)
- [统计结果 JSON](baseline-summary.json)
- [原始矩形赛道窗口截图](evidence/rectangular-baseline.jpg)
- [新赛道 30 秒完成窗口截图](evidence/latest-track-30s.jpg)

| 检查项 | 实际记录 |
|---|---|
| 独立运行次数 | 1 |
| 模拟时间 | 30.00 s，固定步长 10 ms |
| CSV 时间戳 | 10–30,000 ms，3,000 个不同且连续的模型步 |
| FOLLOWING 状态 | 2,695 步，即 26.95 s |
| SEARCHING 状态 | 305 步，即 3.05 s |
| STOPPED 状态 | 0 步 |
| 左右 PWM 范围 | 左 −35～45；右 35～61 |
| 最终模型位置 | x=120.81831 mm，y=101.26129 mm，θ=9.427425 rad |

SEARCHING 是控制器根据中心传感器阈值进入的状态，不等于外部位置参考测得的丢线误差。
没有独立计圈或任务完成判定，本记录不报告完成率、圈速或预测准确率。
只有一次确定性模型运行，3,000 行不是 3,000 次独立试验。

![模拟轨迹与 PWM](baseline-trajectory.png)

轨迹图按 `SurfaceSensorModel.pde` 的世界坐标到像素坐标关系放置地图，保留完整原始轨迹。
截图中的地图朝向与源图存在上下翻转的显示现象，尤其可通过新图的不对称弯道识别；
应核对 `Simulator.draw()` 的 `scale(zoom,-zoom)` 与地图绘制，以及采样函数中的 pixelY 转换。
本次未修改该显示行为，不能单凭窗口上的地图重叠判断横向误差。

## 采样方法与代码归属

基于小组提交 `7711a1ca460b09bcb5e8097a0548e49c62662367`。
[prepare_capture.py](prepare_capture.py) 将团队 DigitalTwin 复制到单独的 `CaptureBaseline` sketch，
新增 `BaselineCapture.pde`，在 setup 中打开记录器，在每次物理积分后记录一行。
采集到 30 秒后 flush、关闭 CSV 并 `noLoop()`，冻结完成画面。

`Controller.pde`、`MotorsModel.pde`、`SurfaceSensorModel.pde`、`RobotSimulation.pde`、
`OdometryModel.pde`、`TaskTimer.pde`、`TCPTelemetry.pde`、`Graphing.pde` 与地图不变。
仅在主入口和 Simulator 中增加采集调用及完成时停止更新，未更改控制规则和物理方程。
模型采用原有固定步长；本次记录不足以评价宿主机墙钟时间或实时性能。

CSV 每行记录当前步积分后的姿态、编码器及轮速，PWM 是该步使用的命令。
五路 surface 值为该步控制器在积分前缓存的采样，因此与行中的积分后姿态相差最多一个模型步，
不要把二者当成同一瞬间的空间测量。`simulation_time_ms` 是模型时钟，不是主机时间。
`controller_mode` 编号为 0 WAITING、1 FOLLOWING、2 SEARCHING、3 STOPPED。
轮速单位 mm/s，位置 mm，角度 rad，编码器为模型浮点计数；surface 为理想模型接口读数。

已有窗口的五秒图表没有被反推或伪造成 CSV；连续 CSV 来自本次重新运行的采集副本。
源模型与团队基线来自课程及组员；新采集辅助脚本、分析与文字由 Codex 辅助完成。
学生应理解这些方法并核实结论。课程许可沿用仓库 GPL-3.0。

## 复现

在小组仓库根目录运行下列命令，第二个路径选择尚未含 CaptureBaseline 的新目录。

```bash
python ass1-reflectance-aliiiaowo/simulation/prepare_capture.py . work/baseline-run-new
```

用 Processing 4 打开生成的 `work/baseline-run-new/CaptureBaseline/CaptureBaseline.pde`，点击 Run。
30 秒模拟时间后，CSV 保存在该 sketch 目录的 `baseline-30s.csv`，窗口标题标记 DONE 30s。
生成时保存 `source-hashes.json`，用于说明使用了哪一版本的源文件；日后源模型改变时结果也可能改变。

原始 CSV 保存在新目录，确认条件后再作为一次新运行归档，不覆盖这次记录。
分析脚本 [analyse_baseline.py](analyse_baseline.py) 从自身旁边的 `data/` 读取 CSV 与地图，
依赖 matplotlib 与 Pillow；本人的传感器 `analysis/requirements.txt` 已包含相应分析依赖。

## 小组接下来做什么

完整核查与建议顺序见 [组员成果核查与下一步](repository-review.md)。
建议先统一新地图和起点，解决显示坐标核对，建立同格式的真机日志，
优先选择一个明确的模型差异作受控比较，再决定增加传感器或电机模型复杂度。
