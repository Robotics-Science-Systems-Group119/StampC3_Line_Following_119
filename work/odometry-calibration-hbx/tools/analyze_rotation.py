#!/usr/bin/env python3
"""Summarise rotation-calibration trials captured by capture_trials.py.

B_new is conditional on the radius used during the trial. For this working copy
that radius is R_EFF_MM = 15.6 mm.
"""

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

# Two-sided 95% t critical values for df = 1..30.
T95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def ci95(values):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        return float("nan")
    sd = values.std(ddof=1)
    t = T95.get(len(values) - 1, 1.96)
    return t * sd / math.sqrt(len(values))


def summarise(group, label):
    b = group["b_new_mm"].to_numpy(dtype=float)
    actual_deg = np.degrees(group["dtheta_actual_rad"].to_numpy(dtype=float))
    odom_deg = np.degrees(group["dtheta_est_rad"].to_numpy(dtype=float))
    print(f"\n{label}: n = {len(b)}")
    print(f"  B_new mean = {b.mean():.3f} mm")
    print(f"  SD         = {b.std(ddof=1):.3f} mm")
    print(f"  95% CI     = {b.mean() - ci95(b):.3f} .. {b.mean() + ci95(b):.3f} mm")
    print(f"  min / max  = {b.min():.3f} / {b.max():.3f} mm")
    print(f"  actual angle mean = {actual_deg.mean():.2f} deg")
    print(f"  odometry angle mean = {odom_deg.mean():.2f} deg")


def main():
    parser = argparse.ArgumentParser(description="Summarise rotation trials")
    parser.add_argument("--input", required=True, help="rotation_summary.csv")
    parser.add_argument("--out", help="optional text output file")
    args = parser.parse_args()

    path = Path(args.input).expanduser()
    if not path.exists():
        raise SystemExit(f"找不到 {path}")

    # The Windows capture console writes Chinese notes in the local code page,
    # so the summary CSV is not always UTF-8. Try the common encodings.
    raw = None
    for encoding in ("utf-8-sig", "utf-8", "gbk", "cp1252", "latin-1"):
        try:
            raw = pd.read_csv(path, encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    if raw is None:
        raise SystemExit(f"无法解码 {path}")
    raw["test_name"] = raw["test_name"].astype(str).str.strip()
    raw["helper_status"] = raw["helper_status"].astype(str).str.strip()

    rotation = raw[raw["test_name"] == "rotation"].copy()
    for column in ("b_new_mm", "dtheta_actual_rad", "dtheta_est_rad", "commanded"):
        rotation[column] = pd.to_numeric(rotation[column], errors="coerce")

    excluded = rotation[rotation["helper_status"] != "complete"]
    valid = rotation[
        (rotation["helper_status"] == "complete")
        & rotation["b_new_mm"].notna()
        & rotation["dtheta_actual_rad"].notna()
    ].copy()

    lines = []
    lines.append(f"input: {path}")
    lines.append(f"rotation rows: {len(rotation)}")
    lines.append(f"excluded (helper status): {len(excluded)}")
    lines.append(f"valid with B_new: {len(valid)}")

    if len(excluded) > 0:
        lines.append("\nexcluded rows:")
        for _, row in excluded.iterrows():
            lines.append(
                f"  {row.get('file', '?')} | {row['helper_status']} | {row.get('note', '')}"
            )

    if len(valid) == 0:
        lines.append("\n没有有效数据。")
    else:
        valid["r_left_used_mm"] = pd.to_numeric(
            valid["r_left_used_mm"], errors="coerce"
        )
        r_used = valid["r_left_used_mm"].mean()
        lines.append(f"r_used: {r_used:.3f} mm")
        valid["direction"] = np.where(valid["commanded"] > 0, "CCW (+)", "CW (-)")
        for direction, group in valid.groupby("direction", sort=False):
            lines.append("\n" + "-" * 50)
            lines.append(f"{direction}: n = {len(group)}")
            b = group["b_new_mm"].to_numpy(dtype=float)
            actual_deg = np.degrees(group["dtheta_actual_rad"].to_numpy(dtype=float))
            odom_deg = np.degrees(group["dtheta_est_rad"].to_numpy(dtype=float))
            lines.append(f"  B_new mean = {b.mean():.3f} mm")
            lines.append(f"  SD         = {b.std(ddof=1):.3f} mm")
            lines.append(
                f"  95% CI     = {b.mean() - ci95(b):.3f} .. {b.mean() + ci95(b):.3f} mm"
            )
            lines.append(f"  min / max  = {b.min():.3f} / {b.max():.3f} mm")
            lines.append(f"  actual angle mean = {actual_deg.mean():.2f} deg")
            lines.append(f"  odometry angle mean = {odom_deg.mean():.2f} deg")

        lines.append("\n" + "=" * 50)
        b = valid["b_new_mm"].to_numpy(dtype=float)
        lines.append(f"pooled: n = {len(b)}")
        lines.append(f"  B_new mean = {b.mean():.3f} mm")
        lines.append(f"  SD         = {b.std(ddof=1):.3f} mm")
        lines.append(
            f"  95% CI     = {b.mean() - ci95(b):.3f} .. {b.mean() + ci95(b):.3f} mm"
        )
        lines.append(f"  min / max  = {b.min():.3f} / {b.max():.3f} mm")
        lines.append(
            f"\n注意：B_new 以 r = {r_used:.3f} mm 为前提；"
            f"若 r 改为 r_eff，B 按 r_eff/{r_used:.3f} 缩放。"
        )

    text = "\n".join(lines)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"\n写入 {args.out}")


if __name__ == "__main__":
    main()
