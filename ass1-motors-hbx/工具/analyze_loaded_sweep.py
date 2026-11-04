"""练习 4-G：负载下的 Gain / 饱和 —— 只用标准库。

读 testLoadedSweep() 打出的 11 列 CSV：

    wheel,direction,PWM,trial_num,sample_num,settled_speed_cps,speed_mm_s,
    dt_ms,time_ms,encoder_count,other_encoder_count

它和练习 4 的格式**逐列相同**，所以同一套聚合逻辑可以直接读两份文件，
把「空载」和「落地负载」放在一张表里比。

用法（从哪个目录运行都行）：

    python analyze_loaded_sweep.py                # 默认读 数据\\motor_loaded_sweep_ground.csv
    python analyze_loaded_sweep.py 别的文件.csv

输出分六段：
    1. 逐档中位速度 + 遍间离散度
    2. 相邻档位增量 → 饱和拐点区间
    3. 线性区拟合 G / c（空载与负载用同一区间、同一方法）
    4. 留出点（100 / 160）预测检验
    5. 稳定期够不够长（首 5 样本 vs 末 5 样本）
    6. 遍间漂移（电池压降 / 升温）
"""

import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

# Windows 控制台默认是 GBK，输出中文/符号会炸。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE = Path(__file__).resolve().parent.parent   # = ass1-motors-hbx/
DATA = BASE / "数据"

LOADED_NAME = "motor_loaded_sweep_ground.csv"
AIRBORNE_NAME = "motor_exercise04_saturation.csv"
GROUND3G_NAME = "motor_exercise03_ground_all.csv"

# 与固件一致：π × 32 / 358.3 = 0.280578 mm/count
MM_PER_COUNT = math.pi * 32.0 / 358.3

# 拟合区间：和练习 4 一样取线性段。低端留 20 个 PWM 的余量，因为负载下
# 40 档可能根本起不来（3-G 已经见过）。
FIT_MIN = 60.0
FIT_MAX = 170.0
# 练习 5 的留出点。它们不参与拟合，只用来做预测检验。
HELD_OUT = (100.0, 160.0)

# 稳态判据：末 5 个样本比首 5 个高出这个百分比以上，就说明 0.6s 稳定期不够。
SETTLE_TOL_PCT = 2.0


def read_rows(path, speed_cols=("settled_speed_cps", "speed_cps")):
    """返回 [dict(wheel, direction, pwm, trial, sample, speed, time), ...]"""
    rows = []
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            return rows
        fields = [f.strip() for f in reader.fieldnames]
        speed_col = next((c for c in fields if c in speed_cols), None)
        if speed_col is None:
            raise SystemExit(f"{path.name} 里找不到速度列（试过 {speed_cols}），"
                             f"实际列名：{fields}")

        for raw in reader:
            try:
                # PWM 在 CSV 里是带符号的（反转行是负数），但 direction 列
                # 已经说明方向了。这里统一取幅值，否则反向那一组会拿到
                # -40..-200 的档位键，拟合窗口和拐点检测会整段漏掉。
                rows.append({
                    "wheel": raw["wheel"].strip(),
                    "direction": raw["direction"].strip(),
                    "pwm": abs(int(round(float(raw["PWM"])))),
                    "trial": int(round(float(raw["trial_num"]))),
                    "sample": int(round(float(raw["sample_num"]))),
                    "speed": float(raw[speed_col]),
                    "time": float(raw.get("time_ms") or 0.0),
                })
            except (ValueError, KeyError, TypeError, AttributeError):
                continue          # 表头行、半截行、坏行
    return rows


