# Phase 2 — experiment index and conclusions

Handoff for the Assessment 2 writer. This page lists the data, the analysis
and the conclusions; it is not the report text.

Current team defaults: motor `MODEL_MEASURED_HYSTERESIS` (mode 3), odometry
r = 16.23 mm / B = 84.8 mm, sensor `MODEL_MEASURED_FOOTPRINT` (mode 4),
recovery ±35.

The rotation/load measurements were made on **A3 paper**. The remaining
real–twin gap is therefore not a paper-vs-desk surface issue; it is the
forward-differential line-following configuration and the inner-wheel
start/restart behaviour, which the single-wheel/opposite-pair tests do not
cover.

## 1. Data and analysis map

| Experiment | Data / code | Key result |
|---|---|---|
| Phase 1 motors (7 exercises, 3-G/4-G/7-G) | `ass1-motors-hbx/` | Deadband, gain, saturation, nonlinearity, S/τ; low-end start/continue thresholds |
| Odometry v2 (Phase 2 car) | `work/odometry-calibration-hbx/`, `docs/odometry-model.md` | r = 16.23 mm, B = 84.8 mm; r/B = 0.19145 |
| Sensor offset, 3 white placements | `work/sensor-calibration-hbx/data/reflectance_exercise02.csv`, `offset_summary.md` | White refs 760/455.5/645/596/872 µs; within/between SD |
| Sensor saturation, 6 tones + side passes | `work/sensor-calibration-hbx/data/reflectance_exercise03*.csv`, `saturation_combined_summary.md` | Per-channel tone curves; no clean saturation plateau |
| Sensor footprint, exploratory drag | `work/sensor-calibration-hbx/data/reflectance_exercise07_drag.csv`, `drag_peak_summary.md`, `drag_peak_vs_width.png` | DN4 peak z = 0.868 at 14 mm; median F ≈ 15.6 mm; no plateau |
| Sensor model A/B, PWM45 | `work/sensor-calibration-hbx/modeAB/results/`, `summary.md` | Modes 0/2/3 nearly identical; mode 4 tracks better, does not close the real gap |
| Real baseline, 5 × 30 s ±35 | `work/real-baseline/real-trial01..05.csv`, `summary.md` | 3.16 ± 0.09 laps; 93.45 ± 2.66 mm/s; SEARCHING 9.86 ± 0.90 s |
| Following/search split | `work/real-baseline/` + `tools/error_budget.py` | Real following 105.0 mm/s; real SEARCH 9.86 vs 1.7–2.4 s |
| SEARCHING episode anatomy | `work/real-baseline/searching_summary.md`, `searching_*.png` | 26.6 episodes/run, mean 0.37 s; left wheel average +0.9 mm/s; sim 0.019 s and −88.6 mm/s |
| Error analysis | `docs/error-analysis.md` | Ranking of model and measurement errors |

## 2. Core numerical comparison (PWM45, 30 s)

| Metric | Real ±35 (n=5) | Sim mode 3 | Sim mode 4 |
|---|---:|---:|---:|
| Total laps | 3.16 ± 0.09 | 4.28 ± 0.01 | 4.17 ± 0.04 |
| Total path speed (mm/s) | 93.45 ± 2.66 | 126.61 ± 0.19 | 123.51 ± 1.05 |
| FOLLOWING time / speed | 20.14 s / 105.0 mm/s | 28.28 s / 129.9 | 27.58 s / 126.8 |
| SEARCHING time | 9.86 ± 0.90 s | 1.72 s | 2.42 s |
| Following lateral p95 | 22.1 mm* | 9.0 mm | 5.7 mm |
| Real SEARCH episodes | 26.6/run, mean 0.37 s | 88.6/run, mean 0.019 s | 150/run, mean 0.016 s |
| Real SEARCH left/right wheel | +0.9 / +117.6 mm/s | −88.6 / +94.9 | −88.6 / +94.9 |

\* Real lateral p95 is from wheel odometry, not an independent pose; use it as
a comparative proxy.

## 3. Conclusions to carry into the report

1. **The twin is structurally right, not quantitatively predictive.** It runs
   the same controller/track and follows the line, but it covers 4.2–4.3 laps
   against 3.16, and spends 1.7–2.4 s in SEARCHING against 9.86 s. The real
   run-to-run SD is 0.09 lap, so this is a systematic model gap, not noise.
2. **The dominant missing behaviour is in the forward-differential low end.**
   The real inner (left) wheel stops during turns: left-forward start
   threshold is 45 PWM and the controller base is 45; once the inner wheel
   stops, it needs 45 again, while the controller keeps it below 45. The
   robot pivots stepwise on the right wheel. In SEARCH, the real left wheel
   averages +0.9 mm/s against the simulated −88.6 mm/s; the real episodes last
   0.37 s against 0.019 s.
3. **This is not a surface or steady-state-gain problem.** The rotation tests
   were on A3 paper; 3-G/continued-motion are single-wheel and 4-G is an
   opposite-pair rotation, so the both-wheels-forward differential load is
   not covered. The sensor white offsets/noise (modes 0/2/3) have little
   effect on the task metrics.
4. **The 15.6 mm sensor footprint is a real model improvement but not the
   lever.** Mode 4 lowers the simulated following p95 from 9.0 to 5.7 mm,
   while the real p95 is 22.1 mm (odometry proxy). It moves the lateral metric
   away from the real value and only slightly changes the lap/search gap. The
   sensor channel positions/scale (45 mm, ±14°) remain nominal and should be
   treated as a limitation.
5. **Measurement caveats:** real pose and lateral error are odometry-based;
   real telemetry is 50 ms vs 10 ms simulation; episode counts are not
   directly comparable; battery, print scale, sensor height and lighting were
   not logged continuously; only five real runs and five seeds.

## 4. Next experiments (not done)

- Measure the low-end motor map in the **forward-differential** configuration
  (both wheels forward, one near 40–45 PWM) and update the mode 3 table.
- Or change the controller so the inner wheel can restart (minimum restart
  PWM/short boost) and improve the search logic; do not simply raise recovery
  PWM.
- Check the real sensor channel positions/scale with a controlled line-offset
  test.
- The controlled Exercise 07 strip scan and the motor transient S/τ are still
  outside the model.

## 5. What is deliberately not done

- The Assessment 2 report text, figures and reference list are left to the
  report writer.
- No real-robot data were fabricated; all raw CSVs are in the paths above.
- The ±35 recovery remains the team default.
