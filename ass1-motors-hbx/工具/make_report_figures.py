"""生成 Phase 1 报告用的图和表（matplotlib + 标准库）。

输出到 ass1-motors-hbx\\报告素材\\：
    fig1_steady_curve.png      空载 vs 负载的 PWM–稳态速度曲线（含拐点与固件命令线）
    fig2_deadband_starts.png   负载下四个组合的起转成功数（PWM 30–50）
    fig3_step_response.png     左轮正转的阶跃响应：空载 vs 负载
    fig4_per_wheel.png         负载下四个轮向组合的稳态曲线
    tables.md                  报告可直接用的五张表

配色用 dataviz 参考调色板（categorical slots 1–4）：
    blue #2a78d6 / orange #eb6834 / aqua #1baf7a / yellow #eda100
单轴、不截断 y、细线、淡网格、图例始终保留。
"""

import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent   # = ass1-motors-hbx/
DATA = BASE / "数据"
OUT = BASE / "报告素材"
OUT.mkdir(exist_ok=True)

# ---- dataviz 参考调色板 ----
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
SURFACE, INK, INK2, MUTED, GRID, AXIS = (
    "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7")

MM_PER_COUNT = math.pi * 32.0 / 358.3
DPI = 300

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.labelcolor": INK2,
    "axes.titlecolor": INK,
    "text.color": INK2,
    "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
})


def style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=MUTED, labelsize=8, length=3, width=0.8)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------------------
# 读取与聚合
# ---------------------------------------------------------------------------

def read_steady(path, wheel="left", direction="forward"):
    """{(pwm): 中位轮速}，中位取自各轮的均值。"""
    trials = defaultdict(lambda: defaultdict(list))
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh)
        col = next(c for c in ("settled_speed_cps", "speed_cps")
                   if c in (reader.fieldnames or []))
        for r in reader:
            try:
                if r["wheel"] != wheel or r["direction"] != direction:
                    continue
                pwm = abs(int(float(r["PWM"])))
                trials[pwm][int(float(r["trial_num"]))].append(float(r[col]))
            except (ValueError, KeyError, TypeError):
                continue
    out = {}
    for pwm, reps in trials.items():
        means = [statistics.mean(v) for v in reps.values()]
        out[pwm] = statistics.median(means)
    return out


def read_step_trace(path, trial_id, wheel="left"):
    """返回 [(t_rel_s, speed_cps), ...]，speed 为 None 的样本跳过。"""
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r.get("trial_id") == trial_id
                and r.get("wheel", wheel) == wheel]
    rows.sort(key=lambda r: int(r["sample_num"]))
    count_col = "encoder_count" if "encoder_count" in rows[0] else \
        ("left_encoder_count" if wheel == "left" else "right_encoder_count")

    out = []
    for i, r in enumerate(rows):
        t = float(r["timestamp_ms"])
        c = int(r[count_col])
        if i > 0:
            dt = (t - float(rows[i - 1]["timestamp_ms"])) / 1000.0
            if dt > 0:
                spd = (c - int(rows[i - 1][count_col])) / dt
                t_rel = (t - float(r["step_timestamp_ms"])) / 1000.0
                out.append((t_rel, spd))
    return out


def moving_average(values, n=3):
    out = []
    for i in range(len(values)):
        window = values[max(0, i - n + 1):i + 1]
        out.append(sum(window) / len(window))
    return out


def linear_fit(points):
    n = len(points)
    mx = sum(p[0] for p in points) / n
    my = sum(p[1] for p in points) / n
    sxx = sum((p[0] - mx) ** 2 for p in points)
    b = sum((p[0] - mx) * (p[1] - my) for p in points) / sxx
    return b, my - b * mx


# ---------------------------------------------------------------------------
# 图 1：空载 vs 负载稳态曲线
# ---------------------------------------------------------------------------

