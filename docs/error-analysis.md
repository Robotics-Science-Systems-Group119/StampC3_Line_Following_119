# Phase 2 — error analysis: real baseline vs digital twin

This note separates the real–simulation gap into **following** and **searching**
contributions. It uses the five real PWM45 30 s runs and the PWM45 simulations
with current motor mode 3 and geometry r = 16.23 / B = 84.8 mm. Mode 3 is the
Aliiiaowo hierarchical point sensor; mode 4 is the FallingFrost measured
white/noise + 15.6 mm footprint.

The real pose is wheel odometry, not independent ground truth. Real lateral
errors are therefore a comparative proxy. Path length, laps and the
sensor-below-threshold search interval are more robust because they do not
depend on an external position reference.

## 1. Total gap

| Metric | Real (n = 5) | Sim mode 3 | Sim mode 4 |
|---|---:|---:|---:|
| Total laps in 30 s | 3.16 ± 0.09 | 4.28 ± 0.01 | 4.17 ± 0.04 |
| Total path speed (mm/s) | 93.45 ± 2.66 | 126.61 ± 0.19 | 123.51 ± 1.05 |
| Body-centre lateral p95 (mm) | 21.83 ± 1.70 | 9.11 ± 0.19 | 6.25 ± 0.21 |
| SEARCHING time (s) | 9.86 ± 0.90 | 1.72 ± 0.06 | 2.42 ± 0.23 |

The real robot is about **1.0–1.1 laps** and **30–33 mm/s** behind the twin,
and spends **7.4–8.1 s** longer searching. The lateral gap is larger but less
trustworthy because the real value comes from odometry.

## 2. Following versus searching

| Quantity | Real | Sim mode 3 | Sim mode 4 |
|---|---:|---:|---:|
| FOLLOWING time (s) | 20.14 ± 0.90 | 28.28 | 27.58 |
| SEARCHING time (s) | 9.86 ± 0.90 | 1.72 | 2.42 |
| Following path speed (mm/s) | 105.03 ± 0.59 | 129.91 | 126.76 |
| Following distance (laps) | 2.38 | 4.13 | 3.94 |
| Search-path distance (laps) | 0.78 | 0.14 | 0.24 |
| Following lateral p95 (mm) | 22.10 ± 1.65 | 9.01 | 5.69 |

Interpretation:

1. **Following speed is lower on the real robot.** Even while the centre
   sensor is above threshold, the real robot covers 105 mm/s of body-centre
   path against about 130 mm/s in the twin. The following distance deficit is
   about 1.75 laps.
2. **Searching is much longer on the real robot.** The real robot is below
   threshold for 9.86 s against 1.7 s. At the simulated 130 mm/s this
   corresponds to about 1.2 laps of travel. During those 9.86 s the real body
   centre still moves about 0.78 lap (the recovery is not a pure in-place
   spin), which partly offsets the following deficit. The net lap gap is about
   1.1 laps.
3. **The real body-centre error is larger even inside FOLLOWING.** The
   following-only p95 is 22.1 mm, so the gap is not created only by the
   search intervals. However, the body centre is 45 mm behind the front
   sensor; a large body-centre error at a corner does not mean the front
   sensor was off the line. Treat this as a tracking proxy, not as an
   independent trajectory error.
4. **Mode 4 (footprint) improves the twin, not the match.** It reduces the
   simulated following p95 from 9.0 to 5.7 mm and increases search slightly
   from 1.7 to 2.4 s. The real following p95 is 22.1 mm, so mode 4 moves the
   lateral metric further from reality while barely changing the lap/search
   gap. The spatial footprint is a real model addition, but it is not the
   lever that explains the real gap.

## 3. Error attribution

### Dominant: low-end/recovery in the forward-differential line-following configuration

The real recovery command is left -35 / right +35. The measured real
FOLLOWING values and the real search rows show:

- left reverse at -35: about **-9 to -19 mm/s**;
- model at -35: about **-88.6 mm/s**;
- right forward at +35: about **113 mm/s**.

The Phase 1 measurements were made on **A3 paper**, so the surface itself is
not the explanation. The relevant difference is the **configuration**: 3-G
and the continued-motion tests are single-wheel, and 4-G is a double-wheel
opposite-pair rotation. The real line follower drives both wheels forward with
a small differential, and the inner wheel sits near its start threshold. That
forward-differential load is not covered by the rotation tests; the model's
low-end table does not transfer to it. This is the most direct explanation of
the 9.86 s search time and the 7–8 s gap.

### Inner-wheel stopping and stepwise turns

The Phase 1 3-G loaded start data for **left forward** are: 45 PWM 5/5,
40 4/5, 35 1/5 (start threshold in (30, 45]). The controller's
`BASE_PWM = 45`; during a left turn the left command falls below 45. If the
left wheel stops, it needs 45 again to restart, while the controller keeps it
below 45 as long as the error persists. The robot therefore pivots on the
right wheel and the turn is stepwise. This is exactly what was observed on
the real robot.

Telemetry supports it: real FOLLOWING left/right wheel speeds are about
**98 / 131 mm/s**; the left wheel is below 5 mm/s in **3.8-5.8%** of
FOLLOWING samples at 50 ms. In SEARCHING the left wheel averages **+0.9 mm/s**
against the right **+117.6 mm/s**; in the longer episodes it does reverse at
-60 to -100 mm/s, but in many short episodes it stalls or is dragged.

