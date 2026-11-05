# 实验笔记与代码说明

## 环境与记录范围

2026-11-05，Group 119，Pololu 3Pi+ 与 M5StampC3。Arduino IDE 2.3.10，已安装 M5Stack ESP32 核心 3.3.10。测试使用 COM3 与 115200 baud，其他电脑需选择实际端口。USB CDC On Boot 采用 Disabled。

两份 sketch 均从课程 StampC3_Template 派生，文件夹名与主 `.ino` 文件名一致。

## 练习 1

`SurfaceSensors01` 用 `getSurfaceSensors()` 获取五路数据，按实体按键后，每个有效控制周期打印五个逗号分隔读数。数组索引沿用 0–4，原记录中也标为 DN1–DN5。五路的物理左右位置需要通过遮挡试验单独确认。

白底与黑底各有 13 行可见截图读数，完整转录见 `data/exercise01/SurfaceSensors01-observation.md`。另有一次从浅到深手动移动的 5,679 行探索记录，其中 elapsed_ms 为主机计时。这次移动没有标定每段灰度、位置或速度，因此只用于观察响应变化。

## 练习 2 的采样路径

`SurfaceSensors02.ino` 在 setup 中初始化串口，调用 `robot.initialise("119")`，发送电机零指令，并打印 CSV 表头。loop 持续调用 `controller.update(robot, server)`。

`Controller_c::update` 使用 10 ms 标称周期，接收串口中的 `W` 或 `G` 作为待采条件，再等待 StampC3 实体按键。启动前检查电机停止命令是否获确认，开始后稳定 1 秒再取样。

`Controller_c::testOffset` 每个采样周期请求一次传感器快照，只有请求成功且时间戳区别于上一个已接受快照时才保存。50 个快照先存入 offsetBatch，随后统一输出 250 行，从而减小串口输出对采样时序的影响。6 秒超时会中止当前批次。只有完整批次完成时试次号才加一。

一个快照的五行共享 sample_num 和 sample_time，sensor_num 为 0–4。sample_time 使用机器人接口的 timestamp_us，单位为 µs。sensor_reading 为接口给出的计时读数，分析按课程笔记本的 discharge-time 单位处理。

```text
test_name,trial_num,sample_num,sample_time,sensor_num,sensor_reading
```

以上只有表头。真实数据全部存放于 `data/exercise02/`。

## 每次采集的操作

1. 把小车放在车轮上，确认目标区域覆盖全部五路，保持电机停止。
2. 串口输入 `W`（白底）或 `G`（灰白底），选择 New Line 并回车。
3. 看到 `# ARMED` 后按一下实体按键，等待自动结束。
4. 保持静止直到 `# DONE`。保存完整的 250 行，按表头核对编号和时间戳。
5. 抬起并重新摆放，再开始下一试次。

程序重启会使内存中的试次计数从零重新开始。新测量应另存为新的文件，并记录该采集会话，避免与旧文件同名。

## 已记录的试次

| 试次 | 条件标签 | 快照数 | 覆盖与控制说明 |
|---|---|---:|---|
| 1–3 | offsetTest_white | 每次 50 | 按同一白底区域独立重摆要求完成，光照/高度的量化记录待补 |
| 4–6 | offsetTest_offwhite | 每次 50 | 用户采样后说明可能仅中间三路覆盖灰白区域，保留为探索数据 |

位置照片、具体颜色值、光照强度、离地高度以及实验前预测均未记录。补充回忆时需注明补记时间。

## 原始记录与转录

练习 2 六批 CSV 从 Arduino Serial Monitor 的可访问文本提取，少数在滚动画面中可见的行人工补录。保存后核对每批 50 个时间戳、每组五路、样本编号连续、时间戳递增和总行数。练习 1 的白黑对照来自截图转录。手动移动记录来自主机串口抓取。

## 统计解释

每路先求各白底试次中位数，再取三次中位数的中位数作为 white_reference_us。批内读数 SD 描述同次摆放的波动，批间中位数 SD 描述这三次摆放的变化。估计中位数的置信区间需要另行处理。灰白底覆盖不确定，因此当前结果保留到探索表中。

## 修改归属与可选 WiFi

继承的硬件通信、IMU、WiFi、里程计和控制器辅助函数来自课程代码。当前测试入口调用的采集路径、W/G 命令、缓冲与 CSV 输出由 Codex 辅助修改。模板中的循迹辅助函数仍保留在文件中，实际测试入口执行的是传感器采集。上传副本里的可选 WiFi 密码替换为示例字符串，USB 采集路径没有调用 server.begin()。

详细来源见[目录首页](../README.md)。