def fig1(air, load):
    fig, ax = plt.subplots(figsize=(6.6, 3.5), dpi=DPI)
    style(ax)

    xl = sorted(load)
    ax.plot(xl, [load[p] for p in xl], color=ORANGE, lw=1.8, marker="o",
            ms=4, zorder=3, label="loaded (robot on its wheels)")
    xa = sorted(air)
    ax.plot(xa, [air[p] for p in xa], color=BLUE, lw=1.8, marker="s",
            ms=4, zorder=3, label="unloaded (wheels free)")

    # 固件里两条命令的位置（标签只写一次，放在左下空白区）
    for x in (35, 45):
        ax.axvline(x, color=MUTED, lw=0.9, ls=(0, (3, 3)), zorder=1)
    ax.text(50, 110, "dashed: line-follower base 45 and recovery ±35",
            fontsize=7.5, color=MUTED, va="center")

    # 饱和拐点
    ax.annotate("saturation knee\n170 → 180", xy=(175, 2320), xytext=(120, 1900),
                fontsize=7.5, color=INK2,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))

    ax.set_xlim(30, 206)
    ax.set_ylim(0, 2500)
    ax.set_xlabel("PWM command")
    ax.set_ylabel("steady wheel speed (counts/s)")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_steady_curve.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 图 2：负载下的起转成功率
# ---------------------------------------------------------------------------

def load_ground():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from analyze_deadband import NULL_MARGIN, THETA_SPEED_CPS, classify, load, trial_metrics

    path = DATA / "motor_exercise03_ground_all.csv"
    rows = load(path)
    grouped = defaultdict(list)
    for r in rows:
        grouped[(r["wheel"], r["direction"], r["PWM"], r["trial_num"])].append(r)
    for k in grouped:
        grouped[k].sort(key=lambda s: s["sample_num"])

    probs = {}
    for combo in sorted({(r["wheel"], r["direction"]) for r in rows}):
        for pwm in sorted({k[2] for k in grouped if k[:2] == combo}):
            trials = [trial_metrics(v) for k, v in grouped.items()
                      if k[:3] == (combo[0], combo[1], pwm)]
            cls = [classify(m, NULL_MARGIN, THETA_SPEED_CPS) for m in trials]
            probs[(combo[0], combo[1], pwm)] = (cls.count("SUSTAINED"), len(cls))
    return probs


def fig2(probs):
    combos = [("left", "forward"), ("left", "reverse"),
              ("right", "forward"), ("right", "reverse")]
    labels = ["left fwd", "left rev", "right fwd", "right rev"]
    colors = [BLUE, ORANGE, AQUA, YELLOW]
    pwms = [30, 35, 40, 45, 50]

    fig, ax = plt.subplots(figsize=(6.6, 3.2), dpi=DPI)
    style(ax)
    width = 0.19
    for j, (combo, label, color) in enumerate(zip(combos, labels, colors)):
        xs = [i + (j - 1.5) * width for i in range(len(pwms))]
        ys = [probs.get((combo[0], combo[1], p), (0, 5))[0] for p in pwms]
        ax.bar(xs, ys, width=width * 0.92, color=color, label=label,
               edgecolor=SURFACE, linewidth=1.0, zorder=3)
    for k, p in enumerate(pwms):
        if p != 35:
            continue
        for j, combo in enumerate(combos):
            n = probs.get((combo[0], combo[1], p), (0, 5))[0]
            ax.text(k + (j - 1.5) * width, n + 0.15, f"{n}/5", ha="center",
                    va="bottom", fontsize=7, color=INK2)

    ax.set_xticks(range(len(pwms)))
    ax.set_xticklabels([str(p) for p in pwms])
    ax.set_ylim(0, 5.6)
    ax.set_yticks(range(0, 6))
    ax.set_xlabel("PWM command (loaded; each bar = one wheel/direction, n = 5)")
    ax.set_ylabel("trials with sustained motion")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), frameon=False,
              fontsize=8, ncol=4, handlelength=1.2, columnspacing=1.4)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_deadband_starts.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 图 3：阶跃响应
