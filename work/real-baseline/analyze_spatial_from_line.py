"""Estimate an effective sensor spatial footprint from the real line-following data.

For each telemetry sample, place the five nominal sensor positions in the track
frame using the robot's odometry pose, then compute each sensor's distance to
the known A3 centreline. The measured reading is fitted against that distance
with a trapezoid footprint model:

    coverage = clip((F/2 + 9.5 - |d + offset|) / F, 0, 1)
    reading  = W + (B - W) * coverage

F is the effective transition width (the spatial footprint), 9.5 mm is the
half-width of the 19 mm printed line. The fit is an observational estimate; the
pose is odometry, the sensor positions are nominal, and the robot only visits
the offsets that occur during line following. It is not a substitute for the
controlled Exercise 07 strip scan.
"""

import csv
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(r"D:\work space\robotics\StampC3projects\work\real-baseline")
OUT_PNG = BASE / "spatial_response_from_line.png"
OUT_CSV = BASE / "spatial_response_from_line.csv"
HALF_LINE_MM = 9.5
SENSOR_RADIUS_MM = 45.0
SENSOR_ANGLES_DEG = [45.0, 14.0, 0.0, -14.0, -45.0]
SENSOR_NAMES = ["DN1", "DN2", "DN3", "DN4", "DN5"]

# Centreline from line_track_A3.svg in world mm (same as the A/B script).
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
tree = cKDTree(np.array(points, dtype=float))


def model(params, distance):
    F, offset, white, black = params
    coverage = np.clip((F / 2.0 + HALF_LINE_MM - np.abs(distance + offset)) / F, 0.0, 1.0)
    return white + (black - white) * coverage


def fit_sensor(distance, reading):
    # Initial guesses: white low percentile, black high percentile.
    white0 = float(np.percentile(reading, 10))
    black0 = float(np.percentile(reading, 90))
    p0 = np.array([5.0, 0.0, white0, black0], dtype=float)
    lower = [0.5, -15.0, 0.0, 0.0]
    upper = [20.0, 15.0, 3000.0, 3000.0]
    result = least_squares(
        lambda p: model(p, distance) - reading,
        p0, bounds=(lower, upper), loss="soft_l1", max_nfev=3000,
    )
    pred = model(result.x, distance)
    rmse = float(np.sqrt(np.mean((pred - reading) ** 2)))
    return result.x, rmse


def main():
    rows_by_sensor = [[] for _ in range(5)]
    for path in sorted(BASE.glob("real-trial*.csv")):
        rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
        times = np.array([float(r["timestamp_ms"]) for r in rows])
        signals = np.array([int(float(r["signal"])) for r in rows])
        start = int(np.flatnonzero(signals == 1)[0])
        t0 = times[start]
        for r, t in zip(rows, times):
            if t < t0 + 1000 or t > t0 + 30000:
                continue
            x = float(r["pose_x"])
            y = float(r["pose_y"])
            theta = float(r["pose_theta"])
            for index, (angle, name) in enumerate(zip(SENSOR_ANGLES_DEG, SENSOR_NAMES)):
                local_x = SENSOR_RADIUS_MM * math.cos(math.radians(angle))
                local_y = SENSOR_RADIUS_MM * math.sin(math.radians(angle))
                sx = x + local_x * math.cos(theta) - local_y * math.sin(theta)
                sy = y + local_x * math.sin(theta) + local_y * math.cos(theta)
                # Real +x is track-forward (world -y); real +y is left (world +x).
                wx, wy = sy, -sx
                distance, _ = tree.query((wx, wy))
                rows_by_sensor[index].append((distance, float(r[f"surface_{index}"])))

    lines = []
    lines.append("sensor,n,d_min,d_max,n_near_line,F_mm,offset_mm,white,black,rmse")
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharex=True)
    axes = axes.ravel()
    for index, name in enumerate(SENSOR_NAMES):
        data = np.array(rows_by_sensor[index], dtype=float)
        distance = data[:, 0]
        reading = data[:, 1]
        n_near = int(np.sum(distance < HALF_LINE_MM + 10.0))
        params, rmse = fit_sensor(distance, reading)
        F, offset, white, black = params
        lines.append(
            f"{name},{len(data)},{distance.min():.2f},{distance.max():.2f},{n_near},"
            f"{F:.2f},{offset:.2f},{white:.1f},{black:.1f},{rmse:.1f}"
        )
        ax = axes[index]
        bins = np.arange(0, min(30.0, distance.max()) + 0.5, 0.5)
        med = []
        centres = []
        for low, high in zip(bins[:-1], bins[1:]):
            mask = (distance >= low) & (distance < high)
            if np.sum(mask) >= 5:
                med.append(float(np.median(reading[mask])))
                centres.append((low + high) / 2.0)
        ax.scatter(distance[::10], reading[::10], s=2, alpha=0.15, color="#888888")
        if centres:
            ax.plot(centres, med, "o-", ms=3, color="#1f77b4", label="binned median")
        grid = np.linspace(0, max(30.0, distance.max()), 400)
        ax.plot(grid, model(params, grid), "-", color="#d62728", lw=1.5,
                label=f"fit F={F:.1f} mm, offset={offset:.1f}")
        ax.axvline(HALF_LINE_MM, color="k", ls=":", lw=1, label="line edge 9.5 mm")
        ax.set_title(f"{name}: n={len(data)}, near-line={n_near}, RMSE={rmse:.0f} us")
        ax.set_xlabel("sensor distance to centreline (mm)")
        ax.set_ylabel("reading (us)")
        ax.legend(fontsize=7)
        ax.grid(alpha=0.2)
    axes[-1].axis("off")
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=150)
    text = "\n".join(lines)
    print(text)
    OUT_CSV.write_text(text + "\n", encoding="utf-8")
    print(f"\nwrote {OUT_CSV}\nwrote {OUT_PNG}")


if __name__ == "__main__":
    main()
