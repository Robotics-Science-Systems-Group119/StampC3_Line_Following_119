"""Compare mode 0 / 2 / 3 on the new A3 track (30 s each)."""
import csv
import math
from collections import Counter
from pathlib import Path

BASE = Path(r"D:\work space\robotics\StampC3projects\work\motor-ab-hysteresis-2026-11-10")
RUNS = {
    "mode 0 baseline": BASE / "mode0-baseline-30s.csv",
    "mode 2 measured static": BASE / "mode2-measured-static-30s.csv",
    "mode 3 hysteresis": BASE / "mode3-measured-hysteresis-30s.csv",
}
TRACK_PERIMETER_MM = 888.4

# Centreline from line_track_A3.svg in world mm.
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


def stats(values):
    values = sorted(values)
    n = len(values)
    return {
        "mean": sum(values) / n,
        "median": values[n // 2],
        "p95": values[int(0.95 * (n - 1))],
        "max": values[-1],
        "over_half_line": sum(v > 9.5 for v in values) / n,
        "over_line": sum(v > 19.0 for v in values) / n,
    }


print(f"{'run':<24} {'laps':>5} {'FOLLOW':>7} {'SEARCH':>7} "
      f"{'zero L':>7} {'zero R':>7} {'lat mean':>9} {'lat p95':>9} "
      f"{'lat max':>9} {'>9.5mm':>8} {'final pose':>28}")
for label, path in RUNS.items():
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    times = [int(r["simulation_time_ms"]) for r in rows]
    poses = [(float(r["pose_x_mm"]), float(r["pose_y_mm"]),
              float(r["pose_theta_rad"])) for r in rows]
    modes = Counter(int(r["controller_mode"]) for r in rows)
    speeds_l = [float(r["left_speed_mm_s"]) for r in rows]
    speeds_r = [float(r["right_speed_mm_s"]) for r in rows]
    path_mm = sum(math.hypot(poses[i][0] - poses[i - 1][0],
                             poses[i][1] - poses[i - 1][1])
                  for i in range(1, len(poses)))
    lateral = [lateral_error(p[0], p[1]) for p, t in zip(poses, times) if t >= 1000]
    lat = stats(lateral)
    zero_l = sum(1 for v in speeds_l if abs(v) < 1e-9)
    zero_r = sum(1 for v in speeds_r if abs(v) < 1e-9)
    final = poses[-1]
    print(f"{label:<24} {path_mm / TRACK_PERIMETER_MM:>5.2f} "
          f"{modes.get(1, 0) * 0.01:>7.2f} {modes.get(2, 0) * 0.01:>7.2f} "
          f"{zero_l:>7d} {zero_r:>7d} {lat['mean']:>9.2f} {lat['p95']:>9.2f} "
          f"{lat['max']:>9.2f} {lat['over_half_line'] * 100:>7.1f}% "
          f"{final[0]:>8.1f},{final[1]:>7.1f},{final[2]:>5.2f}")
