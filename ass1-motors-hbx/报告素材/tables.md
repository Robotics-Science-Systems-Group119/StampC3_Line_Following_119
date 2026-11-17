# 报告用表（由 工具\make_report_figures.py 生成）

> **2026-11-17 单位备注**：下表以 counts/s 为主；当时 mm/s 换算用 `1 count = 0.280578 mm`
> （r = 16.0 mm）。Phase 2 标定得到的有效半径是 **r = 16.23 mm**，所以任何 mm/s 数值乘
> **1.0144（+1.44%）**。counts/s、PWM、s、cps² 都不受影响；结论不需要改。

## Table 1 — Unloaded vs loaded, left wheel forward

| Quantity | Unloaded | Loaded | Change |
| --- | ---: | ---: | ---: |
| Deadband (start threshold) | (30, 40] | 35–45 (per combination) | higher |
| Gain G, PWM 60–170 (counts/s per PWM) | 14.07 | 13.93 | -1.0% |
| Intercept c (counts/s) | -96.7 | -127.2 | -30.6 |
| Saturation knee | 170→180 | 170→180 | unchanged |
| Plateau speed (counts/s) | 2312 | 2249 | -2.7% |
| Speed at PWM 60 (counts/s) | 750 | 703 | -6.3% |
| Slew limit S (counts/s²) | 4636 | 3690 | −20% |
| Time constant τ (s) | 0.1332 | 0.1429 | +7% |

## Table 2 — Loaded start success (trials with sustained motion, n = 5)

| PWM | left fwd | left rev | right fwd | right rev |
| ---: | ---: | ---: | ---: | ---: |
| 30 | 0/5 | 2/5 | 2/5 | 0/5 |
| 35 | 1/5 | 5/5 | 2/5 | 0/5 |
| 40 | 4/5 | 5/5 | 3/5 | 3/5 |
| 45 | 5/5 | 5/5 | 5/5 | 5/5 |
| 50 | 5/5 | 5/5 | 5/5 | 5/5 |

## Table 3 — Loaded steady curve, left wheel forward

| PWM | Unloaded (counts/s) | Loaded (counts/s) | Change |
| ---: | ---: | ---: | ---: |
| 40 | — | 403 | — |
| 50 | — | 556 | — |
| 60 | 750 | 703 | -6.3% |
| 70 | 889 | 847 | -4.7% |
| 80 | 1029 | 988 | -4.0% |
| 90 | 1168 | 1128 | -3.4% |
| 100 | 1308 | 1269 | -3.0% |
| 110 | 1449 | 1409 | -2.7% |
| 120 | 1590 | 1548 | -2.6% |
| 130 | 1731 | 1687 | -2.5% |
| 140 | 1868 | 1824 | -2.4% |
| 150 | 2016 | 1961 | -2.7% |
| 160 | 2158 | 2100 | -2.7% |
| 170 | 2299 | 2236 | -2.7% |
| 180 | 2310 | 2249 | -2.7% |
| 190 | 2313 | 2249 | -2.8% |
| 200 | 2312 | 2248 | -2.8% |

## Table 4 — Loaded step response (rise fitted, fall held back)

| Wheel/direction | S rise (counts/s²) | τ rise (s) | S fall (counts/s²) | τ fall (s) |
| --- | ---: | ---: | ---: | ---: |
| left / forward | 3690 | 0.1429 | 3636 | 0.1466 |
| left / reverse | 3984 | 0.1529 | 3546 | 0.1367 |
| right / forward | 4972 | 0.1036 | 5263 | 0.0959 |
| right / reverse | 4975 | 0.1003 | 5385 | 0.0939 |

## Table 5 — Data quality

| Dataset | Rows | Sampling | Dropped |
| --- | ---: | ---: | ---: |
| Unloaded steady (exercise 4) | 1500 | 50 ms | — |
| Loaded steady (4-G) | 6800 | 50 ms | 2 samples > 55 ms |
| Loaded deadband (3-G) | 4800 | 50 ms | 0 ticks |
| Unloaded step (exercise 7) | 3400 | 10 ms | 1 sample > 12 ms |
| Loaded step (7-G) | 6800 | 10 ms | 0 samples > 12 ms |
