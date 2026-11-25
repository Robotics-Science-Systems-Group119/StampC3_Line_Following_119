"""Plot one real SEARCHING window and the real/sim episode-duration histograms."""

import csv
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REAL = Path(r"D:\work space\robotics\StampC3projects\work\real-baseline")
SIM = Path(r"D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\modeAB\results")
MM_PER_COUNT = 2.0 * math.pi * 16.23 / 358.3


def read_real(path):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    t = np.array([float(r["timestamp_ms"]) for r in rows])
    sig = np.array([int(float(r["signal"])) for r in rows])
    start = int(np.flatnonzero(sig == 1)[0])
    t0 = t[start]
    d = [r for r, tt in zip(rows, t) if t0 <= tt <= t0 + 30000]
    t = np.array([float(r["timestamp_ms"]) for r in d]) - t0
    centre = np.array([float(r["surface_2"]) for r in d])
    pwm_l = np.array([float(r["left_pwm"]) for r in d])
    pwm_r = np.array([float(r["right_pwm"]) for r in d])
    counts_l = np.array([float(r["left_encoder_count"]) for r in d])
    counts_r = np.array([float(r["right_encoder_count"]) for r in d])
    dt = np.diff(t) / 1000.0
    v_l = np.r_[np.diff(counts_l) * MM_PER_COUNT / dt, 0.0]
    v_r = np.r_[np.diff(counts_r) * MM_PER_COUNT / dt, 0.0]
    return t / 1000.0, centre, pwm_l, pwm_r, v_l, v_r


def durations(path, sim=False):
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    if sim:
        lost = np.array([int(r["controller_mode"]) == 2 for r in rows])
    else:
        lost = np.array([float(r["surface_2"]) < 1400 for r in rows])
    out = []
    i = 0
    while i < len(lost):
        if not lost[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(lost) and lost[j + 1]:
            j += 1
        out.append((j - i + 1) * (0.01 if sim else 0.05))
        i = j + 1
    return np.array(out)


def main():
    t, centre, pwm_l, pwm_r, v_l, v_r = read_real(REAL / "real-trial01.csv")
    m = (t >= 25.0) & (t <= 30.0)
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    axes[0].plot(t[m], centre[m], color="#1f77b4")
    axes[0].axhline(1400, color="r", ls="--", lw=1, label="threshold 1400")
    axes[0].set_ylabel("centre us"); axes[0].legend(); axes[0].grid(alpha=0.2)
    axes[1].plot(t[m], pwm_l[m], label="left PWM", color="#d62728")
    axes[1].plot(t[m], pwm_r[m], label="right PWM", color="#2ca02c")
    axes[1].set_ylabel("PWM"); axes[1].legend(); axes[1].grid(alpha=0.2)
    axes[2].plot(t[m], v_l[m], label="left mm/s", color="#d62728")
    axes[2].plot(t[m], v_r[m], label="right mm/s", color="#2ca02c")
    axes[2].set_ylabel("wheel speed"); axes[2].set_xlabel("time (s)")
    axes[2].legend(); axes[2].grid(alpha=0.2)
    for ax in axes:
        for rr in zip(t[m][:-1], t[m][1:]):
            if centre[m][np.searchsorted(t[m], rr[0])] < 1400:
                ax.axvspan(rr[0], rr[1], color="#ffcccc", alpha=0.25)
    fig.tight_layout()
    fig.savefig(REAL / "searching_trial01_window.png", dpi=150)
    print("wrote", REAL / "searching_trial01_window.png")

    real = np.concatenate([durations(p) for p in sorted(REAL.glob("real-trial*.csv"))])
    sim = np.concatenate([durations(p, sim=True) for p in sorted(SIM.glob("sensor3-pwm45-seed*.csv"))])
    fig, ax = plt.subplots(figsize=(8, 4))
    bins = np.logspace(np.log10(0.008), np.log10(2.0), 30)
    ax.hist(real, bins=bins, alpha=0.6, label=f"real n={len(real)}", color="#d62728")
    ax.hist(sim, bins=bins, alpha=0.6, label=f"sim n={len(sim)}", color="#1f77b4")
    ax.set_xscale("log"); ax.set_xlabel("SEARCHING episode duration (s)")
    ax.set_ylabel("count"); ax.legend(); ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(REAL / "searching_duration_histogram.png", dpi=150)
    print("wrote", REAL / "searching_duration_histogram.png")


if __name__ == "__main__":
    main()
