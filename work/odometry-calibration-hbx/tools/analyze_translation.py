#!/usr/bin/env python3
"""Summarise straight-line translation trials captured by capture_translation_wifi.py."""

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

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


def main():
    parser = argparse.ArgumentParser(description="Summarise translation trials")
    parser.add_argument("--input", required=True, help="trial_summary.csv")
    parser.add_argument("--r-over-b", type=float, default=0.19145,
                        help="r/B ratio from the rotation calibration (default 0.19145)")
    parser.add_argument("--out", help="optional text output file")
    args = parser.parse_args()

    path = Path(args.input).expanduser()
    if not path.exists():
        raise SystemExit(f"找不到 {path}")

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
    translation = raw[raw["test_name"] == "translation"].copy()
    for column in ("r_new_mm", "dx_est_mm", "dy_est_mm", "d_actual_mm",
                   "dtheta_est_rad", "r_left_used_mm", "r_right_used_mm"):
        translation[column] = pd.to_numeric(translation[column], errors="coerce")

    excluded = translation[translation["helper_status"] != "complete"]
    valid = translation[
        (translation["helper_status"] == "complete")
        & translation["r_new_mm"].notna()
        & translation["d_actual_mm"].notna()
    ].copy()

    lines = []
    lines.append(f"input: {path}")
    lines.append(f"translation rows: {len(translation)}")
    lines.append(f"excluded (helper status): {len(excluded)}")
    lines.append(f"valid with r_new: {len(valid)}")

    if len(excluded) > 0:
        lines.append("\nexcluded rows:")
        for _, row in excluded.iterrows():
            lines.append(
                f"  {row.get('file', '?')} | {row['helper_status']} | {row.get('note', '')}"
            )

    if len(valid) == 0:
        lines.append("\n没有有效数据。")
    else:
        r_used = valid[["r_left_used_mm", "r_right_used_mm"]].mean().mean()
        lines.append(f"r_used: {r_used:.3f} mm")
        lines.append("\nper-trial:")
        for _, row in valid.iterrows():
            lines.append(
                f"  trial {int(row['trial_num']):02d}: dx_est = {row['dx_est_mm']:.2f} mm, "
                f"d_actual = {row['d_actual_mm']:.1f} mm, "
                f"r_new = {row['r_new_mm']:.3f} mm"
            )
        r = valid["r_new_mm"].to_numpy(dtype=float)
        lines.append("\n" + "=" * 50)
        lines.append(f"n = {len(r)}")
        lines.append(f"  r_new mean = {r.mean():.3f} mm")
        lines.append(f"  SD         = {r.std(ddof=1):.3f} mm")
        lines.append(
            f"  95% CI     = {r.mean() - ci95(r):.3f} .. {r.mean() + ci95(r):.3f} mm"
        )
        lines.append(f"  min / max  = {r.min():.3f} / {r.max():.3f} mm")
        lines.append(
            f"  mean dx_est / d_actual = {valid['dx_est_mm'].mean():.2f} / "
            f"{valid['d_actual_mm'].mean():.2f} mm"
        )
        b_eff = r.mean() / args.r_over_b
        lines.append(
            f"\nB_eff = r_new / (r/B)_rotation = {r.mean():.3f} / "
            f"{args.r_over_b:.5f} = {b_eff:.3f} mm"
        )
        lines.append(
            f"注意：r_new 以 r_used = {r_used:.3f} mm 为前提；"
            "旋转标定给出的 r/B 比值在这里用于把 r_new 换成 B_eff。"
        )

    text = "\n".join(lines)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"\n写入 {args.out}")


if __name__ == "__main__":
    main()
