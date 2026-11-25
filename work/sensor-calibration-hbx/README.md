# 传感器标定 — FallingFrost 的车（Exercise 02 Offset）

课程 `reflectance.html` 的传感器实验有 7 个 exercise。现在先做 **Exercise 02：Offset（白底参考）**。

固件是 `ass1-reflectance-aliiiaowo/firmware/SurfaceSensors02` 的工作副本，未改测量逻辑；
`robot.initialise("119")`，电机全程为 0，只用 USB 串口，不启 WiFi。

## 上传

Arduino IDE 打开：

```
work\sensor-calibration-hbx\SurfaceSensors02\SurfaceSensors02.ino
```

- 板子：M5Stack StampC3
- `USB CDC On Boot` → **Disabled**
- 上传速度 115200
- 端口：CH9102 的 COM 口

上传后**关掉 Arduino IDE 的串口监视器**，否则采集脚本打不开串口。

## 采集

车放在**大面积纯白**上（A3 纸空白区即可），五路都要在白底上，不要压到黑线。
电机不转；采集期间不要碰车。

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_offset.py" `
  --port COM3 --trials 3
```

每次流程：

1. 把车放好（**独立摆放**，不是在同一位置反复按）；
2. 在脚本里按 Enter，脚本发送 `W`；
3. 看到 `# ARMED W` 后，按 StampC3 按钮；
4. 固件等 1 秒稳定，然后采 50 个新快照（10 ms 间隔），最后一次性打印 250 行 CSV；
5. 脚本写入 `data\reflectance_exercise02.csv`，再放回/换位置做下一次。

3 次白底摆放完成后，脚本结束。可选：

```powershell
... --trials 3 --check
```

最后会再做 1 次灰白底（`G`），用于课程 notebook 的 `offsetTest_offwhite` 对照。没有合适的均匀灰白表面可以跳过。

## 输出格式

课程 Exercise 02 notebook 要求的 6 列：

```
test_name,trial_num,sample_num,sample_time,sensor_num,sensor_reading
```

- `test_name = offsetTest_white` / `offsetTest_offwhite`
- 每个快照的 5 路共享 `sample_num` 和 `sample_time`
- 50 个连续快照 **不是** 50 次独立摆放；`trial_num` 才是独立摆放

用课程 notebook：

`notebooks/reflectance-exercise-02-baseline-offset.ipynb`

把 `CSV_FILENAME` 指向 `data\reflectance_exercise02.csv`，`USE_EXAMPLE_DATA = False`。

## 注意

- 不要用黑线/赛道做白底；用纯白纸。
- 每次独立摆放都要重新拿起、换个位置放下，不要在同一位置反复按。
- 车必须静止；脚本会检查 50 个新快照的 `sample_time` 是否唯一。
- 如果 `# TIMEOUT: fewer than 50 fresh snapshots`，重做这一组。
- 这组数据的用途：替换仿真里 Aliiiaowo 那辆车的白底参考，得到**你这辆车**的逐通道白底和噪声。

## Exercise 03 Saturation（黑色/灰度端）

固件：`SurfaceSaturation/SurfaceSaturation.ino`（从 Offset 固件复制并改的）。

1. 打印 `课程参考\printable_materials\testsheet_2.pdf`，A3、100%。确认灰度块实际尺寸；如果一块灰度区不能同时盖住五路传感器，改用大面积黑/白/灰纸或自己打印大色块，记录实际标签。
2. 上传 `SurfaceSaturation.ino`，关掉串口监视器。
3. 采集：

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_saturation.py" `
  --port COM3 --values 255,204,153,102,51,0 --trials 1
```

`255,204,153,102,51,0` 对应测试纸的 100/80/60/40/20/0% 灰度标签（8-bit 约定，0=黑、255=白）。如果你用的是别的灰度纸，按实际标签改 `--values`。

每一档：

1. 把车放在该灰度块上，尽量让五路都覆盖同一色调；
2. 在脚本里按 Enter，发送 `S<value>`；
3. 看到 `# ARMED ...` 后按 StampC3 按钮；
4. 固件采 50 个快照，打印 350 行 CSV；脚本写入 `data\reflectance_exercise03.csv`；
5. 换下一档。

输出 7 列，课程 notebook 用：

`notebooks/reflectance-exercise-03-saturation.ipynb`

