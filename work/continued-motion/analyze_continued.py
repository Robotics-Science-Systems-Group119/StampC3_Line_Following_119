"""Analyse the continued-motion deadband capture.

The classification is deliberately the same as analyze_deadband.py:
STALL / TWITCH / CREEP / SUSTAINED, with the late window starting at sample 11
and the same 50 counts/s sustained-speed threshold. That keeps the continued
threshold directly comparable to the starts-from-rest threshold from 3-G.

Usage:
    python -I analyze_continued.py [CSV path]
Default CSV: data/motor_continued_motion.csv next to this script.
"""
import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "data" / "motor_continued_motion.csv"

# Same decision rule as analyze_deadband.py.
THETA_SPEED_CPS = 50.0
LATE_START = 11          # 1-based: late window starts at sample 11
LATE_MOVING_MIN = 5
NULL_MARGIN = 2.0

# 3-G starts-from-rest thresholds (desk, single wheel).
START_THRESHOLD = {
    ("left", "forward"): 45,
    ("left", "reverse"): 35,
    ("right", "forward"): 45,
    ("right", "reverse"): 45,
}


def load(path):
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for key in ("start_pwm", "hold_pwm", "trial_num", "sample_num",
                    "encoder_count", "other_encoder_count"):
            r[key] = int(r[key])
        for key in ("speed_cps", "speed_mm_s", "dt_ms", "time_ms"):
            r[key] = float(r[key])
    return rows


def trial_metrics(samples):
    deltas = [s["speed_cps"] * s["dt_ms"] / 1000.0 for s in samples]
    c_total = sum(deltas)
    late = deltas[LATE_START - 1:]
    late_dt = sum(s["dt_ms"] for s in samples[LATE_START - 1:])
    v_late = (sum(late) / late_dt * 1000.0) if late_dt > 0 else 0.0
    n_late_moving = sum(1 for d in late if abs(d) >= 0.5)
    return {
        "c_total": c_total,
        "v_late": v_late,
        "n_late_moving": n_late_moving,
        "v_mean": c_total / (sum(s["dt_ms"] for s in samples) / 1000.0),
    }


