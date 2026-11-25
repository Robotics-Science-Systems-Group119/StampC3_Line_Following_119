"""Characterise SEARCHING episodes in the real ±35 baseline and the twin.

Real: surface_2 < 1400 at 50 ms is the line-loss proxy; controller commands
left -35 / right +35. Sim: controller_mode == 2 at 10 ms.
"""

import csv
import math
from pathlib import Path

import numpy as np

REAL = Path(r"D:\work space\robotics\StampC3projects\work\real-baseline")
SIM = Path(r"D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\modeAB\results")
MM_PER_COUNT = 2.0 * math.pi * 16.23 / 358.3


def real_episodes(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    times = np.array([float(r["timestamp_ms"]) for r in rows])
    sig = np.array([int(float(r["signal"])) for r in rows])
    start = int(np.flatnonzero(sig == 1)[0])
    t0 = times[start]
    d = [r for r, t in zip(rows, times) if t0 <= t <= t0 + 30000]
    t = np.array([float(r["timestamp_ms"]) for r in d])
    lost = np.array([float(r["surface_2"]) < 1400 for r in d])
    theta = np.array([float(r["pose_theta"]) for r in d])
    pose = np.array([[float(r["pose_x"]), float(r["pose_y"])] for r in d])
    counts_l = np.array([float(r["left_encoder_count"]) for r in d])
    counts_r = np.array([float(r["right_encoder_count"]) for r in d])
    pwm_l = np.array([float(r["left_pwm"]) for r in d])
    pwm_r = np.array([float(r["right_pwm"]) for r in d])
    dt = np.diff(t) / 1000.0
    v_l = np.r_[np.diff(counts_l) * MM_PER_COUNT / dt, 0.0]
    v_r = np.r_[np.diff(counts_r) * MM_PER_COUNT / dt, 0.0]

    episodes = []
    i = 0
    while i < len(lost):
        if not lost[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(lost) and lost[j + 1]:
            j += 1
        duration = (t[j] - t[i]) / 1000.0 + 0.05
        path = float(np.sum(np.hypot(np.diff(pose[i:j + 1, 0]), np.diff(pose[i:j + 1, 1])))) if j > i else 0.0
        episodes.append({
            "start_s": (t[i] - t0) / 1000.0,
            "duration_s": duration,
            "theta_rad": float(theta[j] - theta[i]),
            "path_mm": path,
            "v_l": float(np.mean(v_l[i:j + 1])),
            "v_r": float(np.mean(v_r[i:j + 1])),
            "pwm_l": float(np.mean(pwm_l[i:j + 1])),
            "pwm_r": float(np.mean(pwm_r[i:j + 1])),
            "centre_min": float(np.min([float(r["surface_2"]) for r in d[i:j + 1]])),
            "centre_mean": float(np.mean([float(r["surface_2"]) for r in d[i:j + 1]])),
        })
        i = j + 1
    return episodes


def sim_episodes(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    modes = np.array([int(r["controller_mode"]) for r in rows])
    times = np.array([float(r["simulation_time_ms"]) for r in rows])
    theta = np.array([float(r["pose_theta_rad"]) for r in rows])
    pose = np.array([[float(r["pose_x_mm"]), float(r["pose_y_mm"])] for r in rows])
    v_l = np.array([float(r["left_speed_mm_s"]) for r in rows])
    v_r = np.array([float(r["right_speed_mm_s"]) for r in rows])
    episodes = []
    i = 0
    while i < len(modes):
        if modes[i] != 2:
            i += 1
            continue
        j = i
        while j + 1 < len(modes) and modes[j + 1] == 2:
            j += 1
        duration = (times[j] - times[i]) / 1000.0 + 0.01
        path = float(np.sum(np.hypot(np.diff(pose[i:j + 1, 0]), np.diff(pose[i:j + 1, 1])))) if j > i else 0.0
        episodes.append({
            "start_s": times[i] / 1000.0,
            "duration_s": duration,
            "theta_rad": float(theta[j] - theta[i]),
            "path_mm": path,
            "v_l": float(np.mean(v_l[i:j + 1])),
            "v_r": float(np.mean(v_r[i:j + 1])),
        })
        i = j + 1
    return episodes


def stats(episodes):
    if not episodes:
        return None
    d = np.array([e["duration_s"] for e in episodes])
    return {
        "n": len(d),
        "total": float(d.sum()),
        "mean": float(d.mean()),
        "median": float(np.median(d)),
        "p95": float(np.percentile(d, 95)),
        "max": float(d.max()),
        "gt05": int(np.sum(d > 0.5)),
        "gt1": int(np.sum(d > 1.0)),
        "gt2": int(np.sum(d > 2.0)),
        "time_gt1": float(d[d > 1.0].sum()),
        "theta": float(np.mean([abs(e["theta_rad"]) for e in episodes])),
        "path": float(np.mean([e["path_mm"] for e in episodes])),
        "v_l": float(np.mean([e["v_l"] for e in episodes])),
        "v_r": float(np.mean([e["v_r"] for e in episodes])),
    }


def main():
    real = []
    for path in sorted(REAL.glob("real-trial*.csv")):
        real.extend(real_episodes(path))
    print("REAL ±35 SEARCHING episodes (all trials pooled):")
    s = stats(real)
    for key in ("n", "total", "mean", "median", "p95", "max", "gt05", "gt1", "gt2",
                "time_gt1", "theta", "path", "v_l", "v_r"):
        print(f"  {key:<9} {s[key]:.3f}" if isinstance(s[key], float) else f"  {key:<9} {s[key]}")
    print("\nlongest real episodes:")
    for e in sorted(real, key=lambda x: -x["duration_s"])[:8]:
        print(f"  start {e['start_s']:5.1f}s dur {e['duration_s']:4.2f}s "
              f"theta {e['theta_rad']:+.2f} rad path {e['path_mm']:5.1f} mm "
              f"vL {e['v_l']:6.1f} vR {e['v_r']:6.1f}")

    for label in ("sensor3", "sensor4"):
        eps = []
        for path in sorted(SIM.glob(f"{label}-pwm45-seed*.csv")):
            eps.extend(sim_episodes(path))
        print(f"\nSIM {label} SEARCHING episodes (5 seeds pooled):")
        s = stats(eps)
        for key in ("n", "total", "mean", "median", "p95", "max", "gt05", "gt1", "gt2",
                    "time_gt1", "theta", "path", "v_l", "v_r"):
            print(f"  {key:<9} {s[key]:.3f}" if isinstance(s[key], float) else f"  {key:<9} {s[key]}")


if __name__ == "__main__":
    main()
