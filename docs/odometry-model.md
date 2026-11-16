# Phase 2 — odometry geometry

The robot firmware (`StampC3_Template/`) and the Digital Twin (`DigitalTwin/`)
now use the effective wheel radius and wheel separation measured in Phase 1
(`ass1-odometry-czh/`) instead of the course's nominal 16.0 mm / 90.0 mm. Both
sides keep a switch back to the course defaults.

Version 1, 2026-11-16 (ZiHengCheng777).

## Values

| Parameter | Course default | Calibrated (now default) | Source |
|---|---:|---:|---|
| Wheel radius r | 16.0 mm | **16.21 mm** | 5 straight 100 mm trials, 2026-11-16 |
| Wheel separation B | 90.0 mm | **86.0 mm** | 10 in-place 180° turns (5 anticlockwise + 5 clockwise) with r = 16.21, 2026-11-16 |
| Encoder counts per revolution | 358.3 | 358.3 | not recalibrated |
| Travel per encoder count | 0.280578 mm | 0.284260 mm | 2πr / 358.3 |

Conditions: A3 test sheet on a desk, motion helpers `startMoveDistance(100)` and
`startRotateAngle(±π)` (fixed PWM), odometry reset before every trial. Raw data,
exclusions and the capture script are in
[`ass1-odometry-czh/`](../ass1-odometry-czh/README.md).

## Switches

| Side | File | Switch | Default |
|---|---|---|---|
| Robot | `StampC3_Template/Controller.cpp` | `USE_CALIBRATED_ODOMETRY` | `true` |
| Twin | `DigitalTwin/OdometryCalibration.pde` | `OdometryCalibration_c.USE_CALIBRATED` | `true` |

`false` restores 16.0 / 90.0 mm on that side. Keep both switches the same when
comparing the robot with the twin.

## What changed

**Robot.** `Controller_c::Controller_c()` sets both wheel radii to 16.21 mm and
`wheelSeparationMm` to 86.0 mm. `runLineFollower()` uses only the surface
sensors, so the robot drives exactly as before; what changes is the pose it
reports (`x, y, theta` in the telemetry line sent over WiFi to the twin's live
mode and printed to Serial).

**Twin.**

- `Simulator.pde` builds `Robot_c` with `OdometryCalibration_c.WHEEL_RADIUS_MM`
  and `WHEEL_SEPARATION_MM` (was `16.0, 90.00`) and prints the active geometry
  at startup: `Odometry geometry: calibrated, r = 16.21 mm, B = 86.0 mm`.
- `MotorsModel.pde`: `MotorModel_c.MM_PER_COUNT` now follows
  `OdometryCalibration_c.MM_PER_COUNT` (was the constant 0.280578). The measured
  motor map is in counts per second, so the simulated encoder counts stay equal
  to the measured counts while being converted to wheel travel with the
  calibrated radius.

Effect in the twin: in the two measured motor branches the simulated robot now
turns 6.0% more for the same wheel-count difference (r/B from 0.1778 to 0.1885)
and each count moves a wheel 1.3% further. In the baseline and deadband
branches (PWM mapped straight to mm/ms) it turns 4.7% more for the same wheel
travel (1/B).

**Earlier results.** Everything run before these commits, including the
2026-11-10 motor A/B in `work/motor-ab-hysteresis-2026-11-10/`, used
16.0 / 90.0. Set `OdometryCalibration_c.USE_CALIBRATED = false` to reproduce them.

## Calibration summary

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

## Known limitations

- The two turn directions disagree (Welch t-test p ≈ 0.009). Possible causes: a
  left/right asymmetry of the robot, or a constant reading offset of about 3° in
  the hand measurement. The pooled value cancels a constant offset; a single B
  leaves about ±1.6% error per direction.
- Anticlockwise and clockwise turns were measured in different sessions
  (afternoon and evening), so direction and session are confounded.
- B comes from in-place turns with the motion helper. Line following turns
  while moving; whether 86.0 mm holds there has not been tested yet.
- The held-back check (one +90° and one −90° turn) is still to be done.

## Suggested check

Run the real robot for one full lap of the track and compare the change in
`theta` from start to finish with 2π (6.28 rad). With the course defaults the
expected reading is about 5.8–6.0 rad; with the calibrated values it should be
close to 6.28.

## Change log

| Date | Change |
|---|---|
| 2026-11-16 | v1: calibrated r = 16.21 mm and B = 86.0 mm added to robot and twin, with switches (default: calibrated) |
