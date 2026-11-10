# Motor-model A/B, 30 s DigitalTwin runs (2026-11-09)

Scratch record; not a team baseline. Track is the repository A3 map
(`DigitalTwin/data/surface.png`, SHA-256 `AECABC267EC6D865C1569650AA34821C40F9D4CC4A9A4B79FA373EDB7AF70F8A`,
420 x 297 px). Each run is one deterministic 30 s simulation, 3,000 steps at 10 ms.

| Run | `MODEL_MODE` | Final pose (mm, rad) | Path | Laps | FOLLOWING | SEARCHING | One-wheel zero steps |
|---|---|---|---:|---:|---:|---:|---|
| 0 | `MODEL_BASELINE` | 120.82, 101.26, 9.427 | 1515 mm | 1.71 | 26.95 s | 3.05 s | L 0 / R 0 |
| 1 | `MODEL_DEADBAND` | 285.89, -29.06, 7.534 | 1260 mm | 1.42 | 28.94 s | 1.06 s | L 1404 / R 382 |
| 2 | `MODEL_MEASURED_STATIC` | 262.90, 65.18, 21.245 | 3060 mm | 3.44 | 28.95 s | 1.05 s | L 1428 / R 412 |

Lap count uses an approximate centreline perimeter of 888.4 mm from `line_track_A3.svg`.

## What the A/B shows

1. **Mode 0 reproduces the archived baseline exactly.** Final pose
   `120.81831, 101.26129, 9.427425` and mode counts `2695/305/0` match
   `ass1-reflectance-aliiiaowo/simulation/baseline-summary.json`. The new track and
   the capture harness are therefore aligned with the team baseline.
2. **Mode 2 is the only run at the measured loaded speed scale.** It covers 3.44 laps
   in 30 s (mean path speed 102 mm/s); mode 0 and mode 1 cover 1.71 and 1.42 laps
   (50.5 and 42.0 mm/s). At PWM 45, mode 2 starts at 134.5 / 130.5 mm/s, matching the
   3-G measured 135.2 / 132.4 mm/s.
3. **Deadband alone does not improve the trajectory.** Mode 1 keeps the original
   linear gain (56.25 mm/s at PWM 45) and adds the measured start thresholds. It
   travels less far than the baseline because one wheel stops often. This isolates
   the start-threshold effect but is not a better twin on its own; the gain/static
   map is the first-order correction.
4. **The single start threshold is the main modelling flaw exposed here.** In modes
   1 and 2 the left wheel is at zero speed for about 1,400 of 3,000 steps because the
   line-follower command `45 +/- turn` often falls below 45. The 3-G data are
   *starts from rest* (PWM 40: 4/5, 3/5, 3/5 successful starts), not a
   *continued-motion* threshold. Once a wheel is rolling, static friction no longer
   applies and it can continue below 45. Using the start threshold every 10 ms
   therefore over-predicts stalls. A separate continued-motion measurement is the
   next experiment required before this deadband model can be claimed as calibrated.
5. All three runs stay on the line and none reaches `STOPPED`; the difference is
   speed, lap count and the frequency of one-wheel stalls, not an immediate tracking
   failure. `SEARCHING` time is a controller-state diagnostic, not a measured
   tracking error; the episode count is dominated by 10 ms sensor flicker.

## Caveats

- Loaded parameters were measured on a **desk**, not the A3 paper track.
- 4-G was a **double-wheel opposite-pair** (in-place rotation), not straight-line
  line following; the right-wheel 8 % difference is configuration-dependent.
- The model is **steady-state only**; the measured S/tau transient is not represented.
- The sensor model is still ideal (400 white / 2000 black) while the real sensor
  reports microseconds; the controller gain is not equivalent between the two.
- Mode 0/1/2 are deterministic; the real right-forward PWM 35 start is 2/5, not 0/5.

## Lateral offset from the centreline (approx.)

Distance from the simulated body centre to the `line_track_A3.svg` centreline
(1 mm samples; body centre, not the 45 mm-ahead sensor). Steady window t >= 1 s.

| Run | mean | median | p95 | max | time > 9.5 mm |
|---|---:|---:|---:|---:|---:|
| 0 baseline | 2.62 mm | 1.41 mm | 7.37 mm | 15.93 mm | 3.6 % |
| 1 deadband only | 5.79 mm | 6.15 mm | 12.41 mm | 16.30 mm | 23.3 % |
| 2 measured static | 6.01 mm | 6.87 mm | 12.30 mm | 16.19 mm | 13.7 % |

Modes 1 and 2 are about 2.2x the baseline mean and spend much more time beyond
half the 19 mm line width. The hard start threshold at PWM 45 stops one wheel
whenever the controller command dips below 45; mode 2 also runs ~2x faster with
the same controller gain and sensor scale. None of the runs goes fully outside
the 19 mm line (max ~16 mm), but the tracking margin is clearly reduced.

## Display fixes verified (2026-11-09)

- `Simulator.drawSurfaceViewportCache()` now flips the cached map about its centre. The previous code displayed the PNG upside down in the Processing window. `SurfaceSensorModel.sample()` was already in the correct orientation, so the CSV and A/B numbers above were not affected.
- `Simulator` now retains and draws the simulated path (blue) and the live ghost path (orange); `P` toggles the path, `C` clears it.
- `DigitalTwin.settings()` sets `pixelDensity(1)`; without it Processing 4.5.7 used a 2x backing canvas on this display, which pushed most of the 420 x 297 map outside the window.
- Verification frame `trail-0600.png` shows the upright map and the blue simulated path after 600 frames.

## Reproduce

```powershell
python ass1-reflectance-aliiiaowo/simulation/prepare_capture.py . work/motor-ab-run
# set MODEL_MODE in work/motor-ab-run/CaptureBaseline/MotorsModel.pde
# add exit(); after noLoop(); in BaselineCapture.pde for unattended runs
& "C:\Users\hbx\AppData\Local\Programs\Processing\Processing.exe" cli `
  --sketch="work/motor-ab-run/CaptureBaseline" --run
```
`analyze_ab.py` and `plot_ab.py` in this folder consume the three CSVs.