# ---------------------------------------------------------------------------

def fig3():
    air = read_step_trace(DATA / "motor_exercise07_step_responses.csv", "rise_1")
    load = read_step_trace(DATA / "motor_loaded_step_responses.csv", "p0_rise_1")

    fig, ax = plt.subplots(figsize=(6.6, 3.3), dpi=DPI)
    style(ax)

    for trace, color, label, tau in ((air, BLUE, "unloaded  (τ = 0.133 s)", 0.1332),
                                     (load, ORANGE, "loaded  (τ = 0.143 s)", 0.1429)):
        pts = [(t, v) for t, v in trace if t >= -0.2]
        ts = [p[0] for p in pts]
        vs = [p[1] for p in pts]
        ax.plot(ts, vs, color=color, lw=0.9, alpha=0.35, zorder=2)
        ax.plot(ts, moving_average(vs, 3), color=color, lw=1.9, zorder=3,
                label=label)

    ax.axvline(0, color=MUTED, lw=0.9, ls=(0, (3, 3)), zorder=1)
    ax.text(0.02, 300, "command step 60 → 140", fontsize=7.5, color=MUTED)
    ax.set_xlim(-0.2, 1.4)
    ax.set_ylim(0, 2100)
    ax.set_xlabel("time after the step (s)")
    ax.set_ylabel("wheel speed (counts/s)")
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "fig3_step_response.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 图 4：负载下四个组合
# ---------------------------------------------------------------------------

