# Motor-model A/B with continued-motion hysteresis (2026-11-10)

30 s DigitalTwin runs on the repository A3 track
(`DigitalTwin/data/surface.png`, SHA-256 `AECABC...`, 420 x 297 px).
Each run is one deterministic 3,000-step simulation at 10 ms.

![One lap with mode 3](one-lap-mode3.png)

| Model | Laps | FOLLOWING | SEARCHING | Zero L | Zero R | Lat mean | Lat p95 | Lat max | >9.5 mm | Final pose |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 baseline | 1.71 | 26.95 s | 3.05 s | 0 | 0 | 2.62 mm | 7.37 mm | 15.93 mm | 3.6 % | 120.8, 101.3, 9.43 |
| 2 measured static | 3.44 | 28.84 s | 1.16 s | **1412** | **418** | 5.96 mm | 12.29 mm | 16.23 mm | 16.9 % | 270.2, 57.2, 21.10 |
| 3 measured hysteresis | **4.18** | 28.02 s | 1.98 s | **0** | **0** | 4.32 mm | **8.70 mm** | 15.48 mm | **3.2 %** | 281.1, -43.5, 26.24 |

Lateral error is the distance from the body centre to the `line_track_A3.svg`
centreline (1 mm samples, steady window t >= 1 s). It uses the body centre,
not the 45 mm-ahead sensor, so it is a comparative proxy.

## What changed

Mode 3 adds hysteresis to the measured static map:

- stationary wheel: start threshold 45 / 35 / 45 / 45 (3-G);
- rolling wheel: continued threshold 25 / 25 / 30 / 25 (2026-11-10 test).

The 25-35 rows of the steady table now use the continued-motion late-window
speeds; 40-200 remain the 4-G loaded sweep.

## Findings

1. **The artificial stalls are gone.** Zero-speed steps fall from
   1,412 / 418 (mode 2) to 0 / 0 (mode 3). The hard start threshold applied
   every 10 ms was indeed the cause of the A/B's 1,400 false stops.
2. **The tracking margin recovers.** Lateral p95 falls from 12.29 to 8.70 mm
   and time beyond half the 19 mm line falls from 16.9 % to 3.2 %, essentially
   the baseline's 3.6 %. The maximum stays around 15.5 mm in all runs; no mode
   leaves the 19 mm line.
3. **Mode 3 keeps the realistic speed.** It covers 4.18 laps in 30 s
   (mean path speed 123.8 mm/s), against 3.44 laps for mode 2 and 1.71 for the
   baseline. At PWM 45 it starts at 134.5 / 130.5 mm/s, matching 3-G's
   135.2 / 132.4 mm/s.
4. **The remaining mean error is a speed/controller effect, not a deadband
   artifact.** Mode 3's mean lateral error is 4.32 mm against the baseline's
   2.62 mm, but it travels 2.4x as far in the same 30 s with the original
   `LINE_FOLLOW_GAIN = 0.01`. Its p95 and >9.5 mm fraction are already close to
   the baseline. The next question is whether the real robot shows the same
   speed-dependent error; a controller retune is a separate candidate.
5. Mode 0 still reproduces the archived baseline exactly. Mode 2 differs
   slightly from the previous A/B because the low-end table now uses the
   continued-motion speed at PWM 35 (left-reverse recovery speed -92.03 ->
   -87.37 mm/s).

## Caveats

- The 25-35 table rows are single-wheel, desk, continued-motion data; 40+ are
  the double-wheel 4-G sweep. The two configurations agree within a few percent
  at 40 but are not the same load case.
- Nothing here has been checked on A3 paper or in straight-line line following.
- The model is still steady-state; the measured S/tau transient is not included.
- The real right-forward PWM 25 continued in 3/5 trials; the deterministic
  model uses the 5/5 threshold 30.

## Reproduce

The three CSVs are in this folder. `analyze_ab_hyst.py` recomputes the table.
Capture copies were produced with
`ass1-reflectance-aliiiaowo/simulation/prepare_capture.py` and
`Processing.exe cli --sketch=... --run`, with `MODEL_MODE` set to
`MODEL_BASELINE`, `MODEL_MEASURED_STATIC` or `MODEL_MEASURED_HYSTERESIS`.