def summarize(rows):
    """按 (wheel, direction, PWM) 聚合。

    每轮先取 20 个样本的均值（一个 trial 一个数），再跨遍取中位数。
    用「轮均值的中位数」而不是「所有样本的中位数」，是因为同一轮的 20 个
    样本高度相关，混在一起算会把 n 虚报成 100。
    """
    trials = defaultdict(list)          # (w,d,pwm,trial) -> [(sample, speed)]
    for r in rows:
        trials[(r["wheel"], r["direction"], r["pwm"], r["trial"])].append(
            (r["sample"], r["speed"]))

    cells = defaultdict(list)           # (w,d,pwm) -> [trial_summary, ...]
    for (wheel, direction, pwm, trial), samples in trials.items():
        samples.sort()
        speeds = [s for _, s in samples]
        if not speeds:
            continue
        head = statistics.mean(speeds[:5]) if len(speeds) >= 5 else speeds[0]
        tail = statistics.mean(speeds[-5:]) if len(speeds) >= 5 else speeds[-1]
        cells[(wheel, direction, pwm)].append({
            "trial": trial,
            "mean": statistics.mean(speeds),
            "head": head,
            "tail": tail,
        })

    out = {}
    for key, ts in cells.items():
        means = [t["mean"] for t in ts]
        out[key] = {
            "n": len(means),
            "typical": statistics.median(means),
            "sd": statistics.stdev(means) if len(means) > 1 else 0.0,
            "trials": sorted(ts, key=lambda t: t["trial"]),
        }
    return out


def linear_fit(points):
    """最小二乘 y = G*x + c，返回 (G, c, R^2)。"""
    n = len(points)
    if n < 2:
        return 0.0, 0.0, 0.0
    mx = sum(p[0] for p in points) / n
    my = sum(p[1] for p in points) / n
    sxx = sum((p[0] - mx) ** 2 for p in points)
    if sxx == 0:
        return 0.0, 0.0, 0.0
    b = sum((p[0] - mx) * (p[1] - my) for p in points) / sxx
    a = my - b * mx
    ss_tot = sum((p[1] - my) ** 2 for p in points)
    ss_res = sum((p[1] - (a + b * p[0])) ** 2 for p in points)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return b, a, r2


def fit_and_holdout(summary, wheel, direction, label):
    """在 FIT_MIN..FIT_MAX 内拟合，留出 HELD_OUT 做预测检验。"""
    points = [(pwm, v["typical"]) for (w, d, pwm), v in summary.items()
              if w == wheel and d == direction
              and FIT_MIN <= pwm <= FIT_MAX and float(pwm) not in HELD_OUT]
    missing = [p for p in HELD_OUT
               if (wheel, direction, int(p)) not in summary]
    if len(points) < 3:
        print(f"  {label}: 拟合点不足（{len(points)} 个），跳过")
        return None
    g, c, r2 = linear_fit(points)

    resid = [(pwm, value - (g * pwm + c)) for pwm, value in points]
    resid_pct = [r / (g * pwm + c) * 100.0 for pwm, r in resid]
    print(f"  {label}: G = {g:.3f} cps/PWM   c = {c:+.2f} cps   "
          f"R2 = {r2:.6f}   n = {len(points)}")
    print(f"      拟合区残余: {min(resid_pct):+.2f}% ~ {max(resid_pct):+.2f}%")

    if missing:
        print(f"      留出点: {missing} 不在文件里（试跑模式？）")
    for pwm in HELD_OUT:
        key = (wheel, direction, int(pwm))
        if key not in summary:
            continue
        measured = summary[key]["typical"]
        predicted = g * pwm + c
        sd = summary[key]["sd"]
        ratio = (measured - predicted) / sd if sd > 0 else float("nan")
        print(f"      PWM {int(pwm):>3}: 预测 {predicted:8.1f}  实测 {measured:8.1f}  "
              f"误差 {measured - predicted:+7.1f}  SD {sd:5.1f}  "
              f"误差/SD {ratio:+.2f}")
    return g, c, r2


