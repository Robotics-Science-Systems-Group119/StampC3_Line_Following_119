# Prediction for the in-place 360° check (written before any 360° trial)

Written: 2026-11-26, about 18:45 UK time, before the first 360° trial.

Model fitted to the final in-place sets in data/rotation_valid_all.csv:

    B(theta) = B* (1 + delta / theta)
    B(90°)  = 88.89 mm (n = 10)      B(180°) = 86.32 mm (n = 10)
    =>  B* = 83.74 mm, delta = 5.53°

Prediction for in-place 360° (same firmware, r = 16.21 mm, USB logging, same protocol):

    B(360°) = 85.03 mm, 95% interval 84.4–85.7 mm
    (interval from the uncertainty of the 90° and 180° means)

Decision rule:
- mean of the 360° trials inside 84.4–85.7 mm  -> consistent with the model
- about 86.3 mm (no further drop after 180°) or below 84.4 mm -> model rejected
- same-session 180° check: if today's 180° mean differs from 86.32 mm by more than
  its own 95% CI, shift the prediction by that difference before comparing.
