"""Effective wheel separation from closed laps of the line-following track.

Run from anywhere:  python3 analysis/lap_analysis.py
Reads  data/lap_test/lap_run_*.csv        (WiFi telemetry at 20 Hz, tools/lap_capture.py)
       data/lap_test/lap_run_*_marks.csv  (Enter pressed as the robot crossed START, if recorded)
Writes data/lap_test_summary.csv (one row per run) and data/lap_test_laps.csv (one row per lap).

Idea: after one full anticlockwise lap the robot is back on the same straight, so its true
heading has changed by exactly 360 deg whatever the track shape. Over that lap the right
(outer) wheel travels 2*pi*B further than the left wheel, so
    B_lap = r * (n_R - n_L per lap) / N        (r = 16.21 mm, N = 358.3 counts/rev).
Laps are found from the two straights: on a straight the heading is flat, and the mean of
n_R - n_L along it is the robot's heading along the line (the wobble averages out).
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LAPS = DATA / "lap_test"
# Encoder counts per wheel revolution and the calibrated wheel radius (mm)
N, R = 358.3, 16.21
# Reference separation used only to group straights into laps (mm)
B_REF = 85.0
# Plateau detection: window (mm), flatness (deg per mm), minimum straight length (mm)
WIN_MM, FLAT_DEG_PER_MM, MIN_LEN_MM = 20.0, 0.12, 60.0
# Half-width of the averaging window around each Enter mark (s); START is about 0.3 s before a corner
MARK_HALF_WINDOW_S = 0.2
# A run must contain at least this many complete laps to give a run estimate
MIN_LAPS = 3


# Load one run and keep the line-following part (signal = 1)
def load_run(path):
    d = pd.read_csv(path)
    go = d[d.signal == 1].reset_index(drop=True)
    left, right = go.left_count.to_numpy(float), go.right_count.to_numpy(float)
    go["s_mm"] = 2 * np.pi * R / N * (left + right) / 2
    go["D"] = right - left
    go["heading_ref_deg"] = np.degrees(2 * np.pi * R / N * go.D / B_REF)
    go["recovery"] = (go.left_pwm == -35) & (go.right_pwm == 35)
    return d, go


# Find straights: long stretches where heading is flat against distance driven
def find_straights(go):
    s, h = go.s_mm.to_numpy(), go.heading_ref_deg.to_numpy()
    slope = np.full(len(s), np.nan)
    for i in range(len(s)):
        lo = np.searchsorted(s, s[i] - WIN_MM)
        hi = np.searchsorted(s, s[i] + WIN_MM, side="right") - 1
        if hi > lo and s[hi] - s[lo] > WIN_MM:
            slope[i] = (h[hi] - h[lo]) / (s[hi] - s[lo])
    flat = (np.abs(slope) < FLAT_DEG_PER_MM) & ~go.recovery.to_numpy()
    rows, i = [], 0
    while i < len(s):
        if not flat[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(s) and flat[j + 1]:
            j += 1
        if s[j] - s[i] >= MIN_LEN_MM:
            seg = go.iloc[i:j + 1]
            rows.append({"i0": i, "i1": j, "s0_mm": s[i], "s1_mm": s[j], "host_t0": seg.host_time_s.iloc[0],
                         "D_mean": seg.D.mean(), "heading_ref_deg": seg.heading_ref_deg.mean()})
        i = j + 1
    p = pd.DataFrame(rows)
    if p.empty:
        return p
    # Group into half laps: straight A, straight B, A one lap later, ...
    half = (p.heading_ref_deg - p.heading_ref_deg.iloc[0]) / 180.0
    p["half"] = np.round(half).astype(int)
    p = p[np.abs(half - p.half) < 1 / 6].copy()
    p["straight"] = np.where(p.half % 2 == 0, "A", "B")
    p["lap"] = p.half // 2
    return p.reset_index(drop=True)


# Fit one count difference per lap shared by both straights; B = r * slope / N
def fit_run(p):
    x = np.column_stack([(p.straight == "A"), (p.straight == "B"), p.lap]).astype(float)
    beta, *_ = np.linalg.lstsq(x, p.D_mean.to_numpy(), rcond=None)
    resid = p.D_mean.to_numpy() - x @ beta
    dof = len(p) - 3
    se = np.sqrt(resid @ resid / dof * np.linalg.inv(x.T @ x)[2, 2]) if dof > 0 else np.nan
    half = stats.t.ppf(0.975, dof) * se if dof > 0 else np.nan
    return R * beta[2] / N, R * half / N


# One B per complete lap: same straight, consecutive laps
def per_lap(p):
    out = []
    for name, q in p.groupby("straight"):
        q = q.sort_values("lap")
        for a, b in zip(q.itertuples(), q.iloc[1:].itertuples()):
            if b.lap - a.lap == 1:
                out.append({"method": f"plateau_straight_{name}", "lap": a.lap + 1, "B_mm": R * (b.D_mean - a.D_mean) / N})
    return out


# Count difference averaged around each Enter mark, then one B per marked lap
def mark_laps(d, marks, half_window):
    t, D = d.host_time_s.to_numpy(), (d.right_count - d.left_count).to_numpy(float)
    level = np.array([D[(t >= m - half_window) & (t <= m + half_window)].mean() for m in marks.host_time_s])
    return R * np.diff(level) / N, R * (level[-1] - level[0]) / N / (len(level) - 1)


def main():
    runs, laps = [], []
    for path in sorted(LAPS.glob("lap_run_*.csv")):
        if path.stem.endswith("_marks"):
            continue
        d, go = load_run(path)
        row = {"file": path.name, "started": path.stem.split("-")[-1][:4], "following_s": round(len(go) * 0.05, 1)}
        marks_path = path.with_name(path.stem + "_marks.csv")
        marks = pd.read_csv(marks_path) if marks_path.exists() else None
        row["n_marks"] = 0 if marks is None else len(marks)
        # Runs where the robot never followed the line
        if go.empty:
            row.update(status="not used", reason="robot never started line following (signal 0 throughout, motors off)")
            runs.append(row)
            continue
        p = find_straights(go)
        complete = int(p.lap.max() - p.lap.min()) if not p.empty else 0
        row["laps_complete"] = complete
        lap_rows = per_lap(p)
        for lr in lap_rows:
            laps.append({"file": path.name, **lr})
        if complete < MIN_LAPS:
            row.update(status="not used", reason=f"stopped after {row['following_s']} s; only {complete} complete lap(s)")
            runs.append(row)
            continue
        # Run estimate from the straights, and from the Enter marks when recorded
        b, ci = fit_run(p)
        vals = np.array([lr["B_mm"] for lr in lap_rows])
        row.update(status="valid", reason="", B_plateau_mm=round(b, 2), B_plateau_ci95_mm=round(ci, 2),
                   per_lap_sd_mm=round(vals.std(ddof=1), 2), n_lap_values=len(vals),
                   straights=len(p))
        if marks is not None and len(marks) >= 2:
            per, span = mark_laps(d, marks, MARK_HALF_WINDOW_S)
            _, span04 = mark_laps(d, marks, 0.4)
            row.update(B_marks_mm=round(span, 2), B_marks_window04_mm=round(span04, 2))
            for k, v in enumerate(per, 1):
                laps.append({"file": path.name, "method": "enter_marks", "lap": k, "B_mm": v})
        runs.append(row)
    runs, laps = pd.DataFrame(runs), pd.DataFrame(laps)
    for col in ("laps_complete", "n_lap_values", "straights"):
        runs[col] = runs[col].astype("Int64")
    laps["B_mm"] = laps.B_mm.round(2)
    runs.to_csv(DATA / "lap_test_summary.csv", index=False)
    laps.to_csv(DATA / "lap_test_laps.csv", index=False)
    # Pooled estimate over the valid runs, weighted by complete laps
    ok = runs[runs.status == "valid"]
    pooled = np.average(ok.B_plateau_mm, weights=ok.laps_complete)
    print(runs.to_string(index=False))
    print(f"pooled B_lap = {pooled:.2f} mm over {int(ok.laps_complete.sum())} laps in {len(ok)} runs")


if __name__ == "__main__":
    main()
