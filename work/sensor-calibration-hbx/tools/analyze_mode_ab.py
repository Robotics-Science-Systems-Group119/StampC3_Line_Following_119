"""Compare PWM45 30 s simulations (modes 0/2/3/4) with the real baseline.

Metrics mirror the real-run analysis: path length/perimeter, path speed,
body-centre lateral error to the SVG centreline (t >= 1 s), SEARCHING time and
episode count from controller_mode, and zero-speed steps.
"""

import argparse
import csv
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

DEFAULT_BASE = Path(r"D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\modeAB\results")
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


def analyse(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    times = np.array([float(r["simulation_time_ms"]) for r in rows])
    poses = np.array([[float(r["pose_x_mm"]), float(r["pose_y_mm"])] for r in rows])
    modes = np.array([int(r["controller_mode"]) for r in rows])
    speeds_l = np.array([float(r["left_speed_mm_s"]) for r in rows])
    speeds_r = np.array([float(r["right_speed_mm_s"]) for r in rows])
    path_mm = float(np.sum(np.hypot(np.diff(poses[:, 0]), np.diff(poses[:, 1]))))
    lateral = [lateral_error(x, y) for (x, y), t in zip(poses, times) if t >= 1000]
    search_s = float(np.sum(modes == 2) * 0.01)
    episodes = int(np.sum((modes[1:] == 2) & (modes[:-1] != 2)))
    return {
        "laps": path_mm / TRACK_PERIMETER_MM,
        "path_speed": path_mm / 30.0,
        "lat_mean": float(np.mean(lateral)),
        "lat_p95": float(np.percentile(lateral, 95)),
        "search_s": search_s,
        "episodes": episodes,
        "zero_l": int(np.sum(np.abs(speeds_l) < 1e-9)),
        "zero_r": int(np.sum(np.abs(speeds_r) < 1e-9)),
        "final": (poses[-1, 0], poses[-1, 1], float(rows[-1]["pose_theta_rad"])),
    }


def main():
    parser = argparse.ArgumentParser(description="Compare sensor-mode simulations")
    parser.add_argument("--input", default=str(DEFAULT_BASE))
    args = parser.parse_args()
    base = Path(args.input)
    runs = defaultdict(list)
    for path in sorted(base.glob("sensor*-pwm45-seed*.csv")):
        match = re.match(r"sensor(\d+)-pwm45-seed(\d+)\.csv", path.name)
        if not match:
            continue
        mode = int(match.group(1))
        runs[mode].append(analyse(path))

    real = {
        "laps": (3.16, 0.09),
        "path_speed": (93.45, 2.66),
        "lat_mean": (8.67, 0.56),
        "lat_p95": (21.83, 1.70),
        "search_s": (9.86, 0.90),
        "episodes": (26.6, 0.9),
    }

    print(f"{'mode':<10} {'n':>2} {'laps':>14} {'v_path':>16} {'lat_mean':>14} "
          f"{'lat_p95':>14} {'search_s':>14} {'episodes':>10} {'zero L/R':>10}")
    for mode in sorted(runs):
        data = runs[mode]
        cells = []
        for key in ("laps", "path_speed", "lat_mean", "lat_p95", "search_s", "episodes"):
            values = np.array([r[key] for r in data], dtype=float)
            mean, sd = float(values.mean()), float(values.std(ddof=1)) if len(values) > 1 else 0.0
            cells.append(f"{mean:.2f}±{sd:.2f}")
        zero = f"{int(np.mean([r['zero_l'] for r in data]))}/{int(np.mean([r['zero_r'] for r in data]))}"
        print(f"mode {mode:<4} {len(data):>2} " + " ".join(f"{c:>14}" for c in cells) + f" {zero:>10}")

    print("\nreal (mean±SD, n=5):")
    print("  laps %.2f±%.2f, v_path %.2f±%.2f, lat_mean %.2f±%.2f, lat_p95 %.2f±%.2f, "
          "search %.2f±%.2f, episodes %.1f±%.1f" % (
              real["laps"][0], real["laps"][1], real["path_speed"][0], real["path_speed"][1],
              real["lat_mean"][0], real["lat_mean"][1], real["lat_p95"][0], real["lat_p95"][1],
              real["search_s"][0], real["search_s"][1], real["episodes"][0], real["episodes"][1]))

    print("\nabsolute gap to real mean (smaller is closer):")
    print(f"{'mode':<10} {'|Δlaps|':>9} {'|Δv|':>8} {'|Δlat_mean|':>12} {'|Δlat_p95|':>11} {'|Δsearch|':>10} {'|Δepisodes|':>12}")
    for mode in sorted(runs):
        data = runs[mode]
        def m(key):
            return float(np.mean([r[key] for r in data]))
        print(f"mode {mode:<4} "
              f"{abs(m('laps')-real['laps'][0]):>9.2f} "
              f"{abs(m('path_speed')-real['path_speed'][0]):>8.2f} "
              f"{abs(m('lat_mean')-real['lat_mean'][0]):>12.2f} "
              f"{abs(m('lat_p95')-real['lat_p95'][0]):>11.2f} "
              f"{abs(m('search_s')-real['search_s'][0]):>10.2f} "
              f"{abs(m('episodes')-real['episodes'][0]):>12.1f}")


if __name__ == "__main__":
    main()
