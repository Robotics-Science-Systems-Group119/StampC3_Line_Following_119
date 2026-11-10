# Continued-motion deadband test (Phase 2)

Scratch experiment; not a team baseline. Firmware copy lives in
`DemonstrationTest/` and is derived from `ass1-motors-hbx/DemonstrationTest`
(the Phase 1 archive is untouched).

## What this measures

3-G measured the smallest command that **starts a wheel from rest**. The line
follower spends most of its time commanding `45 +/- turn` to a wheel that is
**already rolling**, and kinetic friction is lower than static friction. This
test measures the lower, continued-motion threshold.

Per trial:

1. 1.0 s with the motors off (`CM_COOL_CALLS = 100`).
2. 1.0 s at PWM 60 (`CM_SPIN_CALLS = 100`) to get the wheel rolling.
3. Step directly down to the target and record 20 samples at 50 ms
   (`CM_SAMPLES_PER_HOLD = 20`, `CM_SAMPLE_CALLS = 5`).
4. The `spin` row proves the wheel was moving before the step; the `hold` rows
   show whether it kept moving.

Target ladder: 20, 25, 30, 35, 40, 45, 50 (`CM_HOLD_PWM_MIN/MAX/STEP`).
Four combinations: left/right x forward/reverse, one wheel driven, the other
channel held at zero. Same **single-wheel, desk** configuration as 3-G, so the
start and continue thresholds are directly comparable.

## How to run

### Pilot (recommended first)

In `DemonstrationTest/Controller.h`, set:

```cpp
static const int CM_REPEATS = 1;
static constexpr float CM_HOLD_PWM_MAX = 45.0f;
```

Pilot: 4 combinations x 6 levels x 3 s + four 5 s pauses = about 1.6 min.
Check that every trial has one `spin` row and 20 `hold` rows, and that the spin
speed is around 600-700 counts/s. Then set both back to `5` and `50.0f`,
re-upload, and run the full test.

Full run: 4 x 7 x 5 = 140 trials, 140 x 3 s + twenty 5 s pauses = about
8 min 40 s.

### Hardware

- Desk, **not** the A3 paper: this is the same surface as the 3-G start
  thresholds. Paper is a separate applicability check.
- Robot on its wheels, one wheel driven; the chassis pivots about the other
  wheel. Clear 1 m around it.
- Fresh alkaline AAA cells; unplug USB before measuring.
- Press the StampC3 button once to start. A second press during spin/hold
  aborts after the first trial; a press during a block pause also aborts.
  After an abort, start a fresh capture file.

### Capture

The committed raw CSV is `results/motor_continued_motion.csv`. The command
below writes the new capture to the local `data/` folder, which is git-ignored
(the folder also holds the deliberately-wrong old-firmware capture).

The firmware sends the header and every row to both Serial and WiFi. For an
untethered run, use WiFi only:

```powershell
cd "D:\work space\robotics\StampC3projects\ass1-motors-hbx"

.\capture-wifi.ps1 -Seconds 600 `
  -OutFile "D:\work space\robotics\StampC3projects\work\continued-motion\data\motor_continued_motion.csv" `
  -ExpectedHeader "wheel,direction,start_pwm,hold_pwm,trial_num,sample_num,phase,speed_cps,speed_mm_s,dt_ms,time_ms,encoder_count,other_encoder_count"
```

Start the capture **before** pressing the button. When the WiFi stream shows
`[cm] test complete`, Ctrl+C; the script writes the header in `finally` if it
did not see it. Do not also capture the serial port: the same rows would be
duplicated.

### Analyse

```powershell
& "D:\Anaconda3\envs\dailyworks\python.exe" -I `
  "D:\work space\robotics\StampC3projects\work\continued-motion\analyze_continued.py"
```

The classifier is the same `STALL/TWITCH/CREEP/SUSTAINED` rule used by
`analyze_deadband.py` (late window from sample 11, 50 counts/s threshold,
2-count null margin). It prints per-combination tables, the start-vs-continue
threshold intervals, and a theta_speed sensitivity table.

## Notes

- The sketch copy contains the real WiFi SSID/password from the Phase 1
  archive. **Do not commit `work/`**; the experiment scripts and summary can be
  copied without the sketch.
- The build was validated with the same FQBN:
  `m5stack:esp32:m5stack_stamp_c3:CDCOnBoot=default,UploadSpeed=115200`.
  Program size is 1,003,297 bytes (76%).
- The current `update()` calls `testContinuedMotion()`; `testLoadedStep()` is
  commented out in this copy only.
- After the data are in, the next model change is to give `MotorsModel` a
  separate start threshold (when the wheel is stationary) and continue
  threshold (when `speedMmPerMs != 0`). That is the change the A/B showed is
  missing: the current model applies the start threshold on every 10 ms step.
