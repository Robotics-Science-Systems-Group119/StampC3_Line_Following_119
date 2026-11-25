#!/usr/bin/env python3
"""Summarise the Exercise 02 white-reference capture."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ALI_WHITE = np.array([974.0, 562.0, 558.5, 520.0, 879.0])


def main():
    parser = argparse.ArgumentParser(description="Summarise offsetTest_white")
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", help="optional markdown output")
    args = parser.parse_args()

    path = Path(args.input).expanduser()
    df = pd.read_csv(path)
    white = df[df["test_name"] == "offsetTest_white"].copy()
    if white.empty:
        raise SystemExit("No offsetTest_white rows")

    lines = []
    lines.append(f"input: {path}")
    lines.append(f"rows: {len(df)} total, {len(white)} white")
    lines.append("")

    # Structural checks.
    groups = white.groupby(["trial_num", "sample_num"]).size()
    bad_groups = groups[groups != 5]
    lines.append(f"snapshot groups: {len(groups)} (expected 50 per trial)")
    lines.append(f"groups not equal to 5 channels: {len(bad_groups)}")
    for trial, group in white.groupby("trial_num"):
        unique_times = group["sample_time"].nunique()
        lines.append(
            f"trial {int(trial)}: rows={len(group)}, unique sample_time={unique_times}, "
            f"samples={group['sample_num'].nunique()}"
        )
    lines.append("")

    # Per-trial medians and within-trial SD.
    header = "| trial | " + " | ".join(f"s{i}" for i in range(5)) + " |"
    sep = "|---|" + "---:|" * 5
    lines.append("Per-trial median (µs), within-trial SD in parentheses:")
    lines.append("")
    lines.append(header)
    lines.append(sep)
    medians = {i: [] for i in range(5)}
    for trial, group in white.groupby("trial_num"):
        cells = []
        for sensor in range(5):
            values = group[group["sensor_num"] == sensor]["sensor_reading"].to_numpy(float)
            med = float(np.median(values))
            sd = float(np.std(values, ddof=1))
            medians[sensor].append(med)
            cells.append(f"{med:.1f} ({sd:.1f})")
        lines.append(f"| {int(trial)} | " + " | ".join(cells) + " |")
    lines.append("")

    # Overall per-channel summary.
    lines.append("Per-channel summary across 3 placements:")
    lines.append("")
    lines.append("| channel | median of placement medians | between-placement SD | typical within-placement SD | Aliiiaowo white |")
    lines.append("|---|---:|---:|---:|---:|")
    for sensor in range(5):
        vals = np.array(medians[sensor])
        within_sds = []
        for trial, group in white.groupby("trial_num"):
            values = group[group["sensor_num"] == sensor]["sensor_reading"].to_numpy(float)
            within_sds.append(float(np.std(values, ddof=1)))
        lines.append(
            f"| s{sensor} | {np.median(vals):.1f} | {np.std(vals, ddof=1):.1f} | "
            f"{np.median(within_sds):.1f} | {ALI_WHITE[sensor]:.1f} |"
        )
    lines.append("")
    lines.append(
        "Note: 50 consecutive snapshots are not 50 independent placements; "
        "`trial_num` is the independent repositioning."
    )

    text = "\n".join(lines)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