def classify(m, theta_null, theta_speed):
    if abs(m["c_total"]) <= theta_null:
        return "STALL"
    if m["n_late_moving"] == 0:
        return "TWITCH"
    if abs(m["v_late"]) < theta_speed or m["n_late_moving"] < LATE_MOVING_MIN:
        return "CREEP"
    return "SUSTAINED"


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not path.exists():
        print(f"找不到 {path}")
        print("先把 motor_continued_motion.csv 放进 data/，或把路径作为参数。")
        return 1

    rows = load(path)
    print(f"文件     : {path.name}")
    print(f"数据行   : {len(rows)}")
    print(f"列名     : {', '.join(rows[0].keys())}")
    print()

    holds = defaultdict(list)
    spins = {}
    for r in rows:
        key = (r["wheel"], r["direction"], r["hold_pwm"], r["trial_num"])
        if r["phase"] == "spin":
            spins[key] = r
        elif r["phase"] == "hold":
            holds[key].append(r)
    for key in holds:
        holds[key].sort(key=lambda s: s["sample_num"])

    expected = 20
    short = sum(1 for v in holds.values() if len(v) != expected)
    missing_spin = sum(1 for key in holds if key not in spins)
    bad_spin = sum(1 for key, spin in spins.items()
                   if abs(spin["speed_cps"]) < 100.0)
    print("--- 硬校验 ---")
    print(f"hold 轮次数             : {len(holds)}")
    print(f"hold 行数不是 {expected} 的轮次: {short}"
          f"{'  [WARN]' if short else '  [OK]'}")
    print(f"缺少 spin 行的轮次      : {missing_spin}"
          f"{'  [WARN]' if missing_spin else '  [OK]'}")
    print(f"spin 速度 < 100 cps 的轮次: {bad_spin}"
          f"{'  [WARN] 起转失败，该轮排除' if bad_spin else '  [OK]'}")
    print()

    groups = defaultdict(list)
    for key, samples in holds.items():
        wheel, direction, hold_pwm, trial = key
        spin = spins.get(key)
        spin_speed = spin["speed_cps"] if spin else 0.0
        valid = abs(spin_speed) >= 100.0
        groups[(wheel, direction, abs(hold_pwm))].append({
            "valid": valid,
            "spin": spin_speed,
            "metrics": trial_metrics(samples),
        })

    print(f"--- 逐组合、逐档结果（θ_speed = {THETA_SPEED_CPS:.0f} counts/s）---")
    theta_null = NULL_MARGIN
    for wheel, direction in [("left", "forward"), ("left", "reverse"),
                             ("right", "forward"), ("right", "reverse")]:
        print(f"\n===== {wheel}/{direction} =====")
        print(f"{'hold':>4} {'n':>2} {'STALL':>5} {'TWITCH':>6} {'CREEP':>5} "
              f"{'SUST':>4} {'p_sust':>6} {'v_late中位':>10} {'spin中位':>9}")
        levels = sorted(k[2] for k in groups if k[0] == wheel and k[1] == direction)
        for pwm in levels:
            trials = groups[(wheel, direction, pwm)]
            valid = [t for t in trials if t["valid"]]
            cls = [classify(t["metrics"], theta_null, THETA_SPEED_CPS) for t in valid]
            n = len(cls)
            sust = [t for t, c in zip(valid, cls) if c == "SUSTAINED"]
            v_late = statistics.median(t["metrics"]["v_late"] for t in sust) if sust else 0.0
            spin = statistics.median(t["spin"] for t in valid) if valid else 0.0
            print(f"{pwm:>4} {n:>2} {cls.count('STALL'):>5} "
                  f"{cls.count('TWITCH'):>6} {cls.count('CREEP'):>5} "
                  f"{cls.count('SUSTAINED'):>4} "
                  f"{(len(sust) / n if n else 0.0):>6.2f} "
                  f"{v_late:>10.1f} {spin:>9.1f}")

    print("\n--- 起转阈值 vs 持续运动阈值 ---")
    print(f"{'组合':<16} {'3-G起转':>8} {'本次持续':>12} {'变化':>8}")
    for wheel, direction in [("left", "forward"), ("left", "reverse"),
                             ("right", "forward"), ("right", "reverse")]:
        levels = sorted(k[2] for k in groups if k[0] == wheel and k[1] == direction)
        zero, full = [], []
        for pwm in levels:
            trials = [t for t in groups[(wheel, direction, pwm)] if t["valid"]]
            cls = [classify(t["metrics"], theta_null, THETA_SPEED_CPS) for t in trials]
            if cls and all(c == "SUSTAINED" for c in cls):
                full.append(pwm)
            if cls and all(c != "SUSTAINED" for c in cls):
                zero.append(pwm)
        cont = f"({max(zero)}, {min(full)}]" if zero and full else "未分辨"
        start = START_THRESHOLD.get((wheel, direction), "?")
        print(f"{wheel + '/' + direction:<16} {start:>8} {cont:>12} {'':>8}")

    print("\n--- θ_speed 敏感性（持续阈值上界）---")
    print(f"{'θ_speed':>8} {'left/fwd':>10} {'left/rev':>10} "
          f"{'right/fwd':>10} {'right/rev':>10}")
    for theta in (20.0, 50.0, 100.0):
        cells = []
        for wheel, direction in [("left", "forward"), ("left", "reverse"),
                                 ("right", "forward"), ("right", "reverse")]:
            levels = sorted(k[2] for k in groups if k[0] == wheel and k[1] == direction)
            full = []
            for pwm in levels:
                trials = [t for t in groups[(wheel, direction, pwm)] if t["valid"]]
                cls = [classify(t["metrics"], theta_null, theta) for t in trials]
                if cls and all(c == "SUSTAINED" for c in cls):
                    full.append(pwm)
            cells.append(min(full) if full else "-")
        print(f"{theta:>8.0f} {cells[0]:>10} {cells[1]:>10} {cells[2]:>10} {cells[3]:>10}")


if __name__ == "__main__":
    raise SystemExit(main())
