"""Compare the three 30 s DigitalTwin runs (modes 0/1/2) on the new A3 track."""
import csv
import math
from collections import Counter
from pathlib import Path

BASE = Path(r"C:\Users\hbx\AppData\Local\Temp\motor-model-ab-20261109-231733")
RUNS = {
    0: BASE / "mode0" / "CaptureBaseline" / "baseline-30s.csv",
    1: BASE / "mode1" / "CaptureBaseline" / "baseline-30s.csv",
    2: BASE / "mode2" / "CaptureBaseline" / "baseline-30s.csv",
}
TRACK_PERIMETER_MM = 888.4  # centreline estimate from line_track_A3.svg

for mode, path in RUNS.items():
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    times = [int(r["simulation_time_ms"]) for r in rows]
    poses = [(float(r["pose_x_mm"]), float(r["pose_y_mm"]),
              float(r["pose_theta_rad"])) for r in rows]
    modes = Counter(int(r["controller_mode"]) for r in rows)
    speeds_l = [float(r["left_speed_mm_s"]) for r in rows]
    speeds_r = [float(r["right_speed_mm_s"]) for r in rows]
    pwm_l = [float(r["left_pwm"]) for r in rows]
    pwm_r = [float(r["right_pwm"]) for r in rows]

    path_mm = sum(math.hypot(poses[i][0] - poses[i - 1][0],
                             poses[i][1] - poses[i - 1][1])
                  for i in range(1, len(poses)))

    episodes = []
    searching = False
    start = None
    for r in rows:
        m = int(r["controller_mode"])
        if m == 2 and not searching:
            searching = True
            start = int(r["simulation_time_ms"])
        elif m != 2 and searching:
            searching = False
            episodes.append((start, int(r["simulation_time_ms"])))
    if searching:
        episodes.append((start, times[-1]))

    zero_l = sum(1 for v in speeds_l if abs(v) < 1e-9)
    zero_r = sum(1 for v in speeds_r if abs(v) < 1e-9)
    both_zero = sum(1 for a, b in zip(speeds_l, speeds_r)
                    if abs(a) < 1e-9 and abs(b) < 1e-9)

    print(f"===== mode {mode} =====")
    print(f"rows={len(rows)}  time={times[0]}..{times[-1]} ms")
    print("mode counts: " + ", ".join(
        f"{name}={modes.get(code, 0)} ({modes.get(code, 0) * 0.01:.2f} s)"
        for code, name in [(0, "WAITING"), (1, "FOLLOWING"),
                           (2, "SEARCHING"), (3, "STOPPED")]))
    print(f"final pose: x={poses[-1][0]:.4f} mm  y={poses[-1][1]:.4f} mm  "
          f"theta={poses[-1][2]:.4f} rad")
    print(f"path length: {path_mm:.1f} mm  (~{path_mm / TRACK_PERIMETER_MM:.2f} laps)")
    print(f"PWM ranges: left {min(pwm_l):.2f}..{max(pwm_l):.2f}  "
          f"right {min(pwm_r):.2f}..{max(pwm_r):.2f}")
    print(f"speed ranges: left {min(speeds_l):.2f}..{max(speeds_l):.2f} mm/s  "
          f"right {min(speeds_r):.2f}..{max(speeds_r):.2f} mm/s")
    print(f"zero-speed steps: left={zero_l}  right={zero_r}  both={both_zero}")
    print(f"SEARCHING episodes: {len(episodes)}")
    for i, (a, b) in enumerate(episodes, 1):
        print(f"  #{i}: {a}..{b} ms ({(b - a) / 1000:.2f} s)")
    print()
