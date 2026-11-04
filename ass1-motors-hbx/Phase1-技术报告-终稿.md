# Modelling the drivetrain of a line-following robot

## 1. Introduction

Our group project is line following: a 3Pi+ robot follows a printed track while a Processing digital
twin replays the run from telemetry, so controllers can be compared in simulation before real trials.
The part that most needs modelling is the drivetrain, the map from PWM to wheel speed. The controller
outputs only PWM, and in a differential drive a wheel-speed error is a heading error, so an inaccurate
drivetrain model invalidates every comparison made in the twin.

## 2. Implementation

Four properties have to be defined: the **deadband** (smallest command giving sustained motion), the
**gain** dω/du, the **saturation knee**, and the **transient** (a slew limit S and a time constant τ).
The twin's MotorsModel assumes one linear map and represents none of them. I implemented measurement
routines on the StampC3 and measured each property with the wheels free, as the course specifies, and
under load with the robot on its own wheels.

## 3. Method

The unloaded measurements follow the course protocols; loaded ones repeat them on the bench with both
wheels driven as an opposite pair, so the chassis turns in place.

- **Deadband**: 0–60 in steps of 5, five repeats from a verified stop; loaded runs covered all four
  wheel/direction combinations, so the left-forward cells share an identical single-wheel protocol.
- **Steady**: 40–200 in steps of 10, five repeats of 1.0 s cooling, 0.6 s settling (unrecorded) and
  1.0 s measured at 50 ms.
- **Transient**: a 60→140 step at 10 ms, five rising trials fitted and five falling held back.

Predictions use only commands and transitions absent from the fit, and uncertainty is the spread over
five repeats. The comparator is the twin's current linear map: at each command its predicted speed is
compared with the measured loaded value. The steady and transient loaded runs differ in drive
configuration as well as load, so they are read as the loaded operating condition, not an isolated
load effect.

## 4. Results

**Table 1.** Wheel-speed response, left wheel forward, unloaded against loaded.

| Quantity | Unloaded | Loaded | Change |
|---|---:|---:|---:|
| Deadband (PWM, left fwd) | (30, 40] | (30, 45] | +5 PWM |
| Gain G, 60–170 (cps per PWM) | 14.07 | 13.93 | −1.0% |
| Intercept c (cps) | −96.7 | −127.2 | −30.6 |
| Saturation knee | 170→180 | 170→180 | unchanged |
| Plateau (cps) | 2312 | 2249 | −2.7% |
| Speed at PWM 60 (cps) | 750 | 703 | −6.3% |
| Slew limit S (cps²) | 4636 | 3690 | −20% |
| Time constant τ (s) | 0.133 | 0.143 | +7% |

Every combination reaches 5/5 sustained starts at PWM 45; at 40 three of the four are still at
3–4/5, and at 35 only left-reverse reaches 5/5. The line follower commands 45, but its recovery spins
left −35 and right +35; those start 5/5 and 2/5 in single-wheel trials, so the manoeuvre can succeed
at most 40% of the time. Gain falls 1% and the knee does not move, but the loss grows towards low commands: 6.3% at PWM
60 against 2.7% at the plateau. In the loaded runs, the right wheel plateaus 8% below the left and
saturates one step earlier. The transient slows: S down 20%, τ up 7%. Held-out commands fall within one standard
deviation, and the slew-limit model is best on held-back falling steps in all four cells.

## 5. Conclusions

The twin must represent deadband and saturation, not only gain: with unloaded parameters it predicts
wheel speeds 3–6% too high and a slew capability 20% too high. At ±35 the real robot usually cannot
start while the simulation performs the recovery perfectly — the differential-drive failure in which
one wheel does not respond but the controller assumes it does. An applicability test follows: repeat
the recovery ten times at ±35 on the track and count successes; the twin should predict that number.
Limitations: the loaded data were taken on a desk, not the paper track; the pair protocol is not
straight-line driving; above PWM 170 the chassis translates by 13–35 mm/s, so the plateau is measured
under a mixed condition.