def body_translation(loaded):
    """双轮反向的理想稳态是纯自转：两只轮子速度大小相等、方向相反，
    车身平移 v_body = (v_left + v_right) / 2 应当为 0。

    它不为 0 只有两种可能：车身真的在平移，或者某只轮子打滑、编码器读数
    已经不再代表地面速度。两种都意味着这一档不能按"纯自转负载"解释。
    """
    print("--- 自转是否真的原地：v_body = (v_left + v_right) / 2 ---")
    print("  极性 0 = 左正/右反；极性 1 = 左反/右正。理想纯自转应为 0。")
    print(f"  {'PWM':>4}{'极性0':>10}{'极性1':>10}{'mm/s 0':>10}{'mm/s 1':>10}")

    worst = 0.0
    for pwm in sorted({key[2] for key in loaded}):
        lf = loaded.get(("left", "forward", pwm))
        rr = loaded.get(("right", "reverse", pwm))
        lr = loaded.get(("left", "reverse", pwm))
        rf = loaded.get(("right", "forward", pwm))
        if None in (lf, rr, lr, rf):
            continue
        v0 = (lf["typical"] + rr["typical"]) / 2.0
        v1 = (lr["typical"] + rf["typical"]) / 2.0
        worst = max(worst, abs(v0) * MM_PER_COUNT, abs(v1) * MM_PER_COUNT)
        print(f"  {pwm:>4}{v0:>+10.0f}{v1:>+10.0f}"
              f"{v0 * MM_PER_COUNT:>10.1f}{v1 * MM_PER_COUNT:>10.1f}")

    print(f"  最大 |v_body| = {worst:.1f} mm/s。理想自转应为 0；"
          f"超过约 10 mm/s 的档位要按「平移或打滑」单独交代。")
    print()


def print_table(summary, combos, title):
    print(title)
    pwms = sorted({pwm for (_, _, pwm) in summary})
    header = "  PWM " + "".join(f"{w[:1]}/{d[:3]:<3}" for w, d in combos)
    print(header)
    for pwm in pwms:
        cells = []
        for combo in combos:
            v = summary.get((combo[0], combo[1], pwm))
            cells.append(f"{v['typical']:>8.0f}" if v else "       -")
        print(f"  {pwm:>4} " + "".join(cells))
    print()


def knee_interval(summary, wheel, direction):
    """相邻档位增量掉到基线 25% 以下、且下一档继续低，才判饱和。"""
    pwms = sorted(pwm for (w, d, pwm) in summary
                  if w == wheel and d == direction)
    if len(pwms) < 3:
        return None, []
    speeds = {pwm: summary[(wheel, direction, pwm)]["typical"] for pwm in pwms}
    # 用实际的相邻档位对，不假定步长一定是 10（试跑会改最大档位）。
    deltas = [(pwms[i], pwms[i + 1],
               speeds[pwms[i + 1]] - speeds[pwms[i]])
              for i in range(len(pwms) - 1)]

    baseline_window = [dd for lo, _, dd in deltas if FIT_MIN <= lo <= FIT_MAX]
    if not baseline_window:
        return None, deltas
    baseline = statistics.median(baseline_window)
    if baseline <= 0:
        return None, deltas

    for i, (lo, hi, delta) in enumerate(deltas):
        next_delta = deltas[i + 1][2] if i + 1 < len(deltas) else delta
        if delta < 0.25 * baseline and next_delta < 0.5 * baseline:
            return (lo, hi), deltas
    return None, deltas


def print_deltas(summary, wheel, direction):
    pwms = sorted(pwm for (w, d, pwm) in summary
                  if w == wheel and d == direction)
    speeds = {pwm: summary[(wheel, direction, pwm)]["typical"] for pwm in pwms}
    print(f"  相邻档位增量（{wheel}/{direction}，counts/s）")
    prev = None
    for pwm in pwms:
        if prev is None:
            print(f"    {pwm:>4}  {speeds[pwm]:8.1f}")
        else:
            print(f"    {pwm:>4}  {speeds[pwm]:8.1f}   Δ {speeds[pwm] - speeds[prev]:+8.1f}")
        prev = pwm
    print()


