# Phase 2 — Aliiiaowo surface-sensor model

The ideal five identical point responses do not represent the measured channel white references,
within-placement variation or changes between independent placements. This change introduces
a selectable hierarchical model while keeping the team's motor response, calibrated odometry,
controller constants, initial pose and A3 map fixed.

## Implementation

- `DigitalTwin/SurfaceSensorCalibration.pde`: mode 0 ideal; mode 1 measured white offsets;
  mode 2 offsets + fast noise; mode 3 also draws one persistent offset per channel/run.
  Mode 3 is Aliiiaowo's original default and is retained for reproducing the
  36-run evidence; the team default is now mode 4 (below).
- `DigitalTwin/SurfaceSensorModel.pde`: applies the selected response in the actual sampling path.
- `DigitalTwin/DigitalTwin.pde`: names the active sensor model in the window and console.
- `DigitalTwin/Simulator.pde`: adds the green DN3 sampling-point trail and legend (`V` toggle).

The white-response data are from three independent placements on 2026-11-05.
The nominal grey-response span is retained as a hypothesis; black/saturation/footprint are not fitted.
Persistent run variation and fast sample noise are independent Gaussian simplifications.
The default seed is 11901 and each channel has reproducible streams.

## Version 2 — FallingFrost measured footprint (2026-11-25)

Mode 4 (`MODEL_MEASURED_FOOTPRINT`, now the team default) uses FallingFrost's
measured white references and noise:

| channel | white reference (us) | within-placement SD | between-placement SD |
|---|---:|---:|---:|
| DN1 | 760.0 | 15.8 | 42.9 |
| DN2 | 455.5 | 10.5 | 41.2 |
| DN3 | 645.0 | 11.8 | 65.1 |
| DN4 | 596.0 | 10.8 | 58.8 |
| DN5 | 872.0 | 12.1 | 41.2 |

These come from three independent white placements on 2026-11-25. In mode 4 the
sensor samples a **disc of diameter 15.6 mm** (1 px = 1 mm) before applying the
white reference and noise; modes 0-3 remain point samples.

The footprint is an exploratory continuous drag across the 1-14 mm strips:
peak response vs width reaches `z = (peak - W) / (B - W) = 0.87` at 14 mm, with
no plateau; the median `w/z` estimate is **15.6 mm**. Only DN4 was measured, one
pass, hand-positioned; the same diameter is applied to all five channels as a
first hypothesis. The controlled Exercise 07 strip scan remains future work.

The grey/black span is still the nominal **1600 us** hypothesis: the saturation
run did not reach a clean plateau, so no per-channel black end is fitted here.
Modes 0-3 are unchanged; set `MODEL_MODE = MODEL_HIERARCHICAL` to reproduce the
36-run evidence. New runs with mode 4 are not directly comparable with that
table; record the active mode.

Evidence: `work/sensor-calibration-hbx/data/offset_summary.md`,
`saturation_combined_summary.md`, `drag_peak_summary.md`,
`drag_peak_vs_width.png`. The drag is exploratory, not the controlled
Exercise 07; real-vs-twin validation with this mode is still pending.

## Evidence and validation

- [Full method, assumptions and operation](../phase2-sensors-aliiiaowo/README.md)
- [36 recorded runs / 108,000 model steps](../phase2-sensors-aliiiaowo/analysis/results.md)
- [Static leave-one-placement-out validation](../phase2-sensors-aliiiaowo/measurement-validation/data-review.md)
- [GUI frames and raw CSV](../phase2-sensors-aliiiaowo/evidence/final-visual-run/visual-run-manifest.json)
- [Body-centre versus DN3 geometry and controller trade-offs](../phase2-sensors-aliiiaowo/corner-check/README.md)

Processing compilation, endpoint/noise/seed/run-bias checks passed. Mode 0 exactly reproduces
the unmodified team model at BASE_PWM 45/55/65. The GUI CSV matches the headless Processing
execution byte-for-byte at the same mode and seed. Both paths use Processing `loadImage()`;
a generic BufferedImage conversion must not be substituted for the grayscale map decoder.

White-only cross-validation improves the reference MAE from 305.56 to 30.69 us; adding run
variation improves predictive-distribution scoring, not the point prediction. Only three real
placements exist. No claim of complete physical line-following validation is made.

## Corner interpretation

Blue traces the robot body centre; green traces DN3, 45 mm ahead. At the lower-left right-angle
corner these paths need not coincide. A separate 24-case control sweep found a trade-off:
gain 0.03 improves DN3 tracking but worsens body-centre p95. It did not justify changing the
main controller. See the linked diagnostic for raw trial data and selection constraints.

The complete reproducible contribution, including the four changed files as a standalone sketch,
scripts, raw simulated records, rendered frames and measurement provenance, is in
`phase2-sensors-aliiiaowo/`. Work was assisted by Codex; existing course/team code and data
retain their authorship and GPL-3.0 licensing.