## Exercise 07 Spatial footprint（空间足迹）

固件：`SurfaceFootprint/SurfaceFootprint.ino`。这一步只对准**一路**传感器（默认 DN4, index 3），
其他通道也会记录，但只有选定的那一路参与分析。

1. 用 `testsheet_2.pdf` 左侧黑条：宽度 14、12、11、10、9、8、6、5、4、3、2、1 mm，长 40 mm。
   A3、100% 打印，量一下实际宽度。
2. 上传 `SurfaceFootprint.ino`，关掉串口监视器。
3. 采集：

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_footprint.py" `
  --port COM3 --sensor 3 --widths 14,8,4 `
  --position-max 20 --position-step 2 --direction increasing `
  --repeat-width 8
```

流程：

1. **参考**：先把选定传感器放在大面积纯白上，按 Enter → 发 `W` → 按按钮；再放大面积纯黑上，发 `B`。
   各 50 个快照，写入 `reflectance_exercise07_references.csv`。
2. **宽度 14 mm**：把 DN4 对准黑条中心，从白区开始，按 `-20, -18, …, +20 mm` 逐点移动；
   每个位置停手、按 Enter 发 `F,14,increasing,<pos>`、按按钮、等 50 个快照。
3. **宽度 8 mm、4 mm** 同样做。
4. 最后可选：8 mm 反向再走一遍（`--repeat-width 8`），验证重复性。

注意：

- 电机不转；移动后停手，等读数稳定再按按钮；不要边走边记。
- 以选定传感器的位置为 `position_mm`，黑条中心为 0；起点/终点要在白区，两端都恢复稳定白底。
- 保持高度、朝向、光照一致；每次重新对中心时记录为新的 `trial_num`。
- 课程 notebook：`reflectance-exercise-07-spatial-footprint.ipynb`；
  `SELECTED_SENSOR = 3`，`CSV_FILENAME = "reflectance_exercise07.csv"`，
  `REFERENCE_CSV_FILENAME = "reflectance_exercise07_references.csv"`。

预期行数：3 个宽度 × 21 个位置 × 50 快照 × 5 路 = 15,750 行；再加参考。

## Exercise 07 exploratory drag 结果（2026-11-25）

实际采用连续拖动：DN4 对准左侧实心黑条，按 1→14 mm 宽度顺序、每 5 mm 停 2–3 s，
一次记录 16,330 个 10 ms 样本（163 s）。黑白参考沿用
`reflectance_exercise07_references.csv`（DN4：W = 594 µs，B = 2226.5 µs）。

峰值（每组 top-20 中位数）与归一化：

| 宽度 mm | 峰值 µs | z |
|---:|---:|---:|
| 1 | 729.5 | 0.083 |
| 2 | 750.0 | 0.096 |
| 3 | 877.0 | 0.173 |
| 4 | 1026.5 | 0.265 |
| 5 | 990.0 | 0.243 |
| 6 | 1149.0 | 0.340 |
| 8 | 1582.5 | 0.606 |
| 9 | 1654.5 | 0.650 |
| 10 | 1725.0 | 0.693 |
| 11 | 1629.0 | 0.634 |
| 12 | 1897.0 | 0.798 |
| 14 | 2010.5 | **0.868** |

- **没有平台**：14 mm 条只到黑参考的 86.8%，曲线仍上升；median `w/z` 估计 **F≈15.6 mm**，
  保守说法是 **≥14 mm**。
- 这是**探索性**拖动：手推、一遍、位置没有逐点标签；5/11 mm 峰值偏低，最可能是没停在 0 位置。
- 只测了 DN4；模型里把 15.6 mm 作为所有通道的直径是**第一假设**，不是五路都测过。
- 原来的 14 mm 静态手动扫描数据是错误条带，已移到 `data_discarded/`，未用于任何拟合。

文件：

- 原始连续数据：`data/reflectance_exercise07_drag.csv`
- 峰值表：`data/drag_peak_summary.md`
- 峰值图：`data/drag_peak_vs_width.png`
- 时间序列/分段诊断：`data/drag_timeseries.png`、`data/drag_zoom.png`

这些参数已经接入 `DigitalTwin/SurfaceSensorCalibration.pde` 的 **mode 4
（MODEL_MEASURED_FOOTPRINT，当前默认）**；见 `docs/sensor-model.md`。