The twin mode 3 instead uses a **continue threshold of 25 PWM**, so its left
wheel keeps rolling even when the command is well below the 45 start
threshold. The simulated left wheel has zero-speed steps in only 0-1 samples
per run, and its SEARCHING episodes last 0.019 s against 0.371 s real. The
45/25 start/continue pair was measured on A3 paper, but in single-wheel /
opposite-pair rotation; it does not describe the forward-differential
line-following load. The inner-wheel stop/restart is a missing low-end behaviour
and contributes directly to the lower real following speed (105 vs
126-130 mm/s), the larger body-centre error (22 vs 9 mm) and the repeated
search. It is not a sensor-offset or steady-state-gain effect.

### Secondary: following speed / wheel asymmetry

Real FOLLOWING wheel speeds are about **left 98 / right 131 mm/s**. The
simulation at mode 3 has about **left 96.6 / right 171.7 mm/s** (the two sides
run at different PWM because the simulated controller error is larger). The
real right wheel is substantially slower. This is a combination of the
forward-differential load, the left/right motor map and the controller turn
command; it contributes
to the lower real following speed and the 105 vs 130 mm/s gap. It is not
separable from the sensor/controller error scale with the current data.

### Secondary: sensor/controller error scale and channel geometry

In FOLLOWING, the real `surface_1 - surface_3` mean is about **+100 to
+137 us**; the simulation mode 3 value is about **+922 us**. The real
controller is therefore making a much smaller turn for the same nominal gain
(0.01). The real robot under-corrects; the simulated robot over-corrects but
remains stable. The real DN4 mean is about 1120 us while the simulated DN4 is
about 607 us. The 45 mm radius and +/-14 degree inner-sensor positions are
course nominal values, not measured on this robot.

The mode 4 footprint addresses spatial averaging but not the channel
positions or the error scale; it makes the simulated p95 smaller. The sensor
model remains a hypothesis, not a validated explanation of the real
instability.

An observational fit of the real line-following data to sensor distance
(`work/real-baseline/spatial_response_from_line.*`) was inconclusive: DN1
gave F ≈ 5.5 mm; DN2/DN3 hit the 20 mm bound with high RMSE; DN4 had low
black contrast. It supports the need for a controlled channel-position test
but is not used as a calibration.

### Measurement and condition uncertainty

- Real pose, path length and lateral error come from wheel odometry; drift is
  not independently measured. The real p95 is the least reliable comparison.
- Real telemetry is 50 ms; simulation is 10 ms. The search interval and
  episode counts are therefore not directly comparable. The real "episode"
  count (26.6) and the simulated controller state transitions must not be
  compared as the same quantity.
- Battery state, tyre condition, print scale, sensor height and room lighting
  were not logged continuously. A low battery could reduce both following
  speed and recovery authority.
- Only five real runs and five simulation seeds were used. The real standard
  deviations are small, but they do not cover battery or long-term drift.

## 4. What the twin does and does not reproduce

**Reproduces reasonably:** the steady-state motor map, the calibrated
geometry, the controller state machine and the nominal following behaviour.
The following speed is in the right range (real 105 vs sim 126–130 mm/s), and
the course baseline mode 0/2/3 differences are small.

**Does not reproduce:** the low-end/recovery authority in the
forward-differential line-following load, the real right-wheel speed, and the
sensor/controller error scale. These produce the real 9.9 s search and the
1.0–1.1 lap gap. The sensor footprint is a useful model addition but does not
close the gap.

## 5. Implication for the report

The evidence supports the argument that the most important behaviour to model
for this line-following task is the **low-end motor response in the
forward-differential line-following configuration** — including the
left-forward start/restart threshold near 45, the stepwise inner-wheel turn,
and the weak left-reverse recovery — followed by the sensor-to-controller
error scale. The rotation measurements were already on A3 paper; the missing
part is the differential forward load, not the surface. Steady-state gain,
saturation and point-vs-area sensor sampling are not the dominant sources of
the real–twin difference in this experiment.

A next controlled experiment should either:

- measure the low-end motor map in the **forward-differential** configuration
  (both wheels forward, one near 40-45 PWM) and update the mode 3 low-end
  table; the A3 paper surface itself is already covered by the rotation
  tests; or
- change the controller logic so the inner wheel can restart (a minimum
  restart PWM or short boost) and improve the search (short pulses, reverse
  direction, or use of the outer sensors), rather than only raising the
  recovery PWM.

The sensor channel positions should be checked separately with a controlled
line-offset test; the current 45 mm/±14 degree geometry is still nominal.

## Evidence

- Real runs: `work/real-baseline/real-trial01..05.csv`, `summary.md`.
- Simulations: `work/sensor-calibration-hbx/modeAB/results/` and `summary.md`.
- Sensor calibration: `work/sensor-calibration-hbx/` (offset, saturation,
  exploratory footprint).
- Analysis: `work/real-baseline/analyze_real.py`,
  `work/sensor-calibration-hbx/tools/analyze_mode_ab.py`,
  `work/sensor-calibration-hbx/tools/error_budget.py`.
