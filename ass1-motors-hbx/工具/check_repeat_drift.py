"""检查「遍与遍之间」有没有漂移 —— 排查电池电量 / 发热的干扰。只用标准库。

为什么这么查：固件把**遍数放在最外层循环**，每一遍都会把 4 个组合 × 13 个档位
完整走一遍。所以同一档位在第 1 遍和第 5 遍之间隔了大约 2.5 分钟。如果电池在
放电过程中电压塌下去，速度会随遍数单调下降；如果只是随机噪声，遍与遍之间
应该没有方向性。

输出三张表：
  1. 每个组合、每个档位在 5 遍里的速度（只看后段窗口）
  2. 各遍的起转成功率（只看临界档 35 / 40）
  3. 每一遍的起始时刻，确认时间跨度

判读方法：
  - 单调下降且幅度 > 量化噪声 → 电池嫌疑
  - 来回跳、无方向性 → 电池不是主要干扰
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

BASE = Path(__file__).resolve().parent.parent   # = ass1-motors-hbx/
DATA = BASE / "数据"
CSV_NAME = "motor_exercise03_ground_all.csv"

LATE_START = 11          # 后段窗口从第几个样本开始（1-based），与 analyze_deadband 一致
THETA_SPEED_CPS = 50.0   # 判定「在动」的速度门槛
MARGINAL = (35, 40)      # 起转率的临界档


def load(path):
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["PWM"] = int(r["PWM"])
        r["trial_num"] = int(r["trial_num"])
        r["sample_num"] = int(r["sample_num"])
        r["speed_cps"] = float(r["speed_cps"])
        r["time_ms"] = int(float(r["time_ms"]))
    return rows


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else CSV_NAME
    path = DATA / Path(name).name if not Path(name).is_absolute() else Path(name)
    if not path.exists():
        print(f"找不到 {path}")
        return 1

    rows = load(path)

    # (组合, PWM, 遍) -> 该轮的样本
    trials = defaultdict(list)
    for r in rows:
        trials[(r["wheel"], r["direction"], r["PWM"], r["trial_num"])].append(r)

    repeats = sorted({k[3] for k in trials})
    combos = sorted({(k[0], k[1]) for k in trials})
    pwms = sorted({k[2] for k in trials})

    def late_speed(samples):
        late = [s for s in samples if s["sample_num"] >= LATE_START]
        return statistics.mean(s["speed_cps"] for s in late) if late else 0.0

    print(f"文件: {path.name}   组合 {len(combos)} 个   遍数 {len(repeats)}   档位 {len(pwms)} 个")
    print()

    # ---- 1. 每组合每档的速度随遍数变化 ----
    print("--- 速度随遍数（后段窗口，counts/s；取绝对值以便正反方向同表比较）---")
    for combo in combos:
        print(f"\n[{combo[0]}/{combo[1]}]")
        header = "  PWM " + "".join(f"{'r'+str(t):>9}" for t in repeats) + f"{'r5/r1':>9}"
        print(header)
        for pwm in pwms:
            vals = []
            for t in repeats:
                s = trials.get((combo[0], combo[1], pwm, t))
                vals.append(abs(late_speed(s)) if s else None)
            shown = "".join(f"{v:>9.0f}" if v is not None else f"{'-':>9}" for v in vals)
            usable = [v for v in vals if v is not None]
            ratio = ""
            if len(usable) >= 2 and usable[0] > 1.0:
                ratio = f"{usable[-1] / usable[0]:>9.2f}"
            print(f"  {pwm:>3} " + shown + ratio)
    print()

    # ---- 2. 临界档的起转率随遍数 ----
    print("--- 临界档起转情况（1 = 后段在动，0 = 没动）---")
    print("  组合              PWM  " + " ".join(f"r{t}" for t in repeats))
    for combo in combos:
        for pwm in MARGINAL:
            cells = []
            for t in repeats:
                s = trials.get((combo[0], combo[1], pwm, t))
                cells.append("-" if s is None else ("1" if abs(late_speed(s)) >= THETA_SPEED_CPS else "0"))
            print(f"  {combo[0]+'/'+combo[1]:<17} {pwm:>3}  " + "  ".join(cells))
    print()

    # ---- 3. 每遍的实际时刻 ----
    print("--- 各遍的时间跨度（机器人毫秒时钟）---")
    for t in repeats:
        ts = [s["time_ms"] for k, v in trials.items() if k[3] == t for s in v]
        print(f"  r{t}: {min(ts)/1000:8.1f}s  → {max(ts)/1000:8.1f}s   （{len(ts)} 个样本）")

    all_ts = [s["time_ms"] for v in trials.values() for s in v]
    print(f"  全程: {min(all_ts)/1000:.1f}s → {max(all_ts)/1000:.1f}s"
          f"  = {(max(all_ts)-min(all_ts))/1000/60:.1f} 分钟")
    print()

    # ---- 4. 一句话判读 ----
    print("--- 判读 ---")
    ratios = []
    for combo in combos:
        for pwm in pwms:
            if pwm < 45:
                continue
            vals = []
            for t in repeats:
                s = trials.get((combo[0], combo[1], pwm, t))
                if s:
                    vals.append(abs(late_speed(s)))
            if len(vals) >= 2 and vals[0] > 1.0:
                ratios.append(vals[-1] / vals[0])
    if ratios:
        ratios.sort()
        med = ratios[len(ratios) // 2]
        print(f"  PWM≥45 的 r5/r1 比值：中位 {med:.2f}，范围 {ratios[0]:.2f}–{ratios[-1]:.2f}（{len(ratios)} 格）")
        if med < 0.90:
            print("  → 后段明显变慢，**电池或发热的嫌疑成立**，需要进一步排查。")
        elif med > 0.98:
            print("  → 没有系统性下降，电池不是主要干扰。")
        else:
            print("  → 有轻微下降，但在 10% 以内，属于可以接受的范围。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