def settle_check(summary):
    """每个 cell 的末 5 样本相对首 5 样本抬升了多少。"""
    worst = []
    for key, v in summary.items():
        for t in v["trials"]:
            if t["head"] <= 0:
                continue
            rise = (t["tail"] - t["head"]) / t["head"] * 100.0
            worst.append((rise, key, t["trial"]))
    if not worst:
        print("  没有可用的稳定期数据。")
        return
    worst.sort()
    rises = [w[0] for w in worst]
    print(f"  末 5 样本 vs 首 5 样本：中位 {statistics.median(rises):+.2f}%，"
          f"范围 {rises[0]:+.1f}% ~ {rises[-1]:+.1f}%")
    bad = [w for w in worst if abs(w[0]) > SETTLE_TOL_PCT]
    print(f"  超过 ±{SETTLE_TOL_PCT}% 的轮次：{len(bad)} / {len(worst)}")
    for rise, (wheel, direction, pwm), trial in bad[:5]:
        print(f"    {wheel}/{direction} PWM {pwm} 第 {trial} 遍: {rise:+.1f}%")
    if len(bad) > 5:
        print("    …")
    print()


def drift_check(summary):
    """把每个 cell 的每遍均值按该 cell 中位数归一，再对会话时间回归。"""
    xs, ys = [], []
    per_cell_spread = []
    for key, v in summary.items():
        if v["n"] < 2 or v["typical"] == 0:
            continue
        means = [t["mean"] for t in v["trials"]]
        per_cell_spread.append((max(means) - min(means)) / v["typical"] * 100.0)
        # 用遍号当时间代理：每遍的会话时刻大致等间隔，且 time_ms 在
        # 重建/截断时可能不可靠。这里只用遍号，不依赖 time_ms。
        for t in v["trials"]:
            xs.append(t["trial"])
            ys.append(t["mean"] / v["typical"])

    if not xs:
        print("  没有足够的遍数做漂移检查。")
        return
    g, c, r2 = linear_fit(list(zip(xs, ys)))
    print(f"  遍间离散（同一档不同遍的最大差 / 中位）："
          f"中位 {statistics.median(per_cell_spread):.2f}%，"
          f"最大 {max(per_cell_spread):.2f}%")
    print(f"  归一速度对遍号的斜率：{g * 100:+.2f}% 每遍  "
          f"(R2 = {r2:.3f}，负值 = 随会话变慢)")
    if abs(g * 100) > 1.0:
        print("  ⚠️ 每遍变化超过 1%，电池压降/升温可能在伪装成饱和，报告里要交代。")
    print()


def compare_airborne(loaded, airborne):
    """负载 vs 空载，逐档对比（同一聚合方法）。"""
    print("--- 负载 vs 空载（练习 4，左轮正转，counts/s）---")
    print("   PWM    空载    负载    差值    负载/空载")
    rows = []
    for pwm in sorted(p for (w, d, p) in airborne if w == "left" and d == "forward"):
        air = airborne.get(("left", "forward", pwm))
        load = loaded.get(("left", "forward", pwm))
        if not air or not load:
            continue
        ratio = load["typical"] / air["typical"] if air["typical"] else float("nan")
        print(f"  {pwm:>4}  {air['typical']:8.1f} {load['typical']:8.1f} "
              f"{load['typical'] - air['typical']:+8.1f}   {ratio:6.3f}")
        rows.append((pwm, air["typical"], load["typical"], ratio))
    if rows:
        ratios = [r[3] for r in rows if not math.isnan(r[3])]
        print(f"  比值：中位 {statistics.median(ratios):.3f}，"
              f"范围 {min(ratios):.3f} ~ {max(ratios):.3f}")
    print()


