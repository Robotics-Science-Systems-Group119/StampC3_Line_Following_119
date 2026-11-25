#!/usr/bin/env python3
"""Combine the three saturation passes into one per-channel file.

Source selection:
  s0 (DN1): sides trial 1 (robot shifted left)
  s1-s3   : original centre pass
  s4 (DN5): sides trial 2 (robot shifted right)

The course notebook expects one trial per sensor group; the selected rows are
relabelled trial_num=1. Raw files remain unchanged.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description="Combine saturation passes")
    parser.add_argument("--centre", required=True)
    parser.add_argument("--sides", required=True)
    parser.add_argument("--s4-zero", help="optional retest CSV for s4 at surface_value=0")
    parser.add_argument("--out", required=True)
    parser.add_argument("--summary", help="optional markdown summary")
    args = parser.parse_args()

    centre = pd.read_csv(args.centre)
    sides = pd.read_csv(args.sides)

    centre = centre[(centre.test_name == "saturationTest") & centre.sensor_num.isin([1, 2, 3])].copy()
    left = sides[(sides.test_name == "saturationTest") & (sides.trial_num == 1) & (sides.sensor_num == 0)].copy()
    right = sides[(sides.test_name == "saturationTest") & (sides.trial_num == 2) & (sides.sensor_num == 4)].copy()
    if args.s4_zero:
        retest = pd.read_csv(args.s4_zero)
        retest = retest[
            (retest.test_name == "saturationTest")
            & (retest.surface_value == 0)
            & (retest.sensor_num == 4)
        ].copy()
        right = right[right.surface_value != 0]
        right = pd.concat([right, retest], ignore_index=True)

    for frame in (centre, left, right):
        frame["trial_num"] = 1

    combined = pd.concat([centre, left, right], ignore_index=True)
    combined = combined.sort_values(["surface_value", "sensor_num", "sample_num"], ascending=[False, True, True])
    columns = ["test_name", "surface_value", "trial_num", "sample_num", "sample_time", "sensor_num", "sensor_reading"]
    combined = combined[columns]
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(out, index=False)
    print(f"wrote {out} ({len(combined)} rows)")

    values = sorted(combined.surface_value.unique(), reverse=True)
    lines = [f"combined: {out}", f"rows: {len(combined)}", ""]
    lines.append("| surface_value | s0 (left) | s1 (centre) | s2 (centre) | s3 (centre) | s4 (right) |")
    lines.append("|---:|---:|---:|---:|---:|---:|")
    med = {i: {} for i in range(5)}
    for value in values:
        cells = []
        for sensor in range(5):
            x = combined[(combined.surface_value == value) & (combined.sensor_num == sensor)].sensor_reading
            m = float(np.median(x)) if len(x) else float("nan")
            med[sensor][value] = m
            cells.append(f"{m:.1f}")
        lines.append(f"| {int(value)} | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("| channel | range across tones | source |")
    lines.append("|---|---:|---|")
    s4_source = "sides trial 2 (right)"
    if args.s4_zero:
        s4_source += " + s4-zero retest"
    sources = {0: "sides trial 1 (left)", 1: "centre", 2: "centre", 3: "centre", 4: s4_source}
    for sensor in range(5):
        vals = np.array([med[sensor][v] for v in values], dtype=float)
        lines.append(f"| s{sensor} | {np.nanmax(vals) - np.nanmin(vals):.1f} | {sources[sensor]} |")
    lines.append("")
    if args.s4_zero:
        lines.append("Note: s4 at surface_value=0 was retested with the right shift; the combined file uses the retest.")
    else:
        lines.append("Note: s4 at surface_value=0 is suspect (lower than at 51); treat it as a coverage/placement limitation.")
    text = "\n".join(lines)
    print(text)
    if args.summary:
        Path(args.summary).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.summary}")


if __name__ == "__main__":
    main()