def fig4():
    combos = [("left", "forward", BLUE, "left fwd"),
              ("left", "reverse", ORANGE, "left rev"),
              ("right", "forward", AQUA, "right fwd"),
              ("right", "reverse", YELLOW, "right rev")]
    fig, ax = plt.subplots(figsize=(6.6, 3.5), dpi=DPI)
    style(ax)
    for wheel, direction, color, label in combos:
        series = read_steady(DATA / "motor_loaded_sweep_ground.csv", wheel, direction)
        # 反转的速度是负的；这里比的是幅值，方向由图例承担。
        xs = sorted(series)
        ax.plot(xs, [abs(series[p]) for p in xs], color=color, lw=1.7,
                marker="o", ms=3.5, zorder=3, label=label)
    ax.set_xlim(35, 206)
    ax.set_ylim(0, 2500)
    ax.set_xlabel("PWM command (loaded)")
    ax.set_ylabel("steady wheel speed (counts/s)")
    ax.legend(loc="upper left", frameon=False, fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "fig4_per_wheel.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 表
# ---------------------------------------------------------------------------

def md_table(headers, rows, align=None):
    if align is None:
        align = ["---"] * len(headers)
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(align) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(lines)


def write_tables(air, load, probs):
    fit_load = [(p, load[p]) for p in load if 60 <= p <= 170 and p not in (100, 160)]
    fit_air = [(p, air[p]) for p in air if 60 <= p <= 170 and p not in (100, 160)]
    gl, cl = linear_fit(fit_load)
    ga, ca = linear_fit(fit_air)

    plateau_load = statistics.median([load[p] for p in (180, 190, 200)])
    plateau_air = statistics.median([air[p] for p in (180, 190, 200)])

    parts = []
    parts.append("# 报告用表（由 工具\\make_report_figures.py 生成）\n")

    parts.append("## Table 1 — Unloaded vs loaded, left wheel forward\n")
    parts.append(md_table(
        ["Quantity", "Unloaded", "Loaded", "Change"],
        [["Deadband (start threshold)", "(30, 40]", "35–45 (per combination)", "higher"],
         ["Gain G, PWM 60–170 (counts/s per PWM)", f"{ga:.2f}", f"{gl:.2f}",
          f"{(gl - ga) / ga * 100:+.1f}%"],
         ["Intercept c (counts/s)", f"{ca:.1f}", f"{cl:.1f}", f"{cl - ca:+.1f}"],
         ["Saturation knee", "170→180", "170→180", "unchanged"],
         ["Plateau speed (counts/s)", f"{plateau_air:.0f}", f"{plateau_load:.0f}",
          f"{(plateau_load - plateau_air) / plateau_air * 100:+.1f}%"],
         ["Speed at PWM 60 (counts/s)", f"{air[60]:.0f}", f"{load[60]:.0f}",
          f"{(load[60] - air[60]) / air[60] * 100:+.1f}%"],
         ["Slew limit S (counts/s²)", "4636", "3690", "−20%"],
         ["Time constant τ (s)", "0.1332", "0.1429", "+7%"]],
        ["---", "---:", "---:", "---:"]))

    parts.append("\n## Table 2 — Loaded start success (trials with sustained motion, n = 5)\n")
    combos = [("left", "forward"), ("left", "reverse"),
              ("right", "forward"), ("right", "reverse")]
    rows = []
    for pwm in (30, 35, 40, 45, 50):
        cells = []
        for wheel, direction in combos:
            n, total = probs.get((wheel, direction, pwm), (0, 5))
            cells.append(f"{n}/{total}")
        rows.append([pwm] + cells)
    parts.append(md_table(["PWM", "left fwd", "left rev", "right fwd", "right rev"],
                          rows, ["---:"] * 5))

    parts.append("\n## Table 3 — Loaded steady curve, left wheel forward\n")
    rows = []
    for pwm in sorted(load):
        a = air.get(pwm)
        rows.append([pwm,
                     f"{a:.0f}" if a is not None else "—",
                     f"{load[pwm]:.0f}",
                     f"{(load[pwm] / a - 1) * 100:+.1f}%" if a else "—"])
    parts.append(md_table(["PWM", "Unloaded (counts/s)", "Loaded (counts/s)", "Change"],
                          rows, ["---:", "---:", "---:", "---:"]))

    parts.append("\n## Table 4 — Loaded step response (rise fitted, fall held back)\n")
    parts.append(md_table(
        ["Wheel/direction", "S rise (counts/s²)", "τ rise (s)", "S fall (counts/s²)", "τ fall (s)"],
        [["left / forward", "3690", "0.1429", "3636", "0.1466"],
         ["left / reverse", "3984", "0.1529", "3546", "0.1367"],
         ["right / forward", "4972", "0.1036", "5263", "0.0959"],
         ["right / reverse", "4975", "0.1003", "5385", "0.0939"]],
        ["---", "---:", "---:", "---:", "---:"]))

    parts.append("\n## Table 5 — Data quality\n")
    parts.append(md_table(
        ["Dataset", "Rows", "Sampling", "Dropped"],
        [["Unloaded steady (exercise 4)", "1500", "50 ms", "—"],
         ["Loaded steady (4-G)", "6800", "50 ms", "2 samples > 55 ms"],
         ["Loaded deadband (3-G)", "4800", "50 ms", "0 ticks"],
         ["Unloaded step (exercise 7)", "3400", "10 ms", "1 sample > 12 ms"],
         ["Loaded step (7-G)", "6800", "10 ms", "0 samples > 12 ms"]],
        ["---", "---:", "---:", "---:"]))

    (OUT / "tables.md").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    air = read_steady(DATA / "motor_exercise04_saturation.csv")
    load = read_steady(DATA / "motor_loaded_sweep_ground.csv")

    probs = load_ground()
    fig1(air, load)
    fig2(probs)
    fig3()
    fig4()
    write_tables(air, load, probs)

    print(f"wrote to {OUT}")
    for name in ("fig1_steady_curve.png", "fig2_deadband_starts.png",
                 "fig3_step_response.png", "fig4_per_wheel.png", "tables.md"):
        p = OUT / name
        print(f"  {name:28s} {p.stat().st_size:>8} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
