input: D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\data\reflectance_exercise02.csv
rows: 750 total, 750 white

snapshot groups: 150 (expected 50 per trial)
groups not equal to 5 channels: 0
trial 1: rows=250, unique sample_time=50, samples=50
trial 2: rows=250, unique sample_time=50, samples=50
trial 3: rows=250, unique sample_time=50, samples=50

Per-trial median (µs), within-trial SD in parentheses:

| trial | s0 | s1 | s2 | s3 | s4 |
|---|---:|---:|---:|---:|---:|
| 1 | 772.0 (17.3) | 458.0 (10.8) | 648.5 (11.8) | 609.5 (14.7) | 875.5 (12.1) |
| 2 | 760.0 (9.3) | 455.5 (10.5) | 645.0 (12.5) | 596.0 (10.8) | 872.0 (12.4) |
| 3 | 692.5 (15.8) | 385.5 (10.1) | 534.0 (7.5) | 501.5 (9.1) | 802.5 (11.4) |

Per-channel summary across 3 placements:

| channel | median of placement medians | between-placement SD | typical within-placement SD | Aliiiaowo white |
|---|---:|---:|---:|---:|
| s0 | 760.0 | 42.9 | 15.8 | 974.0 |
| s1 | 455.5 | 41.2 | 10.5 | 562.0 |
| s2 | 645.0 | 65.1 | 11.8 | 558.5 |
| s3 | 596.0 | 58.8 | 10.8 | 520.0 |
| s4 | 872.0 | 41.2 | 12.1 | 879.0 |

Note: 50 consecutive snapshots are not 50 independent placements; `trial_num` is the independent repositioning.
