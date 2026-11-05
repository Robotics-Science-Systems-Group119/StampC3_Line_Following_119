# Surface Reflectance Sensors 实验进度

Group 119 · Line Following · 2026-11-05 · GitHub 账号 Aliiiaowo

本目录记录反射传感器个人子系统实验的当前进展，供监督会议展示、复现和后续改进。

| 工作 | 当前证据 |
|---|---|
| 开发环境与真机串口 | Arduino IDE 2.3.10，M5StampC3，115200 baud，完成上传并获得真机输出 |
| 练习 1 五路读数 | 白底与黑底各 13 行截图转录，以及一次手动移动的 5,679 行探索记录 |
| 练习 2 白底重复摆放 | 3 次摆放，每次 50 个五路快照，共 750 条读数 |
| 练习 2 灰白底探索 | 3 次摆放，共 750 条读数，用户说明可能仅中间三路覆盖目标区域，正式对照待重测 |
| 分析 | 五路白底参考、批内与批间波动、箱线图、时间序列、执行过的课程笔记本副本 |
| 仿真基线 | 已跑通 Processing 4.5.7 Sandbox；新 A3 赛道一次 30 秒、3,000 行固定步长记录；模型标定与真机对照待完成 |

## 会议先看这两份

- [汇报总结与中英文讲稿](notes/supervision-summary.md)
- [实验笔记与采集操作](notes/experiment-log.md)
- [第 7 周附近监督会议与小组协作清单](notes/team-handoff.md)

完整结果与图见[练习 2 分析报告](analysis/SurfaceSensors02-analysis.md)。

代码编译、数据复核与当前 GitHub 同步情况见[检查记录](notes/verification.md)。

## 仿真进展

[运行记录、原始仿真 CSV 与轨迹图](simulation/README.md)；[组员成果核查与后续计划](simulation/repository-review.md)。

已区分旧矩形赛道和组员新 A3 赛道，记录版本与地图 SHA。30 秒运行中 FOLLOWING 26.95 s、SEARCHING 3.05 s、STOPPED 0 s；这些为一次模型运行的控制状态统计，不是真机成功率或跟踪误差。

## 五路白底参考

先算每次摆放的中位数，再取三次中位数的中位数。编号沿用串口数组索引。

| 传感器编号 | 白底参考 (µs) | 三次摆放中位数的样本 SD (µs) |
|---|---:|---:|
| 0 | 974 | 24.7 |
| 1 | 562 | 19.1 |
| 2 | 558.5 | 44.5 |
| 3 | 520 | 35.1 |
| 4 | 879 | 13.4 |

参考值适用于本次白底条件。三次摆放中位数的 SD 描述摆放重复性，中位数的置信区间尚待专门估计。完整三次值及批内 SD 保留在分析报告中。

## 文件导航

| 目录 | 内容 |
|---|---|
| `firmware/SurfaceSensors01/` | 可在 Arduino IDE 打开的五路显示程序 |
| `firmware/SurfaceSensors02/` | 带 W/G 选择、实体按键启动及 50 快照停止的静态采集程序 |
| `data/exercise01/` | 截图读数笔记、手动移动探索记录 |
| `data/exercise02/` | 六份原始单批 CSV、合并的官方笔记本输入、条件记录表 |
| `analysis/` | 课程笔记本实测副本、分析报告、图表、可复现分析脚本与依赖 |
| `notes/` | 实验操作、代码说明、汇报总结、检查记录 |

## 复现

在 Arduino IDE 中打开对应 `.ino`，选择 M5StampC3，USB CDC On Boot 设为 Disabled，波特率 115200。需要 M5Stack ESP32 核心以及 Pololu `LSM6`、`LIS3MDL` 库。已测试的 FQBN 为 `m5stack:esp32:m5stack_stamp_c3:CDCOnBoot=default,UploadSpeed=115200`。

Python 3.12 环境下，在本目录运行以下命令。

```bash
python -m pip install -r analysis/requirements.txt
python analysis/analyse.py
```

脚本读取六份单批 CSV，核对快照、编号及时间戳，生成汇总 CSV、合并输入及两张图。笔记本从 `../data/exercise02/reflectance_exercise02.csv` 读取数据，在本地 Jupyter 中从头运行即可。使用 Colab 时上传该 CSV，并将 `CSV_FILENAME` 设为上传后的文件名。

## 来源与开发记录

固件从 Paul O'Dowd 的课程模板派生，沿用模板的硬件通信、计时、IMU、WiFi 与里程计文件及许可。采集例程修改、数据转录、分析整理由 Codex 辅助完成，实物摆放、按键操作与采样由学生实施。研究结论与实验条件需由学生核实并解释。[课程代码](https://github.com/paulodowd/RoboticsScienceAndSystems)

分析笔记本来自课程官方练习 2，已选择真实数据并保留原有示例生成代码。执行结果通过 Python 顺序运行代码单元后保存。副本开头注明灰白底覆盖问题。[官方分析笔记本](https://github.com/semtm0043-42/semtm0043-42.github.io/blob/main/notebooks/reflectance-exercise-02-baseline-offset.ipynb)

上传副本中的可选 WiFi 密码使用示例占位符。这两个采集程序通过 USB 串口输出，当前启动路径没有调用 WiFi 服务启动函数。
