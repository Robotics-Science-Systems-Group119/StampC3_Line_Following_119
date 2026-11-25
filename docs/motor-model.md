# Phase 2 — motor model

![One lap with the measured hysteresis model](phase2-one-lap.png)

The simulated robot after 8 s of Sandbox time with `MODEL_MEASURED_HYSTERESIS`
(the default). The cyan line is the simulated path; the right-hand panel is the
telemetry view. The map is the repository A3 track (`DigitalTwin/data/surface.png`,
420 x 297 px, SHA-256 `AECABC...`).

## Model branches

`DigitalTwin/MotorsModel.pde` exposes four branches, selected by
`MODEL_MODE` at line 29:

| Constant | Branch | Purpose |
|---|---|---|
| `MODEL_BASELINE` (0) | original `map(pwm,-200,200,-0.25,0.25)` | course baseline |
| `MODEL_DEADBAND` (1) | baseline map + 3-G start thresholds | isolates the deadband effect |
| `MODEL_MEASURED_STATIC` (2) | measured loaded steady-state map + start thresholds | calibrated static twin |
| `MODEL_MEASURED_HYSTERESIS` (3) | measured map + start/continue thresholds | **default** |

The default startup log prints `MotorsModel mode: measured_hysteresis`.

## Thresholds

Starts from rest, 3-G (loaded, single wheel, A3 paper, n = 5):

| Wheel/direction | Start PWM |
|---|---:|
| left / forward | 45 |
| left / reverse | 35 |
| right / forward | 45 |
| right / reverse | 45 |

Continued motion, 2026-11-10 (already rolling at PWM 60, then stepped down;
20 samples at 50 ms; n = 5):

| Wheel/direction | Continued PWM |
|---|---:|
| left / forward | 25 |
| left / reverse | 25 |
| right / forward | 30 (25 was only 3/5) |
| right / reverse | 25 |

At PWM 20 every combination was TWITCH. The theta_speed sensitivity table is
identical for 20, 50 and 100 counts/s. The 10-20 PWM gap between start and
continued thresholds is the static-vs-kinetic friction effect the course asks
to keep separate.

## A/B results (30 s, new A3 track)

| Model | Laps | Zero L / R | Lat mean | Lat p95 | >9.5 mm | Final pose |
|---|---:|---:|---:|---:|---:|---|
| 0 baseline | 1.71 | 0 / 0 | 2.62 mm | 7.37 mm | 3.6 % | 120.8, 101.3, 9.43 |
| 2 measured static | 3.44 | 1412 / 418 | 5.96 mm | 12.29 mm | 16.9 % | 270.2, 57.2, 21.10 |
| 3 measured hysteresis | **4.18** | **0 / 0** | 4.32 mm | **8.70 mm** | **3.2 %** | 281.1, -43.5, 26.24 |

"Zero" counts 10 ms model steps with one wheel at exactly zero speed. "Lat" is
the distance from the simulated body centre to the SVG centreline (1 mm
samples, steady window t >= 1 s; body centre, not the 45 mm-ahead sensor).

Mode 3 removes the artificial stalls and recovers the baseline's tracking
margin. Its mean lateral error is larger than the baseline because it travels
2.4x as far in the same 30 s with the original `LINE_FOLLOW_GAIN = 0.01`; its
p95 and >9.5 mm fraction are already at the baseline level.

## Continued-motion test

`work/continued-motion/` contains the firmware copy (ignored: it holds the
WiFi password), the capture, the analysis and the results. Raw data:
`work/continued-motion/results/motor_continued_motion.csv` (2,940 rows =
140 trials x 21 rows). All 140 spin rows were above 100 counts/s.

| Hold PWM | left/fwd | left/rev | right/fwd | right/rev |
|---:|---:|---:|---:|---:|
| 20 | 0/5 | 0/5 | 0/5 | 0/5 |
| 25 | 5/5 | 5/5 | 3/5 | 5/5 |
| 30 | 5/5 | 5/5 | 5/5 | 5/5 |
| 35-50 | 5/5 | 5/5 | 5/5 | 5/5 |

## Display fixes

- `Simulator.drawSurfaceViewportCache()` flips the cached map about its centre.
  Without it the Processing window displayed the source PNG upside down; the
  sensor sampling was always correct.
- The initial view is centred on the surface image, shifted 50 mm left to clear
  the telemetry panel (`initialViewOffsetX`).
- `pixelDensity(1)` keeps the 1 px = 1 mm map on-screen; Processing 4.5.7
  otherwise used a 2x backing canvas and pushed the map outside the window.
- The simulated path is drawn in cyan, the live ghost path in orange. `P`
  toggles the paths, `C` clears them, `G` toggles telemetry (default on).

## Caveats

- The Phase 2 firmware calls `robot.initialise("119")` so the real robot's
  per-student middleware matches the measurements used here. Calling
  `robot.initialise()` without a name gives the bare course baseline, which is a
  different plant; do not compare that configuration with this model.
- The default odometry geometry changed on 2026-11-17 to FallingFrost's car
  (16.23 / 84.8 mm). The archived 30 s A/B numbers in this folder used the course
  16.0 / 90.0 mm; set `OdometryCalibration_c.USE_CALIBRATED = false` to reproduce
  them. See `docs/odometry-model.md`.
- The 25-35 table rows are single-wheel, A3 paper, continued-motion data;
  40-200 are the double-wheel opposite-pair 4-G sweep on A3 paper. They agree
  within a few percent at 40 but are not the same load case.
- Straight-line forward-differential line following (both wheels forward, one
  near 40-45 PWM) is not covered by the rotation tests; the inner-wheel
  start/restart in that configuration remains unmodelled.
- The model is steady-state; the measured S/tau transient is not included.
- The real right-forward PWM 25 continued in 3/5 trials; the deterministic model
  uses the 5/5 threshold 30.

## Reproduce

- Build: `Processing.exe cli --sketch=DigitalTwin --output=<temp> --force --build`
- A/B: `work/motor-ab-hysteresis-2026-11-10/` (`summary.md`,
  `analyze_ab_hyst.py`, three 30 s CSVs). Capture copies were made with
  `ass1-reflectance-aliiiaowo/simulation/prepare_capture.py`; set `MODEL_MODE`
  in the copy and run `Processing.exe cli --sketch=... --run`.
- Continued-motion: `work/continued-motion/README.md` has the protocol, capture
  command and analysis command.
