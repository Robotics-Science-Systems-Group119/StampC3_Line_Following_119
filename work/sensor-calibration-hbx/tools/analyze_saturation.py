#!/usr/bin/env python3
"""Summarise Exercise 03 saturation trials, per channel."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description="Summarise saturationTest rows")
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", help="optional markdown output")
    args = parser.parse_args()

    path = Path(args.input).expanduser()
    df = pd.read_csv(path)
    df = df[df["test_name"] == "saturationTest"].copy()
    if df.empty:
        raise SystemExit("No saturationTest rows")

    lines = []
    lines.append(f"input: {path}")
    lines.append(f"rows: {len(df)}")
    lines.append("")

    # Structural check.
    groups = df.groupby(["surface_value", "trial_num", "sample_num"]).size()
    bad = groups[groups != 5]
    lines.append(f"snapshot groups: {len(groups)}; groups not equal to 5 channels: {len(bad)}")
    for value, group in df.groupby("surface_value"):
        lines.append(
            f"surface_value {int(value)}: rows={len(group)}, "
            f"samples={group['sample_num'].nunique()}, "
            f"unique_times={group['sample_time'].nunique()}"
        )
    lines.append("")

    values = sorted(df["surface_value"].unique(), reverse=True)
    lines.append("Median reading (µs) by surface_value and channel:")
    lines.append("")
    header = "| surface_value | " + " | ".join(f"s{i}" for i in range(5)) + " |"
    lines.append(header)
    lines.append("|---|" + "---:|" * 5)
    medians = {i: {} for i in range(5)}
    for value in values:
        cells = []
        for sensor in range(5):
            vals = df[(df.surface_value == value) & (df.sensor_num == sensor)]["sensor_reading"].to_numpy(float)
            med = float(np.median(vals)) if len(vals) else float("nan")
            medians[sensor][value] = med
            cells.append(f"{med:.1f}")
        lines.append(f"| {int(value)} | " + " | ".join(cells) + " |")
    lines.append("")

    lines.append("Per-channel range across the six tones:")
    lines.append("")
    lines.append("| channel | min median | max median | range | covered? |")
    lines.append("|---|---:|---:|---:|---|")
    for sensor in range(5):
        vals = np.array([medians[sensor][v] for v in values], dtype=float)
        rng = float(np.nanmax(vals) - np.nanmin(vals))
        # A covered channel should show a substantial increase toward black.
        # s1-s3 span ~1000-1400 us; the outer channels span 140-205 us and are
        # dominated by the white background / placement, so 400 us separates them.
        covered = "yes" if rng > 400 else "NO / questionable"
        lines.append(
            f"| s{sensor} | {np.nanmin(vals):.1f} | {np.nanmax(vals):.1f} | {rng:.1f} | {covered} |"
        )
    lines.append("")
    lines.append(
        "Note: the outer channels (s0, s4) may have sat on the white background rather "
        "than the printed patch. Treat their saturation curve as unvalidated if the "
        "range across tones is small."
    )

    text = "\n".join(lines)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