def compare_ground3g(loaded, ground):
    """负载双轮 vs 3-G 单轮落地，重叠档 40/50/60。"""
    print("--- 负载 vs 3-G 单轮落地（左轮正转，counts/s）---")
    print("   PWM   3G单轮   双轮落地   差值")
    for pwm in (40, 50, 60):
        a = ground.get(("left", "forward", pwm))
        b = loaded.get(("left", "forward", pwm))
        if not a or not b:
            continue
        print(f"  {pwm:>4}  {a['typical']:8.1f} {b['typical']:10.1f} "
              f"{b['typical'] - a['typical']:+8.1f}")
    print("  （两种落地协议：单轮绕另一轮转 vs 双轮反向自转，负载方向不同，只做定性对照）")
    print()


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else LOADED_NAME
    path = Path(name) if Path(name).is_absolute() else DATA / name

    if not path.exists():
        print(f"找不到 {path}")
        print("先按 练习4G-负载Gain饱和-操作说明.md 跑一轮，把 CSV 抓下来。")
        return 1

    loaded_rows = read_rows(path)
    loaded = summarize(loaded_rows)
    if not loaded:
        print("文件里没有任何可解析的数据行。")
        return 1

    combos = [("left", "forward"), ("left", "reverse"),
              ("right", "forward"), ("right", "reverse")]
    present = [c for c in combos
               if any(k[0] == c[0] and k[1] == c[1] for k in loaded)]

    print(f"输入    : {path.name}")
    print(f"数据行  : {len(loaded_rows)}")
    print(f"档位    : {sorted({p for (_, _, p) in loaded})}")
    print(f"每档轮数: {sorted({v['n'] for v in loaded.values()})}")
    print()

    print_table(loaded, present, "--- 逐档中位速度（counts/s，取各遍中位）---")

    body_translation(loaded)

    # 量化地板：50ms 下 1 个计数
    print(f"量化台阶：50 ms 采样下 1 count = {1000.0 / 50.0:.0f} counts/s "
          f"= {1000.0 / 50.0 * MM_PER_COUNT:.2f} mm/s")
    print()

    print("--- 饱和拐点（相邻档位增量）---")
    for wheel, direction in present:
        interval, _ = knee_interval(loaded, wheel, direction)
        if interval:
            print(f"  {wheel}/{direction}: 拐点区间 = ({interval[0]}, {interval[1]}]")
        else:
            print(f"  {wheel}/{direction}: 在测试范围内未分辨出持续变平")
    print()
    for wheel, direction in present:
        print_deltas(loaded, wheel, direction)

    print(f"--- 线性区拟合（{int(FIT_MIN)}–{int(FIT_MAX)}，留出 {int(HELD_OUT[0])}/{int(HELD_OUT[1])}）---")
    for wheel, direction in present:
        fit_and_holdout(loaded, wheel, direction, f"{wheel}/{direction}")
    print()

    # 空载对照：同一区间、同一方法。拿空载文件本身来跑时跳过，否则整张表
    # 都是 1.000，看着像结论其实什么都没测。
    air_path = DATA / AIRBORNE_NAME
    if air_path.resolve() == path.resolve():
        print("（输入就是空载文件，跳过空载对照）\n")
    elif air_path.exists():
        airborne = summarize(read_rows(air_path))
        print(f"--- 空载对照（{AIRBORNE_NAME}，同一区间同一方法）---")
        fit_and_holdout(airborne, "left", "forward", "空载 左/正")
        print()
        compare_airborne(loaded, airborne)
    else:
        print(f"（找不到 {AIRBORNE_NAME}，跳过空载对比）\n")

    g3_path = DATA / GROUND3G_NAME
    if g3_path.exists():
        compare_ground3g(loaded, summarize(read_rows(g3_path)))
    else:
        print(f"（找不到 {GROUND3G_NAME}，跳过 3-G 交叉验证）\n")

    print("--- 稳定期是否够长（0.6 s 的运行段有没有漏进均值）---")
    settle_check(loaded)

    print("--- 遍间漂移（电池压降 / 升温）---")
    drift_check(loaded)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
