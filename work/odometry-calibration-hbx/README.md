# 里程计标定 — FallingFrost 的车（2026-11-17）

目的：直线 100 mm 标定有效半径 r，原地旋转标定有效轮距 B（旋转只给出 r/B，两者要合起来用）。
几何初值：**r = 15.6 mm，B = 84.5 mm**（卷尺量，仅作起始值）。

固件是 `ass1-odometry-czh/firmware/OdometryTests/` 的工作副本，改了：

- `Controller.cpp`：`R_EFF_MM = 15.6f`
- `Controller.cpp`：`B_USED_MM = 84.5f`，旋转试验开始时写入 `odometry.wheelSeparationMm`
- `OdometryTests.ino`：`setMotionHelperGeometry(15.6, 15.6, 84.5)`，让命令的 180° 更接近实际 180°；
  标定仍按实测角度计算，不依赖命令角度
- **WiFi 输出**：旋转试验的 header、数据行和 `# trial_end` 同时走 USB 串口和 TCP；
  `angle_deg=...` 命令也可以从串口或 TCP 发进来
- `OdometryTests.ino` 的 WiFi SSID/密码沿用 Phase 1 的 `StampC3-hbx`（**密码在本机文件里，已被
  `.gitignore` 排除，不要把 `OdometryTests/` 提交**）

采集脚本：`capture_rotation_wifi.py`（WiFi，推荐）和 `capture_trials.py`（USB 串口，备用）。

## 上传

Arduino IDE 打开 `OdometryTests/OdometryTests.ino`：

- 板子：M5Stack StampC3
- `USB CDC On Boot` → **Disabled**（`CDCOnBoot=default`）
- 上传速度 115200
- 串口：`USB-Enhanced-SERIAL CH9102 (COM3)`（以设备管理器为准）

上传后**关掉 Arduino IDE 的串口监视器**，否则采集脚本打不开串口。

## 采集（WiFi，推荐）

旋转时不需要拖着 USB 线：上传完固件后拔线，车用电池供电。

1. 电脑连到小车热点 **`StampC3-hbx`**（提示“无 Internet”是正常的）。
2. 先做 5 次逆时针：

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\tools\capture_rotation_wifi.py" `
  --role calibration --angle 180 `
  --surface "A3 test sheet on desk"
```

3. 再做 5 次顺时针，把 `--angle 180` 改成 `--angle -180`。

脚本连接 `192.168.4.1:80`，会自动把 `angle_deg=...` 发给小车。每次放好车、按按钮，脚本收到
`# trial_end` 后提示输入前端/后端角度。

每次试验：

1. 车放回起点，前端对准纸上 0°，后端对准 180°。
2. 按 StampC3 按钮开始。
3. 等车停稳，读前端和后端指向的角度，输入脚本。
4. 备注里记录碰到车、超时、打滑、中心偏移等异常。

### USB 串口备用

WiFi 连不上时用串口脚本（需要插线，上传后关掉 Arduino IDE 串口监视器）：

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\tools\capture_trials.py" `
  --port COM3 --role calibration --angle 180 `
  --surface "A3 test sheet on desk" `
  --out "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\data"
```

## 剔除规则（与 ZiHeng 一致）

- `helper_status` 不是 `complete` → 剔除
- 转动用时超过 5 s → 剔除
- 碰到车、中心偏移异常、没读到角度 → 剔除
- 有效转动用时通常在 1.4–2.3 s

## 分析

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\tools\analyze_rotation.py" `
  --input "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\data\rotation_summary.csv"
```

输出每个方向及合并的 B_new：均值、SD、min/max、95% CI。

## 结果（2026-11-17）

| 组 | n | B_new 均值 | SD | 95% CI |
|---|---:|---:|---:|---|
| 逆时针 +180° | 7 | 81.617 mm | 0.325 mm | 81.317 – 81.918 mm |
| 顺时针 −180° | 5 | 81.288 mm | 0.256 mm | 80.971 – 81.606 mm |
| 合并 | 12 | **81.480 mm** | 0.332 mm | 81.270 – 81.691 mm |

- 两个方向差 0.329 mm，95% CI 重叠；顺时针这 5 组基本没有滑动，和逆时针一致。
- 前 2 组在 `data_aborted_20261117-005153/`，没有计入。
- 旋转只确定 **r/B 比值**：`15.6 / 81.480 = 0.19145`；几何值是 `15.6 / 84.5 = 0.18462`，差 3.7%。
  - 如果 B 保持 84.5，隐含 `r_eff = 16.18 mm`；
  - 如果 r 保持 15.6，则 `B_eff = 81.48 mm`。
  - **必须再做直线 100 mm 标定才能把 r 和 B 分开。**

## 直线标定（当前固件）

当前 `Controller.cpp` 的 `update()` 已切到 `runTranslationTrial`；旋转函数保留但注释。
要切回旋转，把这两行互换即可。

1. 插 USB 上传 `OdometryTests.ino`，然后拔线。
2. 电脑连 `StampC3-hbx`。
3. 跑：

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\tools\capture_translation_wifi.py" `
  --role calibration `
  --surface "A3 test sheet on desk"
```

每次车放起点，按按钮走 100 mm；停稳后用尺子量实际位移，输入脚本。做 5 次以上。

4. 分析：

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\tools\analyze_translation.py" `
  --input "D:\work space\robotics\StampC3projects\work\odometry-calibration-hbx\data\trial_summary.csv"
```

输出 `r_new` 和 `B_eff`。`B_eff` 用旋转标定得到的 `r/B = 15.6 / 81.480 = 0.19145` 换算：
`B_eff = r_new / 0.19145`。如果以后用不同的 `r_used` 重做旋转，改 `--r-over-b`。

## 直线标定结果（2026-11-17）

有效直线试验 9 次（trial 3 没填实测位移，剔除）：

- `r_new = 16.233 mm`，SD 0.144 mm，95% CI **16.123 – 16.344 mm**
- 平均 `dx_est` 102.72 mm，平均实测 106.89 mm
- 结合旋转的 `r/B = 15.6 / 81.480 = 0.19145`：
  `B_eff = 16.233 / 0.19145 = ` **84.79 mm**

结论：

- 卷尺量的 **B = 84.5 mm 很准**；卡尺量的 **r = 15.6 mm 偏低约 0.63 mm（4%）**。
- 这辆车的有效几何取 **r = 16.23 mm，B = 84.8 mm**。
- 与 ZiHeng 的 16.21 / 86.0 比：r 几乎一样，B 小 1.2 mm（1.4%）。
- 组里已确认 Phase 2 用这辆车；双端默认已改为 **16.23 / 84.8**，ZiHeng 的 16.21 / 86.0
  作为 v1 保留在 `docs/odometry-model.md`。

## 解释

- 旋转标定确定的是 **r/B 比值**，所以本次 `B_new` 是“在 r = 15.6 mm 前提下”的有效轮距。
- 如果以后用直线试验把 r 改成 `r_eff`，B 要按比例更新：`B_new2 = B_new × r_eff / 15.6`。
- 2026-11-17 的最终值是 **r = 16.23 mm，B = 84.8 mm**；Phase 2 双端默认已按这组值更新。
