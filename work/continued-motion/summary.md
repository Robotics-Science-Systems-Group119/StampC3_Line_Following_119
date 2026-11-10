# Continued-motion deadband results (2026-11-10)

Capture: `results/motor_continued_motion.csv` (committed copy of the local
`data/` capture), 2,940 data rows = 140 trials x
(1 spin + 20 hold), 4 combinations x 7 hold levels x 5 repeats. All 140 spin
rows were above 100 counts/s (median 530-613 counts/s), so every hold window
started from a rolling wheel. No short trials, no missing spin rows.

Classifier: same as `analyze_deadband.py` (late window from sample 11,
50 counts/s sustained threshold, 2-count null margin).

## Sustained-motion probability by hold level

| Hold PWM | left/fwd | left/rev | right/fwd | right/rev |
|---:|---:|---:|---:|---:|
| 20 | 0/5 | 0/5 | 0/5 | 0/5 |
| 25 | **5/5** | **5/5** | 3/5 | **5/5** |
| 30 | 5/5 | 5/5 | **5/5** | 5/5 |
| 35 | 5/5 | 5/5 | 5/5 | 5/5 |
| 40 | 5/5 | 5/5 | 5/5 | 5/5 |
| 45 | 5/5 | 5/5 | 5/5 | 5/5 |
| 50 | 5/5 | 5/5 | 5/5 | 5/5 |

At 20 every trial was TWITCH (coasts briefly, then stops). At 25 three
combinations continue 5/5; right/forward is the exception at 3/5 (one TWITCH,
one CREEP), so its 100 % continued threshold is 30.

## Start threshold vs continued threshold

| Combination | 3-G starts from rest | Continued motion | Difference |
|---|---:|---:|---:|
| left/forward | 45 | **25** | -20 |
| left/reverse | 35 | **25** | -10 |
| right/forward | 45 | **30** | -15 |
| right/reverse | 45 | **25** | -20 |

The theta_speed sensitivity table is identical for 20, 50 and 100 counts/s, so
the upper bounds do not depend on the sustained-speed criterion.

## What this means for the twin

`MotorsModel` currently applies `DEADBAND_PWM` (the starts-from-rest threshold)
on every 10 ms update. That is why the A/B showed about 1,400 zero-speed steps
on the left wheel and a much larger lateral error than the baseline: the model
stops a wheel that the real robot would keep rolling. The correct structure is
hysteresis:

- stationary wheel (`speedMmPerMs == 0`): use the 3-G start threshold
  (45 / 35 / 45 / 45);
- rolling wheel (`speedMmPerMs != 0`): use the continued threshold
  (25 / 25 / 30 / 25).

The measured late-window speeds also extend the low end of the steady-state
table:

| Hold PWM | left/fwd | left/rev | right/fwd | right/rev |
|---:|---:|---:|---:|---:|
| 25 | 161.7 | -149.7 | 165.7 | -143.7 |
| 30 | 256.0 | -228.0 | 232.0 | -240.0 |
| 35 | 319.4 | -311.4 | 333.3 | -315.4 |
| 40 (4-G) | 402.6 | -380.0 | 388.6 | -396.5 |

The 25-35 rows are **single-wheel, desk** continued-motion speeds; the 40+
rows are the double-wheel 4-G steady sweep. They agree within a few percent at
40, but the low end is a different configuration. The A3-paper and straight-line
checks are still outstanding.

## Caveats

- Desk, not A3 paper; single wheel, not both wheels forward.
- The chassis pivots about the free wheel, so the load is not the line-following
  load. The thresholds are a first measured replacement for the hard start
  threshold, not a final calibrated model.
- Right/forward at 25 is 3/5; the deterministic model uses 30 for 5/5.
- The hold window is 1.0 s; a wheel that stalls later than 1.0 s would be
  classified as continued. The 4-G/3-G protocol uses the same 1.0 s window, so
  this is at least consistent across datasets.
