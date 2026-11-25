# Sensor-mode A/B at PWM45 (2026-11-25)

30 s simulations on the A3 track, current motor mode 3 and geometry
r = 16.23 / B = 84.8 mm, same controller constants as the real runs.
Mode 0 is deterministic (one run); modes 2, 3 and 4 use five noise seeds.
Mode 4 is the new `MODEL_MEASURED_FOOTPRINT` (FallingFrost white/noise +
15.6 mm disc). Mode 1 was skipped: it sits between 0 and 2 and adds no
information for this comparison.

## Simulation (mean ± SD across seeds)

| mode | n | laps | path speed mm/s | lateral mean mm | lateral p95 mm | SEARCHING s | zero L/R |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 ideal | 1 | 4.28 | 126.65 | 4.53 | 9.14 | 1.71 | 0/0 |
| 2 white+noise | 5 | 4.29 ± 0.00 | 126.92 ± 0.05 | 4.58 ± 0.00 | 9.42 ± 0.04 | 1.62 ± 0.01 | 2/0 |
| 3 hierarchical point | 5 | 4.28 ± 0.01 | 126.61 ± 0.19 | 4.51 ± 0.05 | 9.11 ± 0.19 | 1.72 ± 0.06 | 0/1 |
| 4 measured footprint | 5 | **4.17 ± 0.04** | **123.51 ± 1.05** | **2.18 ± 0.09** | **6.25 ± 0.21** | **2.42 ± 0.23** | 0/2 |

Mode 3 reproduces the 36-run PWM45 row (126.6 mm/s, p95 9.10 mm,
SEARCHING 1.72 s), so the original sensor evidence is intact.

## Real baseline (5 × 30 s, PWM45)

| laps | path speed mm/s | lateral mean mm | lateral p95 mm | SEARCHING s |
|---:|---:|---:|---:|---:|
| 3.16 ± 0.09 | 93.45 ± 2.66 | 8.67 ± 0.56 | 21.83 ± 1.70 | 9.86 ± 0.90 |

The real lateral values come from wheel odometry, not an independent pose;
they are a comparative proxy. The SEARCHING time is inferred from the
centre sensor below threshold and matches the controller's -35/+35 command.

## Gap to the real mean

| mode | \|Δlaps\| | \|Δpath speed\| | \|Δlat mean\| | \|Δlat p95\| | \|ΔSEARCHING\| |
|---|---:|---:|---:|---:|---:|
| 0 | 1.12 | 33.20 | 4.14 | 12.69 | 8.15 |
| 2 | 1.13 | 33.47 | 4.09 | 12.41 | 8.24 |
| 3 | 1.12 | 33.16 | 4.16 | 12.72 | 8.14 |
| 4 | **1.01** | **30.06** | 6.49 | 15.58 | **7.44** |

## Conclusion

**The new sensor model does not close the main gap.** Mode 4 slightly reduces
the lap-count and path-speed gap and adds 0.7 s of SEARCHING, but its lateral
error moves further from the real robot: the simulated robot tracks *better*
(p95 6.25 mm) while the real robot is much less stable (p95 21.8 mm). Modes
0/2/3 are nearly identical, so the point-sensor white-offset/noise changes
alone have little effect on the task metrics. Mode 1 is therefore redundant.

The dominant remaining difference is the real robot's **extra 7.4 s of line
search** (9.86 s against 2.42 s). At the simulated 126 mm/s, 7.4 s corresponds
to about 1.0 lap, which explains almost all of the lap-count and path-speed
gap: real 3.16 + ~1.05 ≈ 4.21, close to the simulated 4.17. The sensor model
does not reproduce this because the real failure is in the **left-reverse
recovery at -35** (measured -9…-19 mm/s against the model's -88.6 mm/s), not in
the sensor response.

Practical implication for the report: the measured sensor footprint changes
the twin's tracking and is worth reporting as a model assumption, but the
evidence points to the **low-end/recovery motor behaviour on paper** as the
more important missing model. The next controlled change is recovery PWM
(±45 or ±55 on both sides) or a paper-load low-end motor map, followed by the
same real/twin comparison.

## Files

- Raw simulation CSVs: `modeAB/results/sensor{0,2,3,4}-pwm45-seed*.csv`
- Analysis: `tools/analyze_mode_ab.py`
