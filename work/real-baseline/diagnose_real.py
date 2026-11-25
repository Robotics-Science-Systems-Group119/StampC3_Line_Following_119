"""Split real trials into FOLLOWING vs SEARCHING and inspect wheel/PWM/sensor state."""

import csv
import math
from pathlib import Path

import numpy as np

BASE = Path(r"D:\work space\robotics\StampC3projects\work\real-baseline")
LINE_THRESHOLD = 1400
RUN_SECONDS = 30.0
MM_PER_COUNT = 2.0 * math.pi * 16.23 / 358.3


def analyse(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    times = np.array([float(r["timestamp_ms"]) for r in rows])
    signals = np.array([int(float(r["signal"])) for r in rows])
    start = int(np.flatnonzero(signals == 1)[0])
    t0 = times[start]
    keep = (times >= t0) & (times <= t0 + RUN_SECONDS * 1000)
    rows = [r for r, k in zip(rows, keep) if k]
    times = times[keep]
    dt = np.diff(times) / 1000.0

    counts_l = np.array([float(r["left_encoder_count"]) for r in rows])
    counts_r = np.array([float(r["right_encoder_count"]) for r in rows])
    v_l = np.diff(counts_l) * MM_PER_COUNT / dt
    v_r = np.diff(counts_r) * MM_PER_COUNT / dt
    v_l = np.r_[v_l, v_l[-1]]
    v_r = np.r_[v_r, v_r[-1]]

    pwm_l = np.array([float(r["left_pwm"]) for r in rows])
    pwm_r = np.array([float(r["right_pwm"]) for r in rows])
    centre = np.array([float(r["surface_2"]) for r in rows])
    err = np.array([float(r["surface_1"]) - float(r["surface_3"]) for r in rows])
    following = centre >= LINE_THRESHOLD
    searching = ~following

    def block(mask, label):
        if mask.sum() == 0:
            return f"  {label:<12} n=0"
        return (
            f"  {label:<12} n={mask.sum():4d} "
            f"vL={np.mean(v_l[mask]):7.1f} vR={np.mean(v_r[mask]):7.1f} "
            f"PWM={np.mean(pwm_l[mask]):5.1f}/{np.mean(pwm_r[mask]):5.1f} "
            f"err={np.mean(err[mask]):7.1f}±{np.std(err[mask]):6.1f} "
            f"stallL={np.mean(np.abs(v_l[mask]) < 5)*100:4.1f}% "
            f"stallR={np.mean(np.abs(v_r[mask]) < 5)*100:4.1f}%"
        )

    print(f"\n{path.name}")
    print(block(following, "FOLLOWING"))
    print(block(searching, "SEARCHING"))
    print(
        f"  overall      vL={np.mean(v_l):7.1f} vR={np.mean(v_r):7.1f} "
        f"p95|err|={np.percentile(np.abs(err), 95):7.1f} "
        f"max|err|={np.max(np.abs(err)):7.1f}"
    )


def main():
    for path in sorted(BASE.glob("real-trial*.csv")):
        analyse(path)


if __name__ == "__main__":
    main()
