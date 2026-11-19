# Phase 2 — Aliiiaowo surface-sensor model

The ideal five identical point responses do not represent the measured channel white references,
within-placement variation or changes between independent placements. This change introduces
a selectable hierarchical model while keeping the team's motor response, calibrated odometry,
controller constants, initial pose and A3 map fixed.

## Implementation

- `DigitalTwin/SurfaceSensorCalibration.pde`: mode 0 ideal; mode 1 measured white offsets;
  mode 2 offsets + fast noise; mode 3 (default) also draws one persistent offset per channel/run.
- `DigitalTwin/SurfaceSensorModel.pde`: applies the selected response in the actual sampling path.
- `DigitalTwin/DigitalTwin.pde`: names the active sensor model in the window and console.
- `DigitalTwin/Simulator.pde`: adds the green DN3 sampling-point trail and legend (`V` toggle).

The white-response data are from three independent placements on 2026-11-05.
The nominal grey-response span is retained as a hypothesis; black/saturation/footprint are not fitted.
Persistent run variation and fast sample noise are independent Gaussian simplifications.
The default seed is 11901 and each channel has reproducible streams.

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
