"""Build data/rotation_check_360.csv from the 26 Nov 360-degree in-place turns.

Run from anywhere:  python3 analysis/check_360.py
Reads  data/rotation_summary.csv (capture log: protractor readings) and the raw
       100 Hz logs data/rotation_trial*_±6.2832_20261126-*.csv
Writes data/rotation_check_360.csv with the same columns as rotation_valid_all.csv.
The prediction these turns test was written beforehand in data/prediction_360.md.
"""
import math
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# Wheel separation the firmware used while logging (mm)
B_USED = 90.0

NOTES = {
    "185403": "first trial after power-up: wheels started 7.0 s after the trial start (normal 1.0 s); "
              "the turn itself was normal, kept (same rule as the 24 Nov run 02:19:54)",
    "185535": "one encoder count on each wheel during the still pre-roll (button press); "
              "turn started on time, kept",
}


# Express a measured turn as the equivalent angle closest to the command
def near(delta_deg, ref_deg):
    return delta_deg + 360.0 * round((ref_deg - delta_deg) / 360.0)


# Describe one raw turn log: timing, wheel lag, net counts, odometry
def trial_metrics(path):
    t = pd.read_csv(path)
    ms = t.sample_time_ms.to_numpy()
    left, right = t.left_encoder_count.to_numpy(), t.right_encoder_count.to_numpy()
    moving = (np.diff(left) != 0) | (np.diff(right) != 0)
    # First sample of sustained motion (three moving samples in a row) and last moving sample
    run = moving[:-2] & moving[1:-1] & moving[2:]
    first = int(np.argmax(run))
    last = int(np.nonzero(moving)[0][-1])
    first_left = first + int(np.argmax(np.diff(left)[first:] != 0))
    first_right = first + int(np.argmax(np.diff(right)[first:] != 0))
    return {
        "motion_time_s": round((ms[last + 1] - ms[first]) / 1000, 2),
        "left_wheel_lag_s": round((ms[first_left] - ms[first_right]) / 1000, 2),
        "left_plus_right_counts": int((left[-1] - left[0]) + (right[-1] - right[0])),
        "odom_centre_shift_mm": round(float(np.hypot(t.odometry_x_mm.iloc[-1] - t.odometry_x_mm.iloc[0],
                                                     t.odometry_y_mm.iloc[-1] - t.odometry_y_mm.iloc[0])), 1),
        "dtheta_odo_rad": float(t.odometry_theta_rad.iloc[-1] - t.odometry_theta_rad.iloc[0]),
    }


def main():
    # Pick the 360-degree turns from the capture log
    log = pd.read_csv(DATA / "rotation_summary.csv", dtype={"saved_at": str})
    log = log[log.file.str.contains("6.2832_20261126")]
    rows = []
    for r in log.itertuples():
        # Turn the two protractor readings into the actual turn
        cmd = math.degrees(r.commanded)
        front = near(r.front_end_deg, cmd)
        back = near(r.back_end_deg - 180.0, cmd)
        actual = (front + back) / 2
        m = trial_metrics(DATA / r.file)
        # Effective separation from odometry and the measured turn
        b_eff = B_USED * m["dtheta_odo_rad"] / math.radians(actual)
        time = r.saved_at.split("-")[1]
        rows.append({
            "date": "20261126", "time": time, "file": r.file, "set": "check_360",
            "direction": "CCW" if cmd > 0 else "CW", "turn_deg": 360,
            "status": "valid" if r.helper_status == "complete" else r.helper_status,
            "front_end_deg": r.front_end_deg, "back_end_deg": r.back_end_deg, "actual_deg": actual,
            "front_back_gap_deg": front - back,
            "odometry_deg_B90": round(math.degrees(m["dtheta_odo_rad"]), 2), "B_eff_mm": round(b_eff, 2),
            "motion_time_s": m["motion_time_s"], "left_plus_right_counts": m["left_plus_right_counts"],
            "odom_centre_shift_mm": m["odom_centre_shift_mm"], "left_wheel_lag_s": m["left_wheel_lag_s"],
            "note": NOTES.get(time, ""),
        })
    # Save the table next to the other rotation tables
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "rotation_check_360.csv", index=False)
    print(out[["time", "direction", "actual_deg", "B_eff_mm", "motion_time_s"]].to_string(index=False))
    print(f"wrote {len(out)} rows to data/rotation_check_360.csv")


if __name__ == "__main__":
    main()
