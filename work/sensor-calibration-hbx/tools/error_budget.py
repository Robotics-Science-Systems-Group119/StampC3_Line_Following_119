"""Split the real/simulation gap into FOLLOWING and SEARCHING contributions.

Real: FOLLOWING is inferred from surface_2 >= 1400 at 50 ms telemetry.
Simulation: FOLLOWING is controller_mode == 1 at 10 ms.
Lateral error is body centre to the SVG centreline; the real pose is odometry.
"""

import csv
import math
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

REAL = Path(r"D:\work space\robotics\StampC3projects\work\real-baseline")
SIM = Path(r"D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\modeAB\results")
TRACK_PERIMETER_MM = 888.4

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


def real_run(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    times = np.array([float(r["timestamp_ms"]) for r in rows])
    sig = np.array([int(float(r["signal"])) for r in rows])
    start = int(np.flatnonzero(sig == 1)[0])
    t0 = times[start]
    d = [r for r, t in zip(rows, times) if t0 <= t <= t0 + 30000]
    poses = [(float(r["pose_x"]), float(r["pose_y"])) for r in d]
    # Real +x is track forward (world -y); +y is left (world +x).
    world = [(y, -x) for x, y in poses]
    following = [float(r["surface_2"]) >= 1400 for r in d]
    path_follow = 0.0
    path_total = 0.0
    lat_follow = []
    for i in range(1, len(d)):
        step = math.hypot(poses[i][0] - poses[i-1][0], poses[i][1] - poses[i-1][1])
        path_total += step
        if following[i] and following[i-1]:
            path_follow += step
    for i, (wx, wy) in enumerate(world):
        if i * 0.05 >= 1.0 and following[i]:
            lat_follow.append(lateral_error(wx, wy))
    follow_s = sum(following) * 0.05
    search_s = sum(not f for f in following) * 0.05
    return {
        "follow_s": follow_s,
        "search_s": search_s,
        "follow_v": path_follow / follow_s if follow_s else float("nan"),
        "total_v": path_total / 30.0,
        "follow_lat_p95": float(np.percentile(lat_follow, 95)) if lat_follow else float("nan"),
        "total_laps": path_total / TRACK_PERIMETER_MM,
    }


def sim_run(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    modes = np.array([int(r["controller_mode"]) for r in rows])
    poses = [(float(r["pose_x_mm"]), float(r["pose_y_mm"])) for r in rows]
    times = np.array([float(r["simulation_time_ms"]) for r in rows])
    following = modes == 1
    path_follow = 0.0
    path_total = 0.0
    lat_follow = []
    for i in range(1, len(rows)):
        step = math.hypot(poses[i][0] - poses[i-1][0], poses[i][1] - poses[i-1][1])
        path_total += step
        if following[i] and following[i-1]:
            path_follow += step
    for i, (x, y) in enumerate(poses):
        if times[i] >= 1000 and following[i]:
            lat_follow.append(lateral_error(x, y))
    follow_s = float(following.sum() * 0.01)
    search_s = float((modes == 2).sum() * 0.01)
    return {
        "follow_s": follow_s,
        "search_s": search_s,
        "follow_v": path_follow / follow_s if follow_s else float("nan"),
        "total_v": path_total / 30.0,
        "follow_lat_p95": float(np.percentile(lat_follow, 95)) if lat_follow else float("nan"),
        "total_laps": path_total / TRACK_PERIMETER_MM,
    }


def main():
    real = [real_run(p) for p in sorted(REAL.glob("real-trial*.csv"))]
    print("REAL (mean ± SD, n=5):")
    for key, label in [("follow_s", "FOLLOWING s"), ("search_s", "SEARCHING s"),
                       ("follow_v", "following path speed mm/s"),
                       ("total_v", "total path speed mm/s"),
                       ("follow_lat_p95", "following lateral p95 mm"),
                       ("total_laps", "total laps")]:
        vals = np.array([r[key] for r in real], dtype=float)
        print(f"  {label:<30} {vals.mean():8.2f} ± {vals.std(ddof=1):.2f}")

    runs = defaultdict(list)
    for path in sorted(SIM.glob("sensor*-pwm45-seed*.csv")):
        m = re.match(r"sensor(\d+)-pwm45-seed\d+\.csv", path.name)
        if m:
            runs[int(m.group(1))].append(sim_run(path))

    print("\nSIM (mean across seeds):")
    print(f"{'mode':<6} {'FOLLOW s':>9} {'SEARCH s':>9} {'follow v':>10} {'total v':>9} {'follow p95':>11} {'laps':>6}")
    for mode in sorted(runs):
        data = runs[mode]
        def mean(key):
            return float(np.mean([r[key] for r in data]))
        print(f"{mode:<6} {mean('follow_s'):>9.2f} {mean('search_s'):>9.2f} "
              f"{mean('follow_v'):>10.2f} {mean('total_v'):>9.2f} "
              f"{mean('follow_lat_p95'):>11.2f} {mean('total_laps'):>6.2f}")


if __name__ == "__main__":
    main()
