# Phase 1 里程计子系统：ass1-odometry-czh

作者 ZiHengCheng777（程子恒），Assessment 1 选的是 Odometry 子系统。实验于 2026-11-15 至 11-24 完成：11-15 至 11-16 测 r 并做 180° 先导，11-23 做检验，11-24 补齐最终数据。A3 测试纸平放在桌面上，数据通过 USB 串口以 100 Hz 记录。

## 结论（最终数据）

| 参数 | 课程默认值 | 结果 | 依据 |
|---|---|---|---|
| 轮子有效半径 r | 16.0 mm | **16.21 mm**（95% 置信区间 15.71–16.71） | 直线 100 mm，5 次有效 |
| 有效轮距 B，180° 原地转 | 90.0 mm | **86.32 mm**（86.00–86.63） | 11-24 同一时段，逆时针、顺时针各 5 次 |
| 有效轮距 B，90° 原地转 | 90.0 mm | **88.89 mm**（87.92–89.85） | 11-23 和 11-24，逆时针、顺时针各 5 次 |
| 每圈计数 CPR | 358.3 | 358.3（未标定） | — |

B 都以 r = 16.21 mm 为前提。

- **方向没有影响。** 11-16 先导里逆时针 87.4、顺时针 84.6 mm（Welch t 检验 p = 0.008），但两个方向是分开测的（下午和晚上）。90° 时两个方向一致（89.2 和 88.6 mm，p = 0.50）。11-24 在同一时段重测 180° 的两个方向，差异没有再出现（86.5 和 86.2 mm，p = 0.34）。
- **转角大小有影响。** 90° 比 180° 大 2.6 mm（p = 0.0001），只看 11-24 也大 2.4 mm。要靠读数偏差造出这个差，读数得系统性地偏约 5°，而读数精度是 1°。单一的 B 不能同时适用两种转角。
- **可能的解释（未验证）**：每次转向有固定的航向损失，例如起停时车轮在纸上打滑。用 B(θ) = B*(1 + δ/θ) 描述，得到 B* = 83.7 mm、δ ≈ 每次 5.5°，预测 360° 时 B = 85.0 ± 0.6 mm。
- **对数字孪生的建议**：两个方向用同一个 B，并和 r = 16.21 mm 配对使用（r/B = 0.188）。默认用 86.3 mm，90° 左右的原地转用 88.9 mm。继续检验有两个办法：沿赛道跑完整一圈，看里程计 θ 的变化是否约等于 2π；逆时针、顺时针交替测 360° 转向。
- 转动实验真正确定的是 r/B 这个比值。如果以后 r 改了，B 要按比例一起改。
- 小组 Phase 2 从 2026-11-17 起改用 FallingFrost 那辆车（r = 16.23 mm、B = 84.8 mm，见 `work/odometry-calibration-hbx/`）。本目录的数值属于 ZiHengCheng777 这辆车。

## 实验过程

| 阶段 | 日期 | 内容 | 有效次数 | 用途 |
|---|---|---|---|---|
| 测 r | 11-16 | 直线 100 mm | 5 | 最终 |
| 180° 先导 | 11-16 | 逆时针 5 次（下午）+ 顺时针 5 次（晚上） | 10 | 探索 |
| 180° 检验 | 11-23 | 逆时针、顺时针各 1 次 | 2 | 探索 |
| 90° 验证 | 11-23、11-24 | 逆时针 5 次 + 顺时针 5 次 | 10 | 最终 |
| 180° 重测 | 11-24 | 逆时针 5 次 + 顺时针 5 次，同一时段 | 10 | 最终 |

先导显示两个方向有差别，90° 验证时两边基本相同，于是在同一时段重测 180°，差别没有再出现。

## 数据分类

一共 58 次试验（直线 11 次、转向 47 次），分成三类：

- **有效（25 次）**：测 r 的直线 5 次（`trial_summary.csv` 里 role 为 `calibration`），加上最终的 20 次转向（`data/rotation_valid_all.csv`）。
- **探索（14 次）**：数据本身有效，但只用来说明探索过程，不进最终统计。包括早期的 12 次转向（`data/rotation_exploration.csv`）和 11-15 的 2 次直线预实验。
- **不使用（19 次）**：故障（碰到车、超时或轮子卡住、转得过慢、低电量），或读数缺失、录错、读法不一致。转向 15 次见 `data/rotation_excluded_all.csv`，每次都写了理由；直线 4 次是 11-16 14:43–14:57 电量低时做的（起步延迟约 6 秒，或超时不转）。
- 11-24 02:19:54 那次 180° 逆时针，按下按钮后 6.7 秒才起步（正常 1.0 秒），起步前编码器没有动；转动本身正常（1.40 秒，两轮同步），不符合任何剔除条件，所以保留，`rotation_valid_all.csv` 的 note 里写了说明。
- 11-24 02:19–02:23 的 10 次 180° 指令都是逆时针，其中双数次的终点读数是按顺时针读的，读法和其它试验不一致，所以不使用。
- `data/trial_summary_backup_20261116-1530.csv` 是改标签之前的备份：16 日那 5 次直线标定当时误用了 `--role pilot`，事后改成了 `calibration`，其余内容没有改。

