# 监督会议进展总结

记录日期为 2026-11-05，供下一次监督会议使用。个人研究对象为 surface reflectance sensors，小组项目为 Line Following。

## 已经完成的内容

1. 配置 Arduino IDE 与 M5StampC3，完成上传并观察到五路串口输出。
2. 改造课程模板，得到按键启动的五路显示程序和 W/G 选择的静态批次采集程序。批次程序等待按键后稳定 1 秒，记录 50 个新时间戳的快照，采集完成后统一输出 CSV。
3. 采集白底三次独立摆放，每次 50 个快照、每个快照五路，共 750 条读数。
4. 采集灰白底三次探索记录，共 750 条读数。采样后发现目标区域可能只覆盖中间三路，已把这个问题写入记录，正式对照将重新采集。
5. 用真实数据执行课程分析笔记本代码，生成每路白底参考、每批均值/中位数/方差/SD、箱线图和时间序列。

6. 已在 Processing 4.5.7 跑通团队 DigitalTwin Sandbox，保存旧矩形赛道截图。同步新赛道后，通过独立采集副本完成一次 30 秒模型记录，共 3,000 个 10 ms 步。模型与控制器保持原样。

## 仿真结果与小组下一步

[仿真运行记录与原始数据](../simulation/README.md)；[组员成果核查与计划](../simulation/repository-review.md)。本次 FOLLOWING 26.95 s、SEARCHING 3.05 s，未进入 STOPPED；不等于真机任务成功率。组员已有负载电机数据，当前 DigitalTwin 仍是无死区的瞬时线性模型。需先统一最新赛道、起点、显示/采样坐标，再确定真机日志负责人及一个主要模型比较因素。

## 可以展示的结果

| 串口编号 | 白底试次 1 / 2 / 3 中位数 (µs) | 选用的白底参考 (µs) |
|---|---|---:|
| 0 | 974 / 1003.5 / 954.5 | 974 |
| 1 | 585 / 562 / 547 | 562 |
| 2 | 618.5 / 558.5 / 531.5 | 558.5 |
| 3 | 570.5 / 520 / 503 | 520 |
| 4 | 901.5 / 879 / 877.5 | 879 |

编号 0 和 4 的白底读数在这三次摆放中持续高于中间三路。编号 2 的摆放中位数相差 87 µs，其批间中位数 SD 为 44.5 µs，而典型批内读数 SD 为 10.4 µs，说明复现摆放条件值得进一步检查。各批记录约 0.49 秒。

灰白底中间三路读数上升，但表面覆盖范围仍有疑问。当前只能把它作为探索观察，正式的均匀表面对照需要重做。短时截图中黑底读数接近 2933 µs 的现象仍需通过独立饱和实验解释。

## 对小组循迹任务的意义

循迹控制依赖不同通道对线条与背景的读数差。当前结果提示，数字孪生中值得评估逐通道参考值和测量波动。下一步可在确定输入定义后，用当前参考值做候选参数，再通过独立数据比较模型输出与真机输出。模型接入、动态循迹性能验证和真机/仿真对照尚待完成。

## 接下来要做

1. 用足够宽的均匀浅灰表面覆盖全部五路，重新做三次独立摆放，保留旧批次及覆盖说明。
2. 记录光照、传感器离地高度、表面区域和摆放照片，核对五路物理位置。
3. 复查批次间变化，并用更长记录观察短时漂移与稳定性。
4. 在重复性证据完善后，决定仿真中的传感器参考、噪声和响应模型，并用留出的数据检查。

## 一分钟英文讲稿

My individual subsystem is the surface reflectance sensor array, within our group's line-following project. I have configured the StampC3 environment and adapted the course template to collect labelled five-channel measurements.

I recorded three independent placements on white, with fifty snapshots per placement. I then used the course analysis notebook with my measured CSV data. The five operational white references are 974, 562, 558.5, 520 and 879 microseconds for array indices zero to four. I also compared variation within a placement with changes between placements. Sensor two showed a noticeable shift between placements.

I collected three exploratory off-white trials, but subsequently identified that the target region may only have covered the middle three sensors. I have retained those records with the limitation documented. My next step is to repeat that comparison with a uniform surface under the whole array and to record the lighting, height and placement more carefully. These measurements will inform the sensor model, followed by an independent comparison between the real robot and the digital twin.

I have also reproduced our team DigitalTwin in Processing 4 and recorded one thirty-second baseline run on the latest A3 map, with three thousand fixed-step records. The controller and physical models were unchanged. I will next agree comparable physical trials and evaluate one evidence-based model change.

## 展示时的文件顺序

先打开[实验目录首页](../README.md)，展示白底参考表，再打开[箱线图](../analysis/SurfaceSensors02-placements.png)与[分析报告](../analysis/SurfaceSensors02-analysis.md)。需要解释采样方法时打开 `firmware/SurfaceSensors02/Controller.cpp` 中的 `testOffset`。代码、原始数据与分析均可从本目录追溯。

汇报中的实现说明和文字由 Codex 辅助整理。学生需理解采样方法与统计量，并结合实际摆放情况作答。
