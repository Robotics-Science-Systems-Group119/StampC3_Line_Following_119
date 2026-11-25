#!/usr/bin/env python3
"""Peak-vs-width analysis of the exploratory continuous footprint drag.

The drag followed widths 1,2,3,4,5,6,8,9,10,11,12,14 mm in order. The width
groups are identified from the detected peak times; the peak reading is the
median of the top 20 samples in each group. DN4 (sensor_3) is the selected
sensor; W/B come from the existing footprint reference file.

This is an exploratory analysis: positions were not labelled, the drag was by
hand, and one pass was made. It gives an effective peak-vs-width curve, not the
controlled Exercise 07 position profile.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WIDTHS = [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 14]
# Group centres from the detected peaks; the 1 mm group has no clear peak.
CENTRES = [17.8, 26.3, 36.4, 48.1, 58.5, 75.8, 87.9, 100.9, 115.8, 131.6, 149.4]
W_US = 594.0
B_US = 2226.5


def main():
    parser = argparse.ArgumentParser(description="Peak-vs-width from drag capture")
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", default=None)
    parser.add_argument("--plot", default=None)
    args = parser.parse_args()

    path = Path(args.input).expanduser()
    df = pd.read_csv(path)
    t = (df.sample_time - df.sample_time.iloc[0]).to_numpy() / 1e6
    duration = float(t[-1])
    # Bounds: first group 0..14 s; then midpoints between detected centres.
    bounds = [0.0, 14.0]
    for left, right in zip(CENTRES[:-1], CENTRES[1:]):
        bounds.append((left + right) / 2.0)
    bounds.append(duration)
    if len(bounds) != len(WIDTHS) + 1:
        raise SystemExit(f"bounds {len(bounds)} vs widths {len(WIDTHS)}")

    rows = []
    for width, low, high in zip(WIDTHS, bounds[:-1], bounds[1:]):
        mask = (t >= low) & (t < high)
        values = df.loc[mask, "sensor_3"].to_numpy(dtype=float)
        if len(values) == 0:
            continue
        top = np.sort(values)[-20:]
        peak = float(np.median(top))
        z = (peak - W_US) / (B_US - W_US)
        rows.append({"width_mm": width, "t_low_s": low, "t_high_s": high,
                     "n": len(values), "peak_us": peak, "z": z})

    table = pd.DataFrame(rows)
    print(table.to_string(index=False))
    # F estimate from z = min(w/F, 1): use all points below 0.95.
    sel = table[table.z < 0.95]
    f_est = float(np.median(sel.width_mm / sel.z))
    print(f"\nmedian F estimate from w/z (z<0.95): {f_est:.1f} mm")
    print("14 mm peak z =", float(table[table.width_mm == 14].z.iloc[0]))
    print("No plateau: the widest tested strip (14 mm) stays below the black reference.")

    if args.out:
        lines = [
            "| width_mm | t_low_s | t_high_s | n | peak_us | z |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
        for _, row in table.iterrows():
            lines.append(
                f"| {int(row.width_mm)} | {row.t_low_s:.2f} | {row.t_high_s:.2f} | "
                f"{int(row.n)} | {row.peak_us:.1f} | {row.z:.3f} |"
            )
        lines.append("")
        lines.append(f"median F estimate: {f_est:.1f} mm")
        lines.append(f"14 mm strip z: {float(table[table.width_mm == 14].z.iloc[0]):.2f}")
        lines.append("Exploratory drag; positions not labelled; one pass.")
        Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {args.out}")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(table.width_mm, table.z, "o-", color="#1f77b4", label="DN4 peak")
    ax.axhline(1.0, color="k", ls="--", lw=1, label="black reference")
    ax.set_xlabel("strip width (mm)")
    ax.set_ylabel("z = (peak - W) / (B - W)")
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.25)
    ax.legend()
    ax.set_title("Exploratory drag: DN4 peak vs strip width")
    fig.tight_layout()
    if args.plot:
        fig.savefig(args.plot, dpi=150)
        print(f"wrote {args.plot}")


if __name__ == "__main__":
    main()
