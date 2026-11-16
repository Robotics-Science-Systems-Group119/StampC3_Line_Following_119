# Phase 1 里程计子系统：ass1-odometry-czh

作者 ZiHengCheng777（程子恒），Assessment 1 选的是 Odometry 子系统。实验于 2026-11-15 至 11-16 完成，A3 测试纸平放在桌面上。

## 结论

| 参数 | 课程默认值 | 标定值 | 依据 |
|---|---|---|---|
| 轮子有效半径 r | 16.0 mm | **16.21 mm** | 直线 100 mm，5 次有效 |
| 有效轮距 B | 90.0 mm | **86.0 mm**（以 r = 16.21 为前提） | 原地转 180°，逆时针 5 次 + 顺时针 5 次有效 |
| 每圈计数 CPR | 358.3 | 358.3（未标定） | — |

- r：5 次平均 16.21 mm，标准差 0.40，95% 置信区间 15.71–16.71，包含 16.0，所以 r 的修正不算显著。里程计报告的位移很稳定（标准差 0.63 mm），离散主要来自手工测量（标准差 2.88 mm）。
- B：逆时针 87.4 mm（标准差 0.96），顺时针 84.6 mm（标准差 1.43），合并 86.0 mm（95% 置信区间 84.7–87.4，不包含 90）。
- 用课程默认值（16.0 / 90.0）时，里程计算出的转角比实际少约 4%（逆时针）到 7%（顺时针）。换成标定值后，在标定数据上两个方向的误差约为 ±1.6%。
- 两个方向的 B 差别显著（Welch t 检验 p ≈ 0.009），原因还没分清：可能是小车左右不对称，也可能是读角度时有约 3° 的固定偏差。合并值正好抵消固定读数偏差，所以推荐用 86.0 mm。另外逆时针和顺时针分别在下午和晚上测，方向和时段混在一起。
- 转动实验真正确定的是 r/B 这个比值（0.1885）。如果以后 r 改了，B 要按比例一起改。
- 留出检验（逆时针 90°、顺时针 −90° 各一次）待补。

## 坐标约定（练习 01 确认）

- θ = 0 时车头朝 +x，前进时 x 增大；逆时针转时 θ 增大。
- 车头是保险杠那一侧，USB 口在车尾。

## 实验方法

**直线（练习 02）**：固件调用 `startMoveDistance(100)`，每次开始前 `odometry.reset(0, 0, 0)`，运动前后各静止 1 秒。实际位移用尺子手工测量，读到 1 mm。r_new = r_used × d_actual / dx_est，5 次取平均。

**转动（练习 03）**：固件调用 `startRotateAngle(±π)`，r 已改为 16.21 mm，B 用默认的 90 mm。开始时车头的缝对准纸上角度刻度的 0°，车尾标记对准 180°；转完后读前端和后端各指向几度，实际转角取两者的平均，用来抵消转动中心偏移带来的读数误差。B_new = B_used × Δθ_odometry / Δθ_actual。

## 数据剔除

- 直线：15 日的 2 次是预实验，不计入。16 日 14:43–14:57 的 4 次因电池电量低（启动延迟约 6 秒，或超时不转）剔除。标定只用 16 日 15:19–15:25 的 5 次。
- 转动：15 次中剔除 5 次（碰到小车 2 次、超时 1 次、中心偏移异常 1 次、没有记录读数 1 次），详见 `data/rotation_calibration_excluded.csv`。有效的 10 次转动用时都在 1.4–2.3 秒，剔除的 5 次都在 5 秒以上。
- `data/trial_summary_backup_20261116-1530.csv` 是改标签之前的备份：16 日那 5 次直线标定当时误用了 `--role pilot`，事后改成了 `calibration`，其余内容没有改。

## 文件

```
ass1-odometry-czh/
├── firmware/OdometryTests/   真机测试固件（Arduino IDE 打开 OdometryTests.ino）
├── tools/capture_trials.py   电脑端串口采集脚本，每次试验存一个 CSV 并追加到汇总表
└── data/
    ├── translation_trial*.csv, trial_summary.csv   直线试验原始数据和汇总
    ├── rotation_trial*.csv, rotation_summary.csv   转动试验原始数据和汇总
    ├── rotation_calibration_valid.csv              10 次有效转动（含换算后的实际转角和 B_new）
    └── rotation_calibration_excluded.csv           5 次剔除及原因
```

## 固件改了什么

基于课程 `StampC3_Template`，只改了 `Controller.h` 和 `Controller.cpp`，其他文件与本仓库 `StampC3_Template/` 内容完全相同（逐个文件对比过）。

- `Controller.h`：加了三个私有函数的声明。
- `Controller.cpp`：`update()` 里注释掉了循迹和 WiFi 遥测，改为调用测试函数；文件末尾标有 `// Own code` 的部分是三个测试函数：
  - `reportOdometry`（练习 01）：每个控制周期打印一行位姿
  - `runTranslationTrial`（练习 02）：按一次按钮做一次 100 mm 直线试验
  - `runRotationTrial`（练习 03）：按一次按钮做一次转动试验，角度由采集脚本通过串口发送

换实验时，在 `update()` 里换成对应的那一行。板子设置与仓库 README 相同（M5StampC3，USB CDC On Boot = Disabled，115200）。WiFi 名和密码是课程模板自带的占位符。

## 怎么采集

需要 Python 3 和 `pip install pyserial`。

```
python3 tools/capture_trials.py --role calibration               # 直线
python3 tools/capture_trials.py --role calibration --angle 180   # 逆时针转 180°
python3 tools/capture_trials.py --role holdout --angle -90       # 顺时针转 90°，留出检验
```

macOS 上脚本会自动找串口，Windows 上用 `--port COM3` 这样指定。按 StampC3 上的按钮开始一次试验，结束后脚本会提示输入实测值。

## AI 使用说明

测试函数、采集脚本和数据整理在 AI 助手（Claude）辅助下完成；实验操作、测量和读数由本人完成。