## 坐标约定（练习 01 确认）

- θ = 0 时车头朝 +x，前进时 x 增大；逆时针转时 θ 增大。
- 车头是保险杠那一侧，USB 口在车尾。

## 实验方法

**直线（练习 02）**：固件调用 `startMoveDistance(100)`，每次开始前 `odometry.reset(0, 0, 0)`，运动前后各静止 1 秒。实际位移用尺子手工测量，读到 1 mm。r_new = r_used × d_actual / dx_est，5 次取平均。

**转动（练习 03）**：固件调用 `startRotateAngle(±π/2)` 或 `startRotateAngle(±π)`，r 已改为 16.21 mm，B 用默认的 90 mm。开始时车头的缝对准纸上角度刻度的 0°，车尾标记对准 180°。转完后读前端和后端各指向几度，读到 1°，实际转角取两者的平均，用来抵消转动中心偏移带来的读数误差。B_new = B_used × Δθ_odometry / Δθ_actual。读数和起始对准误差约 ±1°，对应 B 在 180° 时约 ±0.5 mm，在 90° 时约 ±1 mm。

## 文件

```
ass1-odometry-czh/
├── firmware/OdometryTests/   真机测试固件（Arduino IDE 打开 OdometryTests.ino）
├── tools/capture_trials.py   电脑端串口采集脚本，每次试验存一个 CSV 并追加到汇总表
├── analysis/make_figures.py  复现报告里的所有数字和两张图
└── data/
    ├── translation_trial*.csv, trial_summary.csv   直线试验原始数据和汇总
    ├── rotation_trial*.csv, rotation_summary.csv   转动试验原始数据和汇总（采集时写下，未改动）
    ├── rotation_valid_all.csv                      最终分析用的 20 次转向（读数、实际转角、B 等）
    ├── rotation_exploration.csv                    探索阶段的 12 次有效转向
    ├── rotation_excluded_all.csv                   不使用的 15 次转向及原因
    ├── rotation_calibration_valid.csv              旧版中间结果（11-16 先导），已被上面三个文件取代
    ├── rotation_calibration_excluded.csv           旧版中间结果（11-16 先导的剔除）
    └── rotation_holdout_check.csv                  旧版中间结果（11-23 检验）
```

原始转向文件名里的 `±1.5708` 是 90°，`±3.1416` 是 180°。编码器计数是累计值，每次试验要用差值。

## 怎么复现报告里的数字和图

需要 Python 3 和 numpy、pandas、scipy、matplotlib。

```
python3 analysis/make_figures.py
```

脚本读 `data/rotation_valid_all.csv`、`data/rotation_exploration.csv` 和 `data/trial_summary.csv`，打印报告里用到的所有统计结果，并生成 `report/figures/fig_b.pdf`（每次转向的 B，按阶段和方向）和 `report/figures/fig_twin.pdf`（三种 B 下孪生和真车转角的差）。

## 固件改了什么

基于课程 `StampC3_Template`，只改了 `Controller.h` 和 `Controller.cpp`，其他文件与本仓库 `StampC3_Template/` 内容完全相同（逐个文件对比过）。

- `Controller.h`：加了三个私有函数的声明。
- `Controller.cpp`：`update()` 里注释掉了循迹和 WiFi 遥测，改为调用测试函数；文件末尾标有 `// Own code` 的部分是三个测试函数：
  - `reportOdometry`（练习 01）：每个控制周期打印一行位姿
  - `runTranslationTrial`（练习 02）：按一次按钮做一次 100 mm 直线试验
  - `runRotationTrial`（练习 03）：按一次按钮做一次转动试验，角度由采集脚本通过串口发送

换实验时，在 `update()` 里换成对应的那一行。板子设置与仓库 README 相同（M5StampC3，USB CDC On Boot = Disabled，115200）。WiFi 名和密码是课程模板自带的占位符。

## 怎么采集

需要 Python 3 和 `pip install pyserial`。小车用 USB 线连电脑。

```
python3 tools/capture_trials.py --role calibration               # 直线
python3 tools/capture_trials.py --role holdout --angle 180       # 逆时针转 180°
python3 tools/capture_trials.py --role holdout --angle -90       # 顺时针转 90°
```

macOS 上脚本会自动找串口，Windows 上用 `--port COM3` 这样指定。每次运行脚本只发一个角度，换方向要先按 Ctrl+C 停掉再重新运行。按 StampC3 上的按钮开始一次试验，结束后脚本会提示输入实测值。

## AI 使用说明

测试函数、采集脚本、数据整理和分析脚本在 AI 助手（Claude）辅助下完成；实验操作、测量和读数由本人完成。
