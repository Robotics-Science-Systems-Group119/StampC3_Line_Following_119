"""Lateral offset from the line_track_A3 centreline for the three A/B runs."""
import csv
import math
from pathlib import Path

BASE = Path(r"D:\work space\robotics\StampC3projects\work\motor-ab-2026-11-09")
RUNS = {
    0: ("mode 0: baseline", BASE / "mode0-baseline-30s.csv"),
    1: ("mode 1: deadband only", BASE / "mode1-deadband-30s.csv"),
    2: ("mode 2: measured static", BASE / "mode2-measured-30s.csv"),
}

# Centreline from line_track_A3.svg, converted to world mm:
# worldX = pixelX - 75, worldY = 148.5 - pixelY.
points = []
for y in range(40, -101, -1):
    points.append((0.0, float(y)))
for x in range(1, 201):
    points.append((float(x), -100.0))
for deg in range(-90, 91):
    rad = math.radians(deg)
    points.append((200.0 + 100.0 * math.cos(rad), 100.0 * math.sin(rad)))
for x in range(199, 59, -1):
    points.append((float(x), 100.0))
for deg in range(90, 181):
    rad = math.radians(deg)
    points.append((60.0 + 60.0 * math.cos(rad), 40.0 + 60.0 * math.sin(rad)))

def lateral_error(x, y):
    return min(math.hypot(x - px, y - py) for px, py in points)

for mode, (label, path) in RUNS.items():
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    full = []
    steady = []
    for row in rows:
        t = int(row["simulation_time_ms"])
        x = float(row["pose_x_mm"])
        y = float(row["pose_y_mm"])
        e = lateral_error(x, y)
        full.append(e)
        if t >= 1000:
            steady.append(e)

    def stats(values):
        values = sorted(values)
        n = len(values)
        mean = sum(values) / n
        median = values[n // 2]
        p95 = values[int(0.95 * (n - 1))]
        return mean, median, p95, values[-1], sum(v > 9.5 for v in values) / n, sum(v > 19.0 for v in values) / n

    for name, values in (("full", full), ("steady t>=1s", steady)):
        mean, median, p95, mx, frac_line, frac_full = stats(values)
        print(f"{label:24s} {name:13s} "
              f"mean={mean:5.2f}  median={median:5.2f}  p95={p95:5.2f}  max={mx:5.2f} mm  "
              f">9.5mm={frac_line*100:4.1f}%  >19mm={frac_full*100:4.1f}%")
    print()
