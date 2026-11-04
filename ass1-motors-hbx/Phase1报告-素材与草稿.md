# Phase 1 技术报告 —— 素材与草稿

**截止**：2026-12-03 星期四 13:00（与 Phase 2 同一时间）。
**篇幅**：**1 页 A4 上限**（超页会被截，别赌）。
**必须同时交三样，缺一即 0 分**：

| 必交项 | 本项目的对应物 |
|---|---|
| 技术报告 | 本文档 Part B 的定稿 |
| 你**独立开发**的测量代码 | `DemonstrationTest\`（`Controller.cpp/.h` 里的 7 个例程 + `testLoadedSweep` / `testLoadedStep`） |
| 你**独立采集**的原始数据 | `数据\` 下的 CSV（至少 `motor_exercise0*.csv`、`motor_loaded_sweep_ground.csv`、`motor_loaded_step_responses.csv`） |

**结构是硬性 5 节**：Intro / Implementation / Method / Results / Conclusions。
评分点除了内容，还明确看三件事：① 挂在小组项目（Line Following）下；② 测量覆盖**不同工况**；③ **局限 + 一个可检验的适用性检查**。

---

## Part A：这份报告要论证什么（一句话）

> **Line-following 的数字孪生里，最该建的是「PWM → 轮速」这条传动链；它必须包含死区、饱和和动态，
> 否则孪生会做出真机做不到的动作——而真机做不到的那个动作，恰好就是循迹的恢复程序。**

这条论证的三根支柱，全部有数据：

1. **死区**：循迹的恢复命令 `±35` 在负载下约六成起不来 → 仿真里永远成功的动作，真机经常失败。
2. **增益/饱和**：负载下 G 只降 1%、拐点不动、平台降 2.7%；**但低端损失 6.3%**。
3. **动态**：负载下 S 降 20%、τ 升 7%，右轮比左轮快 35% → 用空载参数，孪生的响应会更快。

---

## Part B：英文草稿（约 610 词，含表约 1 页）

> 直接改数字和句子即可；保留 5 个标题，评分按这 5 节找东西。

### 1. Introduction

Our group project is line following: a Pololu 3Pi+ robot, driven by an M5Stack StampC3, follows a
printed track, and a Processing digital twin reproduces the run from telemetry so that controllers can
be developed and compared in simulation before they are committed to the real robot. The part of the
system that most needs to be modelled is the drivetrain — the map from commanded PWM to each wheel's
speed. The controller only ever outputs PWM; every difference between a simulated and a real path
downstream of that map is a difference in wheel speed, and in a differential-drive robot a wheel-speed
error is directly a heading error.

### 2. Implementation

Four properties of that map have to be defined, each with at least one parameter: the **deadband** (the
smallest command producing sustained motion), the **gain** (dω/du in the linear region), the
**saturation** knee (beyond which extra command gives no extra speed), and the **transient** (a slew
limit S and a time constant τ). The twin's MotorsModel currently assumes one linear PWM-to-speed map
with none of these. Measurement routines were implemented on the StampC3 itself (submitted firmware),
and every property was measured twice — with the wheels free, and with the robot resting on its own
wheels, which is how it actually drives.

### 3. Method

The same protocols were used in both conditions, so the only intended difference is load.

- *Deadband*: PWM ladder 0–60 in steps of 5, five repeats, every trial started from a verified stop;
  the loaded version walked all four wheel/direction combinations.
- *Steady curve*: ladder 40–200 in steps of 10, five repeats, each trial 1.0 s cooling (motors off),
  0.6 s settling (not recorded) and 1.0 s measured at 50 ms. Loaded runs drive the two wheels in
  opposite directions, so the chassis turns about its own centre instead of driving away; both wheels
  are recorded.
- *Transient*: a ±60 → ±140 step, sampled at 10 ms; five rising trials were used for fitting and five
  falling trials held back. The loaded version drives the pair and records both wheels.

This is a controlled contrast: identical ladders, windows and sampling, with load as the only variable.
Uncertainty is the spread across five independent repeats. Model predictions are tested only on commands
and transitions that were never used in the fit.

### 4. Results

| Quantity | Unloaded | Loaded | Change |
|---|---:|---:|---:|
| Deadband (start threshold) | (30, 40] | 35–45 (per combination) | higher |
| Gain G, PWM 60–170 | 14.07 cps/PWM | 13.93 | −1% |
| Intercept c | −96.7 cps | −127.2 | −30.6 |
| Saturation knee | 170→180 | 170→180 | unchanged |
| Plateau speed | 2312 cps | 2249 | −2.7% |
| Speed at PWM 60 | 750 cps | 703 | −6.3% |
| Slew limit S | 4636 cps² | 3690 | −20% |
| Time constant τ | 0.133 s | 0.143 | +7% |

Loaded, no combination started reliably below PWM 40, and at 45 all four start 5/5. The line follower
commands 45, but recovers at ±35 — the loaded robot failed that recovery in about 60% of trials. Held-out
commands (PWM 100 and 160) were predicted within one standard deviation. In the loaded protocol the right
wheel plateaued 8% below the left and saturated one step earlier, and its transient was roughly 30%
faster (τ ≈ 0.10 s against 0.14–0.15 s). The slew-limit model was the best of the three candidates on the held-back
falling steps in all four wheel/direction cells.

### 5. Conclusions

The twin must model deadband and saturation, not merely gain: unloaded data overestimates wheel speed by
3–6% and the drivetrain's slew capability by 20%. The most consequential result is the recovery command. At ±35 the real
robot usually cannot start, while the simulation performs the manoeuvre perfectly — exactly the
differential-drive failure in which one wheel does not respond while the controller assumes it does.
An applicability check follows directly: repeat the line-loss recovery on the real robot ten times at
±35 and count successes; the twin should be required to predict that number, and the test should be
repeated on the paper track rather than the desk.

Limitations: loaded data were taken on a desk, not the paper track; turning in place is not straight-line
driving; above PWM 170 the chassis translates (13–35 mm/s), so the plateau is measured under a mixed
condition; and with no current or voltage sensing, battery sag cannot be separated from motor saturation.

---

## Part C：砍到 1 页时的删减顺序

1. 先删 Results 里「右轮」那句和 τ 的数字，只留 S。→ 省 2 行
2. 再删 Method 里 deadband 的细节，改成一句 “a 0–60 ladder in steps of 5, five repeats”。→ 省 1 行
3. 最后压缩 Implementation 的四点，压成一句列表。→ 省 2 行

**绝对不能删的三样**（直接对应评分档）：
- Method 里「controlled contrast：同样阶梯、同样窗口、同样采样，唯一变量是负载」
- Results 里「留出命令/留出下降段」的检验
- Conclusions 里「±35 恢复失败」+ 可检验的适用性检查 + 局限

---

## Part D：评分点对照（写完自查）

| 评分要求 | 本报告哪里体现 |
|---|---|
| 挂在小组项目主题下 | Intro 第一句 = Line Following + Processing twin |
| 不同工况 | 空载 vs 负载，全篇对照 |
| 解释「观测到的变化如何决定某个模型参数/假设」 | Implementation 的四参数 ↔ Results 的每行 |
| 判断效应能否与不确定度区分 | 五遍重复的 SD；留出点误差 < 1 SD；S −20% 远超噪声 |
| 为预期用途论证建模选择 | Conclusions 第一段：PWM→轮速是循迹的因果上游 |
| 一个可检验的适用性检查 | Conclusions：±35 恢复成功率 10 次实验 |
| 局限 | 桌面非纸面 / 自转非直行 / 170+ 平移 / 无电流测量 |

---

## Part E：可引用的原始数据与图表建议

| 想放什么 | 数据文件 |
|---|---|
| 空载 vs 负载的 PWM–速度曲线 + 拐点 | `数据\motor_exercise04_saturation.csv` + `motor_loaded_sweep_ground.csv` |
| 四组合的起转率表（PWM 30/35/40/45） | `数据\motor_exercise03_ground_all.csv` |
| 阶跃响应上升/下降曲线 | `数据\motor_exercise07_step_responses.csv` + `motor_loaded_step_responses.csv` |

**已生成（`报告素材\`，重跑 `工具\make_report_figures.py` 即可更新）**

| 文件 | 内容 | 什么时候用 |
|---|---|---|
| `fig1_steady_curve.png` | 空载 vs 负载的 PWM–速度曲线 + 拐点 + 45/±35 两条命令线 | **首选**，一页只放这一张 |
| `fig2_deadband_starts.png` | 四个轮向组合的起转成功数（PWM 30–50） | 想强调恢复命令失败时 |
| `fig3_step_response.png` | 左轮正转阶跃：空载 vs 负载 | 报告重点放在动态时 |
| `fig4_per_wheel.png` | 负载下四个轮向组合的稳态曲线 | 支撑「左右轮差 8%」那句 |
| `tables.md` | 5 张表：汇总 / 死区 / 逐档 / 阶跃 / 数据质量 | 直接贴进 Word |

1 页只放**一张图或一张表**。建议放 `fig1`（信息密度最高，一条线就把死区、增益、饱和和负载差全讲完），
再把汇总表压成两三行正文；或者放汇总表、只用一句话提 fig1。

> 图的画法参考：横轴 PWM 40–200，纵轴 counts/s，两条线（空载/负载），
> 在 170→180 处标出拐点；标注 `BASE_PWM 45` 和 `±35` 两条竖线——恢复命令正好落在死区里，是整页最有力的一张图。
