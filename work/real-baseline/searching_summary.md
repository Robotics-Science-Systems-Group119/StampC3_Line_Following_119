# SEARCHING behaviour — real ±35 baseline vs twin

Real: five PWM45 30 s runs; `surface_2 < 1400` at 50 ms is the line-loss proxy;
the controller commands left -35 / right +35. Simulation: mode 3/4 at 10 ms,
`controller_mode == 2`.

## Episode statistics (pooled over five real runs / five seeds)

| quantity | real ±35 | sim mode 3 | sim mode 4 |
|---|---:|---:|---:|
| episodes | **133** (26.6/run) | 443 (88.6/run) | 750 (150/run) |
| total SEARCHING | **49.33 s** (9.86/run) | 8.59 s (1.72/run) | 12.08 s (2.42/run) |
| mean duration | **0.371 s** | 0.019 s | 0.016 s |
| median | **0.300 s** | 0.010 s | 0.010 s |
| p95 | **0.801 s** | 0.069 s | 0.050 s |
| max | **1.35 s** | 0.12 s | 0.11 s |
| >0.5 s | **22** | 0 | 0 |
| >1 s | **1** | 0 | 0 |
| mean heading change per episode | **0.46 rad** | 0.02 rad | 0.013 rad |
| mean body-centre path per episode | **17.6 mm** | 0.03 mm | 0.02 mm |
| mean left wheel speed in SEARCH | **+0.9 mm/s** | -88.6 mm/s | -88.6 mm/s |
| mean right wheel speed in SEARCH | **+117.6 mm/s** | +94.9 mm/s | +94.9 mm/s |

The real search is **not one continuous 9.86 s**. It is repeated slow recovery:
the centre sensor drops below 1400, the controller commands -35/+35, the right
wheel drives at about 118 mm/s, the left wheel is intermittent (average near
zero; in the long episodes it does reverse at -60 to -100 mm/s, in many short
episodes it stalls or is dragged), the robot turns about 26 degrees, the line
returns under the centre sensor, and the controller resumes FOLLOWING. This
happens about 27 times per 30 s.

## What the user saw

- **Right-angle corner:** two episodes at about 18.4 and 18.6 s in trial 01,
  each about 0.8 s; heading changes about 1.3 rad each. That is two spin
  events, not two full 360-degree revolutions.
- **Near the finish/start:** a 1.35 s episode at about 27.6 s in trial 01:
  left -60.9 mm/s, right 92.8 mm/s, heading +2.34 rad (134 degrees), body
  centre path 24.6 mm. This is the longest real episode in the pooled set.
- **Start:** several ~0.8 s episodes in the first second of trial 01; the
  robot loses the line immediately after starting.

The plots are `searching_trial01_window.png` (25–30 s) and
`searching_duration_histogram.png`.

## Why the twin is different

The twin's SEARCHING episodes are about **20 times shorter** (0.019 s against
0.371 s) and the left reverse is strong and immediate (-88.6 mm/s against the
real average near zero). The simulated controller chatters in and out of
SEARCHING: 88.6 episodes/run, each ~10–20 ms, total 1.7 s. The real controller
stays in SEARCHING long enough to turn about 26 degrees; the left reverse is
intermittent; the line is found after a slow partial rotation. The total real
SEARCHING time is 32.9% of the run; the twin is 5.7–8.1%.

This is a low-end/recovery motor and controller-behaviour difference, not a
sensor white-offset or steady-state gain difference. The 9.86 s is the sum of
many ~0.3–0.8 s events, not a single 5 s timeout.

## Files

- Raw real data: `real-trial01..05.csv`
- Episode analysis: `analyze_searching.py`
- Window plot: `searching_trial01_window.png`
- Duration histogram: `searching_duration_histogram.png`
- Real summary: `summary.md`
- Error budget: `../../docs/error-analysis.md`
