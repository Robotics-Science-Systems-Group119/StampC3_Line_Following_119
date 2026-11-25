"""Summarise the real line-following baseline trials.

The robot's local odometry starts at (0, 0, theta=0) with its forward along the
track at START. The twin's world frame has the track leaving START downward
(-y), so the real pose is rotated by -90 degrees before comparing it with the
SVG centreline.

The pose is an odometry estimate, not an independent position reference. Laps
and lateral errors here are comparative proxies.
"""

import argparse
import csv
import math
import statistics
from pathlib import Path

import numpy as np

DEFAULT_BASE = Path(r"D:\work space\robotics\StampC3projects\work\real-baseline")
TRACK_PERIMETER_MM = 888.4
LINE_THRESHOLD = 1400
RUN_SECONDS = 30.0

# Centreline from line_track_A3.svg in twin world mm (same as the motor A/B script).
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


def real_to_world(x, y):
    # Real +x is forward (world -y); real +y is left (world +x).
    return y, -x


def stats(values):
    values = sorted(values)
    n = len(values)
    return {
        "mean": sum(values) / n,
        "p95": values[int(0.95 * (n - 1))],
        "max": values[-1],
        "over_half_line": sum(v > 9.5 for v in values) / n,
    }


def analyse(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    if not rows:
        raise ValueError(f"{path.name}: no rows")
    times = [int(float(r["timestamp_ms"])) for r in rows]
    signals = [int(float(r["signal"])) for r in rows]
    start_index = next((i for i, s in enumerate(signals) if s == 1), None)
    if start_index is None:
        raise ValueError(f"{path.name}: no signal=1 row")

    t0 = times[start_index]
    window = [r for r, t in zip(rows, times) if t0 <= t <= t0 + RUN_SECONDS * 1000]
    if len(window) < 2:
        raise ValueError(f"{path.name}: run window too short")

    poses = [
        (float(r["pose_x"]), float(r["pose_y"]), float(r["pose_theta"]))
        for r in window
    ]
    path_mm = sum(
        math.hypot(poses[i][0] - poses[i - 1][0], poses[i][1] - poses[i - 1][1])
        for i in range(1, len(poses))
    )
    world_poses = [real_to_world(x, y) for x, y, _ in poses]
    lateral = [
        lateral_error(wx, wy)
        for (wx, wy), r in zip(world_poses, window)
        if int(float(r["timestamp_ms"])) - t0 >= 1000
    ]
    lat = stats(lateral)

    centre = [float(r["surface_2"]) for r in window]
    lost = [v < LINE_THRESHOLD for v in centre]
    lost_seconds = sum(lost) * 0.05
    episodes = sum(1 for i, v in enumerate(lost) if v and (i == 0 or not lost[i - 1]))
    recoveries = sum(
        1 for i in range(1, len(lost)) if lost[i - 1] and not lost[i]
    )
    search_seconds = sum(
        1
        for r in window
        if int(float(r["left_pwm"])) == -35 and int(float(r["right_pwm"])) == 35
    ) * 0.05
    stopped_seconds = sum(
        1
        for r in window
        if int(float(r["left_pwm"])) == 0 and int(float(r["right_pwm"])) == 0
    ) * 0.05

    black_centre = [v for v in centre if v >= LINE_THRESHOLD]
    white_centre = [v for v in centre if v < LINE_THRESHOLD]
    final = poses[-1]
    return {
        "file": path.name,
        "rows": len(window),
        "duration_s": (times[-1] - t0) / 1000.0,
        "path_mm": path_mm,
        "laps": path_mm / TRACK_PERIMETER_MM,
        "path_speed_mm_s": path_mm / RUN_SECONDS,
        "lat_mean": lat["mean"],
        "lat_p95": lat["p95"],
        "lat_max": lat["max"],
        "over_half_line_pct": lat["over_half_line"] * 100,
        "lost_s": lost_seconds,
        "lost_episodes": episodes,
        "recoveries": recoveries,
        "search_cmd_s": search_seconds,
        "stopped_s": stopped_seconds,
        "black_centre_mean": statistics.mean(black_centre) if black_centre else float("nan"),
        "white_centre_mean": statistics.mean(white_centre) if white_centre else float("nan"),
        "final_x": final[0],
        "final_y": final[1],
        "final_theta": final[2],
        "final_theta_laps": final[2] / (2.0 * math.pi),
    }


def main():
    parser = argparse.ArgumentParser(description="Summarise real baseline trials")
    parser.add_argument("--input", default=str(DEFAULT_BASE))
    args = parser.parse_args()
    base = Path(args.input)
    files = sorted(base.glob("real-trial*.csv"))
    if not files:
        raise SystemExit(f"No real-trial*.csv in {base}")
    results = [analyse(p) for p in files]

    print(f"{'file':<18} {'rows':>5} {'dur':>5} {'laps':>5} {'v_path':>7} "
          f"{'lat_mean':>8} {'lat_p95':>8} {'>9.5':>6} {'lost_s':>6} "
          f"{'ep':>3} {'rec':>3} {'search':>6} {'stop':>5} {'black':>6} {'white':>6} {'theta_laps':>10}")
    for r in results:
        print(f"{r['file']:<18} {r['rows']:>5d} {r['duration_s']:>5.1f} "
              f"{r['laps']:>5.2f} {r['path_speed_mm_s']:>7.1f} "
              f"{r['lat_mean']:>8.2f} {r['lat_p95']:>8.2f} {r['over_half_line_pct']:>5.1f}% "
              f"{r['lost_s']:>6.2f} {r['lost_episodes']:>3d} {r['recoveries']:>3d} "
              f"{r['search_cmd_s']:>6.2f} {r['stopped_s']:>5.2f} "
              f"{r['black_centre_mean']:>6.0f} {r['white_centre_mean']:>6.0f} "
              f"{r['final_theta_laps']:>10.2f}")

    def mean_sd(key):
        vals = [r[key] for r in results if not math.isnan(r[key])]
        return np.mean(vals), np.std(vals, ddof=1) if len(vals) > 1 else 0.0

    print("\nmean ± SD across trials:")
    for key, label in [
        ("laps", "laps"),
        ("path_speed_mm_s", "path speed mm/s"),
        ("lat_mean", "lateral mean mm"),
        ("lat_p95", "lateral p95 mm"),
        ("over_half_line_pct", "over half line %"),
        ("lost_s", "line lost s"),
        ("lost_episodes", "loss episodes"),
        ("recoveries", "recoveries"),
        ("search_cmd_s", "search command s"),
        ("stopped_s", "stopped s"),
        ("black_centre_mean", "black centre us"),
        ("white_centre_mean", "white centre us"),
        ("final_theta_laps", "final theta laps"),
    ]:
        m, s = mean_sd(key)
        print(f"  {label:<20} {m:>8.2f} ± {s:.2f}")


if __name__ == "__main__":
    main()
