"""练习 7-G：负载下的阶跃响应 —— 拟合 S 与 τ，并做上升/下降不对称检验。

数据和练习 7 的判据完全一致（三个候选：instantaneous / slew / first_order_lag，
MAE 定义、med(ω0)、med(ω∞) 都照 `analyze_step_response.py`），但：

  · 双轮反向驱动，每行同时带两只轮子的计数
  · 上升轮次 split = "fit"，下降轮次 split = "held back"（不参与任何拟合）
  · 两只轮子、两个转向各自成一组

拟合只用 `fit` 轮次，然后冻结参数去预测 `held back` 轮次。
下降段另外单独拟合一次，用来看上升和下降是否对称。

只用标准库。
"""

import csv
import importlib.util
import statistics
import sys
from collections import defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE = Path(__file__).resolve().parent.parent   # = ass1-motors-hbx/
DATA = BASE / "数据"
CSV_NAME = "motor_loaded_step_responses.csv"

TOOL = Path(__file__).resolve().parent / "analyze_step_response.py"
_spec = importlib.util.spec_from_file_location("step", TOOL)
step = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(step)

# 空载（练习 7）的结果，用来做对照
AIRBORNE_RISE = {"S": 4636.0, "tau": 0.1332}
AIRBORNE_FALL = {"S": 4072.0, "tau": 0.1157}

# 10ms 采样下 1 个计数 = 100 counts/s，舍入误差 ±50 均匀分布。
FLOOR_MAE = 25.0


def load(path):
    """返回 {(trial_id, wheel): [rec, ...]}，rec 的字段和练习 7 一样。"""
    trials = defaultdict(list)
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            try:
                trials[r["trial_id"]].append(r)
            except (KeyError, TypeError):
                continue

    out = {}
    for tid, rs in trials.items():
        rs.sort(key=lambda r: int(r["sample_num"]))
        for wheel, count_col in (("left", "left_encoder_count"),
                                 ("right", "right_encoder_count")):
            recs = []
            for i, r in enumerate(rs):
                t = float(r["timestamp_ms"])
                c = int(r[count_col])
                if i == 0:
                    spd = None
                else:
                    dt = (t - float(rs[i - 1]["timestamp_ms"])) / 1000.0
                    spd = ((c - int(rs[i - 1][count_col])) / dt) if dt > 0 else None
                recs.append({
                    "t": t,
                    "elapsed": (t - float(r["step_timestamp_ms"])) / 1000.0,
                    "phase": r["phase"],
                    "split": r["split"],
                    "pwm": int(r[count_col.replace("_encoder_count", "_pwm")]),
                    "count": c,
                    "speed": spd,
                })
            out[(tid, wheel)] = recs
    return out


def cell_of(trial_id, wheel):
    """trial_id 形如 p0_rise_1 / p1_fall_3；p0 = 左正右反，p1 = 镜像。"""
    polarity = int(trial_id[1])
    if wheel == "left":
        direction = "forward" if polarity == 0 else "reverse"
    else:
        direction = "reverse" if polarity == 0 else "forward"
    rising = "_rise_" in trial_id
    return (wheel, direction, "fit" if rising else "held back")


def fit_cell(recs_list):
    """对一个 cell 的所有轮次分别拟合，返回每轮的 S / τ。"""
    S, tau = [], []
    for recs in recs_list:
        w0 = step.med_speed(recs, "initial_hold")
        w_inf = step.med_speed(recs, "final_hold")
        if w0 != w0 or w_inf != w_inf or abs(w_inf - w0) < 1.0:
            continue
        S.append(step.fit_one(recs, "slew_rate", 50.0, 20000.0))
        tau.append(step.fit_one(recs, "first_order_lag", 0.005, 1.0))
    return S, tau


