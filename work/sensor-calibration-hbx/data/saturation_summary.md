input: D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\data\reflectance_exercise03.csv
rows: 1500

snapshot groups: 300; groups not equal to 5 channels: 0
surface_value 0: rows=250, samples=50, unique_times=50
surface_value 51: rows=250, samples=50, unique_times=50
surface_value 102: rows=250, samples=50, unique_times=50
surface_value 153: rows=250, samples=50, unique_times=50
surface_value 204: rows=250, samples=50, unique_times=50
surface_value 255: rows=250, samples=50, unique_times=50

Median reading (µs) by surface_value and channel:

| surface_value | s0 | s1 | s2 | s3 | s4 |
|---|---:|---:|---:|---:|---:|
| 255 | 664.0 | 297.0 | 425.0 | 414.0 | 670.5 |
| 204 | 720.5 | 542.5 | 740.0 | 772.0 | 853.0 |
| 153 | 777.0 | 543.5 | 783.0 | 955.0 | 853.5 |
| 102 | 804.0 | 963.0 | 1266.5 | 1445.0 | 856.0 |
| 51 | 803.0 | 1228.0 | 1517.0 | 1706.5 | 852.0 |
| 0 | 801.0 | 1309.0 | 1619.0 | 1810.5 | 875.5 |

Per-channel range across the six tones:

| channel | min median | max median | range | covered? |
|---|---:|---:|---:|---|
| s0 | 664.0 | 804.0 | 140.0 | NO / questionable |
| s1 | 297.0 | 1309.0 | 1012.0 | yes |
| s2 | 425.0 | 1619.0 | 1194.0 | yes |
| s3 | 414.0 | 1810.5 | 1396.5 | yes |
| s4 | 670.5 | 875.5 | 205.0 | NO / questionable |

Note: the outer channels (s0, s4) may have sat on the white background rather than the printed patch. Treat their saturation curve as unvalidated if the range across tones is small.
