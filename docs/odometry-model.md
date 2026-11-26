# Phase 2 — odometry geometry

The robot firmware (`StampC3_Template/`) and the Digital Twin (`DigitalTwin/`)
now use the effective wheel radius and wheel separation measured on the team's
current robot (FallingFrost's car) instead of the course's nominal 16.0 mm /
90.0 mm. Both sides keep a switch back to the course defaults.

Version 2, 2026-11-17 (FallingFrost). Version 1 (ZiHengCheng777, 2026-11-16) is
retained below as an equally valid calibration for the previous car. The default
follows the car selected for the Phase 2 experiments; it is not a judgement that
one robot's calibration is better than the other.

## Values

| Parameter | Course default | Current default (FallingFrost) | Previous (ZiHeng) |
|---|---:|---:|---:|
| Wheel radius r | 16.0 mm | **16.23 mm** | 16.21 mm |
| Wheel separation B | 90.0 mm | **84.8 mm** | 86.0 mm |
| Encoder counts per revolution | 358.3 | 358.3 | 358.3 |
| Travel per encoder count | 0.280578 mm | 0.28461 mm | 0.284260 mm |
| Source | course | 9 straight 100 mm + 12 in-place 180° turns, 2026-11-17 | 5 straight + 10 turns, 2026-11-16 |

Conditions: A3 test sheet on a desk, motion helpers `startMoveDistance(100)` and
`startRotateAngle(±π)` (fixed PWM), odometry reset before every trial.
FallingFrost's raw data is in
[`work/odometry-calibration-hbx/`](../work/odometry-calibration-hbx/README.md);
ZiHeng's is in [`ass1-odometry-czh/`](../ass1-odometry-czh/README.md).

## Switches

| Side | File | Switch | Default |
|---|---|---|---|
| Robot | `StampC3_Template/Controller.cpp` | `USE_CALIBRATED_ODOMETRY` | `true` |
| Twin | `DigitalTwin/OdometryCalibration.pde` | `OdometryCalibration_c.USE_CALIBRATED` | `true` |

`false` restores 16.0 / 90.0 mm on that side. Keep both switches the same when
comparing the robot with the twin.

## What changed

**Robot.** `Controller_c::Controller_c()` sets both wheel radii to 16.23 mm and
`wheelSeparationMm` to 84.8 mm. `runLineFollower()` uses only the surface
sensors, so the robot drives exactly as before; what changes is the pose it
reports (`x, y, theta` in the telemetry line sent over WiFi to the twin's live
mode and printed to Serial).

**Twin.**

- `Simulator.pde` builds `Robot_c` with `OdometryCalibration_c.WHEEL_RADIUS_MM`
  and `WHEEL_SEPARATION_MM` (was `16.0, 90.00`) and prints the active geometry
  at startup: `Odometry geometry: calibrated, r = 16.23 mm, B = 84.8 mm`.
- `MotorsModel.pde`: `MotorModel_c.MM_PER_COUNT` now follows
  `OdometryCalibration_c.MM_PER_COUNT` (was the constant 0.280578). The measured
  motor map is in counts per second, so the simulated encoder counts stay equal
  to the measured counts while being converted to wheel travel with the
  calibrated radius.

Effect in the twin: in the two measured motor branches the simulated robot now
turns 7.6% more for the same wheel-count difference (r/B from 0.1778 to 0.1914)
and each count moves a wheel 1.4% further (0.28461 against 0.280578 mm). In the
baseline and deadband branches (PWM mapped straight to mm/ms) it turns 6.1% more
for the same wheel travel (1/B). Version 1 used 16.21 / 86.0 mm and gave 6.0%
and 4.7% respectively.

**Earlier results.** Everything run before 2026-11-16, including the
2026-11-10 motor A/B in `work/motor-ab-hysteresis-2026-11-10/`, used
16.0 / 90.0. Set `OdometryCalibration_c.USE_CALIBRATED = false` to reproduce them.
Version 1 (16.21 / 86.0 mm) was measured for ZiHeng's car and is retained below
for reference; the switch selects course defaults versus the current default,
so reproducing v1 requires editing the constants back.

## Calibration summary — Version 2 (FallingFrost's car)

- **r**: 9 straight 100 mm trials, mean **16.233 mm** (SD 0.144, 95% CI
  16.123–16.344). Mean odometry estimate 102.72 mm against 106.89 mm measured.
  The geometric caliper value (15.6 mm) was 4% low.
- **B**: 12 in-place 180° turns (7 anticlockwise, 5 clockwise) with r_used =
  15.6 mm and B_used = 84.5 mm. B_new = **81.480 mm** (SD 0.332, 95% CI
  81.270–81.691). Anticlockwise 81.617 mm (n = 7); clockwise 81.288 mm (n = 5);
  difference 0.329 mm. The clockwise set was reported as essentially slip-free.
- The rotation fixes the ratio r/B = 15.6 / 81.480 = **0.19145**. Combining it
  with the straight-line r gives B_eff = 16.233 / 0.19145 = **84.79 mm**.
- The geometric tape value (B = 84.5 mm) was close; the caliper r was the
  outlier. The values used in the code are r = 16.23 mm and B = 84.8 mm.
- Raw data and scripts: `work/odometry-calibration-hbx/`.

## Calibration summary — Version 1 (ZiHeng's car)

- **r**: mean of 5 trials 16.21 mm (SD 0.40, 95% CI 15.71–16.71). The interval
  includes 16.0, so the radius change on its own is not significant. The
  odometry's own distance estimate was steady (SD 0.63 mm); most of the scatter
  came from the hand measurement (SD 2.88 mm).
- **B**: anticlockwise 87.4 mm (SD 0.96, n = 5), clockwise 84.6 mm (SD 1.43,
  n = 5), pooled 86.0 mm (95% CI 84.7–87.4, excludes 90).
- With the course defaults the odometry under-reported in-place turns by about
  4% (anticlockwise) to 7% (clockwise). With the calibrated values the error on
  the calibration turns is about ±1.6% (about ±3° per half turn).
- The rotation test fixes the ratio r/B (0.1885). If r is changed later, scale
  B with it.

## Line-following check — Version 1 (ZiHeng's car, 2026-11-26)

- **Closed laps.** After one full anticlockwise lap the robot is back on the same
straight, so its true heading has changed by exactly 360° whatever the track
shape, and the outer (right) wheel has travelled 2πB further than the left:
B_lap = r (n_R − n_L per lap) / N, with no angle to read. Laps are found from the
two straights of the track (the mean of n_R − n_L along each straight) and checked
against Enter marks at START. Two runs, 14 laps: **B_lap = 84.72 mm** (runs 84.72
and 84.73 mm, per-lap SD 0.1–0.2 mm; Enter marks 84.76 mm), with r = 16.21 mm.
- **Why it is smaller than the in-place values.** In-place turns gave 88.9 mm at
90° and 86.3 mm at 180°. A fixed heading loss at each in-place start and stop,
B(θ) = B*(1 + δ/θ), fits both (B* = 83.7 mm, δ = 5.5°) and predicted 85.0 mm
(95% interval 84.4–85.7) for 360° in-place turns before they were run. Ten
alternating 360° turns gave **84.90 mm** (84.74–85.06): inside the prediction and
0.18 mm from the lap value. Fitted to all three sizes: B* = 83.5 mm, δ = 5.9°.
- **Heading error per real lap** for a twin using B = 90 / 88.9 / 86.3 / 84.7 mm:
−21.1° / −16.9° / −6.6° / 0°.
- On this car the B that line following needs is about 1.6 mm below an in-place
180° calibration. Version 2 (84.8 mm) also comes from in-place 180° turns, so a
lap test on FallingFrost's car would give its line-following value
(`ass1-odometry-czh/firmware/LapTest/`, `tools/lap_capture.py`,
`analysis/lap_analysis.py`).
- Data and method: `ass1-odometry-czh/README.md`, `data/lap_test_summary.csv`,
`data/rotation_check_360.csv` and `data/prediction_360.md`.

## Known limitations

- Version 2 values are for FallingFrost's car; do not mix them with Version 1's
  (ZiHeng's car). Both used the same protocol.
- The Version 2 rotation trials were commanded at 180° but the helper geometry
  was set to the geometric 15.6 / 84.5 mm, so the actual turn was about 190°.
  The calibration uses the measured angle, not the command angle.
- The Version 2 B is a pooled value; left/right asymmetry was not resolved.
- The Version 2 r is an effective rolling radius under the trial load; a change
  of tyre, surface or load would require rechecking it.
- Version 1: in the 2026-11-16 pilot the two turn directions disagreed (Welch
  t-test p ≈ 0.009), but anticlockwise and clockwise turns were measured in
  different sessions (afternoon and evening). Repeated with both directions in
  one session on 2026-11-24, they agreed (86.5 vs 86.2 mm, p = 0.34), so no
  direction term is needed.
- B comes from in-place turns with the motion helper, while line following turns
mostly while moving. On ZiHeng's car the B that line following needs is 1.6 mm
smaller than the in-place 180° value (see the line-following check above).
Version 2 was also calibrated with in-place turns of about 180°.
- Version 1 final data (2026-11-23 and 11-24, same car and sheet, five turns per
  direction at each size): the effective B is 86.3 mm for 180° turns (95% CI
  86.0–86.6) but 88.9 mm for 90° turns (87.9–89.9), a difference of 2.6 mm
  (Welch t-test p = 0.0001). It depends on the size of the turn, so no single B
  fits both: 86.3 mm over-predicts 90° turns by about 2.6°, and 88.9 mm
  under-predicts 180° turns by about 5.2°. Data and analysis:
  `ass1-odometry-czh/data/rotation_valid_all.csv` and
  `ass1-odometry-czh/analysis/make_figures.py`. Version 2 was also calibrated
  with in-place turns of about 180°, so the same caution may apply.

## Suggested check

Done for Version 1 on 2026-11-26 (see the line-following check): with B = 86.3 mm
the odometry read 353.4° for each real lap, with 84.7 mm it read 360°. For
Version 2, run the lap test on FallingFrost's car and use
B_lap = r (n_R − n_L per lap) / N with r = 16.23 mm.

## Change log

| Date | Change |
|---|---|
| 2026-11-26 | v1 line-following check: closed laps give B_lap = 84.7 mm (two runs, 14 laps) and in-place 360° turns 84.9 mm, as predicted beforehand; on this car in-place 180° calibration overestimates the line-following B by 1.6 mm |
| 2026-11-24 | v1 final data: effective B is 86.3 mm for 180° turns and 88.9 mm for 90° turns (p = 0.0001); the pilot's direction difference did not replicate (see Known limitations) |
| 2026-11-23 | v1 held-back check: 180° turns agree with B = 86.0 mm, 90° turns suggest an effective B of about 89 mm (see Known limitations) |
| 2026-11-17 | v2: switched the default to FallingFrost's car (r = 16.23 mm, B = 84.8 mm); v1 values retained for reference |
| 2026-11-16 | v1: calibrated r = 16.21 mm and B = 86.0 mm added to robot and twin, with switches (default: calibrated) |