def mae_avg(recs_list, S, tau):
    """用冻结的 S / τ 预测一组轮次，返回三个候选的平均 MAE。"""
    tot = defaultdict(float)
    n = 0
    for recs in recs_list:
        w0 = step.med_speed(recs, "initial_hold")
        w_inf = step.med_speed(recs, "final_hold")
        if w0 != w0 or w_inf != w_inf:
            continue
        cs = step.candidates(recs, w0, w_inf, S, tau)
        for k in cs:
            tot[k] += step.mae_for(recs, cs[k])
        n += 1
    return {k: v / n for k, v in tot.items()} if n else {}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else CSV_NAME
    path = Path(name) if Path(name).is_absolute() else DATA / name
    if not path.exists():
        print(f"找不到 {path}")
        print("先按说明跑一轮 7-G。")
        return 1

    data = load(path)
    # 一个 cell = 一只轮子 + 一个方向，里面同时装 fit（上升）和 held back（下降）。
    cells = defaultdict(lambda: {"fit": [], "held back": []})
    for (tid, wheel), recs in data.items():
        wheel_name, direction, split = cell_of(tid, wheel)
        cells[(wheel_name, direction)][split].append(recs)

    print(f"输入   : {path.name}")
    print(f"轮次   : {len({tid for tid, _w in data})} 个 trial × 2 只轮子")
    print()

    # ---- 每轮的稳态速度 ----
    print("=" * 74)
    print("每轮稳态（median 取 ω0 / ω∞，counts/s）")
    print("=" * 74)
    print(f"{'trial':>10} {'wheel':>6} {'PWM':>5} {'ω0':>9} {'ω∞':>9} {'Δ':>9} {'split':>10}")
    for (tid, wheel) in sorted(data):
        recs = data[(tid, wheel)]
        w0 = step.med_speed(recs, "initial_hold")
        w_inf = step.med_speed(recs, "final_hold")
        cell = cell_of(tid, wheel)
        print(f"{tid:>10} {wheel:>6} {recs[0]['pwm']:>5} {w0:9.1f} {w_inf:9.1f} "
              f"{w_inf - w0:+9.1f} {cell[2]:>10}")
    print()

    # ---- 每个 cell 拟合（只用上升） ----
    print("=" * 74)
    print("只用上升（split = fit）拟合 S 与 τ")
    print("=" * 74)
    print(f"{'wheel/dir':>16} {'S 上升':>10} {'τ 上升':>8} {'S 下降*':>10} {'τ 下降*':>8}")
    fitted = {}
    fall_fit = {}
    for cell in sorted(cells):
        rises = cells[cell]["fit"]
        falls = cells[cell]["held back"]
        S_r, tau_r = fit_cell(rises)
        S_f, tau_f = fit_cell(falls)
        fitted[cell] = (statistics.median(S_r) if S_r else float("nan"),
                        statistics.median(tau_r) if tau_r else float("nan"))
        fall_fit[cell] = (statistics.median(S_f) if S_f else float("nan"),
                          statistics.median(tau_f) if tau_f else float("nan"))
        label = f"{cell[0]}/{cell[1]}"
        print(f"{label:>16} {fitted[cell][0]:>10.0f} {fitted[cell][1]:>8.4f} "
              f"{fall_fit[cell][0]:>10.0f} {fall_fit[cell][1]:>8.4f}")
    print("  * 下降段的拟合只用来看对称性，不是留出检验")
    print()

    # ---- 留出检验：上升拟合的 S/τ 去预测下降 ----
    print("=" * 74)
    print("留出检验：上升段拟合的 S / τ 冻结，去预测下降轮次（MAE, counts/s）")
    print("=" * 74)
    print(f"{'wheel/dir':>16} {'instant':>9} {'slew':>9} {'lag':>9} {'最好':>8}")
    for cell in sorted(cells):
        S, tau = fitted[cell]
        if S != S or tau != tau:
            print(f"{cell[0]}/{cell[1]:<16}   数据不足")
            continue
        avg = mae_avg(cells[cell]["held back"], S, tau)
        if not avg:
            continue
        best = min(avg, key=avg.get)
        print(f"{cell[0] + '/' + cell[1]:>16} {avg['instantaneous']:9.1f} "
              f"{avg['slew_rate']:9.1f} {avg['first_order_lag']:9.1f} {best:>8}")
    print()

    # ---- 与空载对比（只看左轮正转，和练习 7 同轮同方向） ----
    key = ("left", "forward")
    if key in fitted and fitted[key][0] == fitted[key][0]:
        S_r, tau_r = fitted[key]
        S_f, tau_f = fall_fit[key]
        print("=" * 74)
        print("与空载（练习 7）对照 —— 左轮正转")
        print("=" * 74)
        print(f"{'':>10} {'空载':>12} {'负载':>12} {'差':>10}")
        print(f"{'S 上升':>10} {AIRBORNE_RISE['S']:>12.0f} {S_r:>12.0f} "
              f"{(S_r - AIRBORNE_RISE['S']) / AIRBORNE_RISE['S'] * 100:>9.0f}%")
        print(f"{'τ 上升':>10} {AIRBORNE_RISE['tau']:>12.4f} {tau_r:>12.4f} "
              f"{(tau_r - AIRBORNE_RISE['tau']) / AIRBORNE_RISE['tau'] * 100:>9.0f}%")
        print(f"{'S 下降':>10} {AIRBORNE_FALL['S']:>12.0f} {S_f:>12.0f} "
              f"{(S_f - AIRBORNE_FALL['S']) / AIRBORNE_FALL['S'] * 100:>9.0f}%")
        print(f"{'τ 下降':>10} {AIRBORNE_FALL['tau']:>12.4f} {tau_f:>12.4f} "
              f"{(tau_f - AIRBORNE_FALL['tau']) / AIRBORNE_FALL['tau'] * 100:>9.0f}%")
        print()

    # ---- 采集质量 ----
    dts = []
    for recs in data.values():
        for i in range(1, len(recs)):
            dts.append(float(recs[i]["t"]) - float(recs[i - 1]["t"]))
    print("=" * 74)
    print("采集质量")
    print("=" * 74)
    if dts:
        print(f"采样间隔 : 中位 {statistics.median(dts):.1f} ms, 最大 {max(dts):.1f} ms, "
              f"超 12ms 的有 {sum(1 for d in dts if d > 12)} 次 / {len(dts)}")
    print(f"量化地板 : 10ms 下 1 count = 100 counts/s；完美模型 MAE 也只能到 ~{FLOOR_MAE:.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
