"""Reproduce the numbers and figures in the Assessment 1 report.

Run from anywhere:  python3 analysis/make_figures.py   (run analysis/check_360.py and
                    analysis/lap_analysis.py first if their output tables are missing)
Reads  data/rotation_valid_all.csv     (20 in-place turns: 90 deg on 23-24 Nov, 180 deg repeat on 24 Nov)
       data/rotation_exploration.csv   (pilot 180 deg turns, 16 Nov, and two 23 Nov checks)
       data/rotation_check_360.csv     (10 in-place 360 deg turns, 26 Nov: the prediction check)
       data/lap_test_summary.csv       (closed-lap runs, 26 Nov) and data/lap_test/ (raw telemetry)
       data/trial_summary.csv          (straight runs; role == calibration gives r)
Writes figures/fig_angle.pdf|png (B against turn size, model, prediction, lap test),
       figures/fig_lap.pdf|png (how the lap test measures B), figures/fig_b.pdf|png (stages and direction).
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import lap_analysis as lap

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Wheel separation the firmware used while logging every turn (mm) and the calibrated radius
B_USED, R_USED = 90.0, 16.21
INK, INK2, MUTED, GRID, SHADE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#f0efec"
# Categorical colours in fixed order: 90 deg, 180 deg, 360 deg turns
C90, C180, C360 = "#2a78d6", "#eb6834", "#1baf7a"
MM = 1 / 25.4
SIZE = (87.5 * MM, 42 * MM)
if any("Liberation Sans" in f.name for f in font_manager.fontManager.ttflist):
    plt.rcParams["font.family"] = "Liberation Sans"
plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6, "axes.edgecolor": INK2,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.color": INK2,
                     "ytick.color": INK2, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False})


def ci95(x):
    x = np.asarray(x, float)
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return x.mean() - h, x.mean() + h


def summary(name, x):
    lo, hi = ci95(x)
    print(f"{name}: n={len(x)} mean {np.mean(x):.2f} SD {np.std(x, ddof=1):.2f} 95% CI {lo:.2f}-{hi:.2f}")


def welch(name, a, b):
    t, p = stats.ttest_ind(a, b, equal_var=False)
    print(f"{name}: difference {np.mean(a) - np.mean(b):+.2f} mm, Welch t = {t:.2f}, p = {p:.4f}")


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)


# ---- data -------------------------------------------------------------------
fin = pd.read_csv(DATA / "rotation_valid_all.csv", dtype={"date": str, "time": str})
exp = pd.read_csv(DATA / "rotation_exploration.csv", dtype={"date": str, "time": str})
c360 = pd.read_csv(DATA / "rotation_check_360.csv", dtype={"date": str, "time": str})
laps = pd.read_csv(DATA / "lap_test_summary.csv")
tr = pd.read_csv(DATA / "trial_summary.csv")
pilot = exp[exp.date == "20261116"]
b90, b180 = fin[fin.turn_deg == 90], fin[fin.turn_deg == 180]
sel = lambda d, way: d[d.direction == way].B_eff_mm.to_numpy()

# ---- prerequisite: wheel radius -----------------------------------------------
r = tr[tr.role == "calibration"].r_new_mm
summary("r (mm)", r)

# ---- stage 1: direction ---------------------------------------------------------
for name, d in (("pilot 180 (16 Nov)", pilot), ("90 (23-24 Nov)", b90), ("180 repeat (24 Nov)", b180),
                ("360 check (26 Nov)", c360)):
    summary(f"  {name} CCW", sel(d, "CCW"))
    summary(f"  {name} CW ", sel(d, "CW"))
    welch(f"  {name} CCW-CW", sel(d, "CCW"), sel(d, "CW"))

# ---- stage 2: turn size and the hypothesis --------------------------------------
summary("B 90 deg", b90.B_eff_mm)
summary("B 180 deg", b180.B_eff_mm)
welch("90 - 180", b90.B_eff_mm, b180.B_eff_mm)
print(f"  Mann-Whitney p = {stats.mannwhitneyu(b90.B_eff_mm, b180.B_eff_mm).pvalue:.4f}")
summary("B 90 deg, 24 Nov only", b90[b90.date == "20261124"].B_eff_mm)
m90, m180 = b90.B_eff_mm.mean(), b180.B_eff_mm.mean()
se90, se180 = b90.B_eff_mm.std(ddof=1) / np.sqrt(10), b180.B_eff_mm.std(ddof=1) / np.sqrt(10)
# Per-turn loss model B(theta) = B* (1 + delta/theta), fixed by the 90 and 180 deg means
b_star, c = 2 * m180 - m90, 180 * (m90 - m180)
delta = c / b_star
model = lambda th: b_star + c / th
# Prediction for 360 deg written before the test (t-distributed means, fixed seed)
rng = np.random.default_rng(1)
s90 = m90 + stats.t.rvs(9, size=200000, random_state=rng) * se90
s180 = m180 + stats.t.rvs(9, size=200000, random_state=rng) * se180
p360 = 1.5 * s180 - 0.5 * s90
pred_lo, pred_hi = np.percentile(p360, [2.5, 97.5])
print(f"model: B* = {b_star:.2f} mm, delta = {delta:.2f} deg per turn; "
      f"predicted B(360) = {model(360):.2f} mm, 95% interval {pred_lo:.2f}-{pred_hi:.2f} (constant B: {m180:.2f})")

# Reading bias that would be needed to make a constant B look like this
th90, th180 = b90.actual_deg.abs().mean(), b180.actual_deg.abs().mean()
for bias in np.arange(-8, 0.01, 0.1):
    if (th180 + bias) / th180 * th90 / (th90 + bias) <= m90 / m180:
        print(f"a constant reading bias of {bias:.1f} deg would be needed to fake the 90/180 difference")
        break

# ---- stage 3: closed laps of the track ---------------------------------------------
ok = laps[laps.status == "valid"]
b_lap = np.average(ok.B_plateau_mm, weights=ok.laps_complete)
print(f"lap test: runs {ok.B_plateau_mm.tolist()} mm, pooled {b_lap:.2f} mm over {int(ok.laps_complete.sum())} laps; "
      f"Enter marks {ok.B_marks_mm.dropna().tolist()} mm; {b_lap - m180:+.2f} mm against the 180 deg value")

# ---- stage 4: the 360 deg check ------------------------------------------------------
m360 = c360.B_eff_mm.mean()
summary("B 360 deg", c360.B_eff_mm)
se360 = c360.B_eff_mm.std(ddof=1) / np.sqrt(len(c360))
z = (m360 - model(360)) / np.sqrt(((pred_hi - pred_lo) / 3.92) ** 2 + se360 ** 2)
print(f"360 check: observed {m360:.2f} vs predicted {model(360):.2f} ({m360 - model(360):+.2f} mm, z = {z:.2f}); "
      f"inside the interval: {pred_lo <= m360 <= pred_hi}; 360 in-place minus lap = {m360 - b_lap:+.2f} mm")
welch("360 in-place - 180", c360.B_eff_mm, b180.B_eff_mm)
# Weighted fit of the model to all three turn sizes
th = np.array([90.0, 180.0, 360.0])
y = np.array([m90, m180, m360])
w = 1 / np.array([se90, se180, se360]) ** 2
x = np.column_stack([np.ones(3), 1 / th])
beta = np.linalg.solve(x.T @ (w[:, None] * x), x.T @ (w * y))
chi2 = float(((y - x @ beta) ** 2 * w).sum())
print(f"three-size fit: B* = {beta[0]:.2f} mm, delta = {beta[1] / beta[0]:.2f} deg, chi2 = {chi2:.2f} "
      f"(1 dof, p = {1 - stats.chi2.cdf(chi2, 1):.2f})")

# ---- what each B does to one real lap --------------------------------------------------
for label, b in (("nominal", B_USED), ("90 deg", m90), ("180 deg", m180), ("360 deg in place", m360), ("lap", b_lap)):
    print(f"twin with B = {b:.2f} ({label}): one real lap reads {360 * b_lap / b:.1f} deg, "
          f"error {360 * b_lap / b - 360:+.1f} deg per lap")

# ---- Figure: B against turn size --------------------------------------------------------
fig, ax = plt.subplots(figsize=SIZE)
xs = np.linspace(68, 400, 200)
ax.plot([60, 325], [b_star, b_star], color=MUTED, lw=0.6, ls=(0, (1, 1.5)), zorder=1)
ax.text(66, b_star - 0.12, f"B* = {b_star:.1f} mm (no start/stop loss)", color=INK2, fontsize=5.6, ha="left", va="top")
ax.plot(xs, model(xs), color=INK2, lw=0.8, ls=(0, (4, 2)), zorder=2)
ax.add_patch(plt.Rectangle((333, pred_lo), 54, pred_hi - pred_lo, facecolor=SHADE, edgecolor="none", zorder=0))
ax.text(360, pred_hi + 0.06, "predicted before test", color=INK2, fontsize=5.6, ha="center", va="bottom")
ax.plot([300, 392], [m180, m180], color=C180, lw=0.7, ls=(0, (1, 1.2)), zorder=1)
ax.text(298, m180, "constant B", color=INK2, fontsize=5.6, ha="right", va="center")
for d, th_, col in ((b90, 90, C90), (b180, 180, C180), (c360, 360, C360)):
    v = d.B_eff_mm.to_numpy()
    jit = np.linspace(-9, 9, len(v))
    ax.scatter(th_ - 6 + jit, v, s=7, facecolor=col, edgecolor="white", linewidth=0.3, zorder=3)
    lo, hi = ci95(v)
    ax.plot([th_ + 9, th_ + 9], [lo, hi], color=INK, lw=0.8, zorder=4)
    ax.plot([th_ + 5, th_ + 13], [v.mean()] * 2, color=INK, lw=1.2, zorder=4)
ax.errorbar([378], [b_lap], yerr=[[0.02], [0.02]], fmt="D", ms=3.4, mfc=INK, mec=INK, color=INK, lw=0.8, zorder=5)
ax.text(400, b_lap - 0.42, "lap test (line following)", fontsize=5.6, color=INK, ha="right", va="top")
ax.text(205, model(205) + 0.75, "model from\n90° and 180°", color=INK2, fontsize=5.6, ha="left", va="bottom", linespacing=0.95)
ax.set_xlim(60, 402)
ax.set_xticks([90, 180, 360], ["90°", "180°", "360°"])
ax.set_xlabel("Turn per start and stop", fontsize=6.6, color=INK, labelpad=1)
ax.set_ylim(82.5, 92)
ax.set_yticks(range(83, 93, 2))
ax.set_ylabel("Effective separation B (mm)", fontsize=6.6, color=INK)
ax.grid(axis="y", color=GRID, lw=0.5)
ax.set_axisbelow(True)
handles = [Line2D([], [], ls="", marker="o", ms=3.2, mfc=C90, mec="white", mew=0.3, label="90°"),
           Line2D([], [], ls="", marker="o", ms=3.2, mfc=C180, mec="white", mew=0.3, label="180°"),
           Line2D([], [], ls="", marker="o", ms=3.2, mfc=C360, mec="white", mew=0.3, label="360° in place"),
           Line2D([], [], color=INK, lw=1.0, label="mean, 95% CI")]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.55, 1.0), ncol=4, frameon=False, fontsize=6,
           handletextpad=0.2, columnspacing=0.9, handlelength=1.0)
fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.93))
save(fig, "fig_angle")

# ---- Figure: how the lap test measures B --------------------------------------------------
run = DATA / "lap_test" / "lap_run_20261126-175529.csv"
_, go = lap.load_run(run)
p = lap.find_straights(go)
extra = 2 * np.pi * R_USED / 358.3 * go.D.to_numpy()
dist = go.s_mm.to_numpy() / 1000
fig, (a1, a2) = plt.subplots(1, 2, figsize=SIZE, gridspec_kw=dict(width_ratios=[1.25, 1]))
# Show the first three laps so the flat straights are visible
show = dist <= 2.75
a1.plot(dist[show], extra[show], color="#b9b8b2", lw=0.8, zorder=1)
for q in p.itertuples():
    if q.s1_mm / 1000 <= 2.75:
        a1.plot(dist[q.i0:q.i1 + 1], extra[q.i0:q.i1 + 1], color=C90 if q.straight == "A" else C180, lw=2.2,
                solid_capstyle="butt", zorder=2)
pa = p[p.straight == "A"].reset_index(drop=True)
lv = 2 * np.pi * R_USED / 358.3 * pa.D_mean.to_numpy()
xb = 0.55
a1.hlines([lv[1], lv[2]], xb - 0.05, [pa.s1_mm[1] / 1000, pa.s1_mm[2] / 1000], colors=INK2, lw=0.5,
          linestyles=(0, (2, 1.5)), zorder=1)
a1.annotate("", xy=(xb, lv[2]), xytext=(xb, lv[1]), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7))
a1.text(xb - 0.07, (lv[1] + lv[2]) / 2, "one lap\n= 2πB", fontsize=5.8, color=INK,
        va="center", ha="right", linespacing=0.95)
a1.set_xlim(-0.05, 2.8)
a1.set_xlabel("Distance driven (m), first 3 of 8 laps", fontsize=6.4, color=INK, labelpad=1)
a1.set_ylabel("Right − left wheel distance (mm)", fontsize=6.6, color=INK)
a1.grid(color=GRID, lw=0.5)
a1.set_axisbelow(True)
a1.legend(handles=[Line2D([], [], color=C90, lw=2.2, label="straight A"),
                   Line2D([], [], color=C180, lw=2.2, label="straight B")],
          loc="lower right", frameon=False, fontsize=5.8, handlelength=1.2, handletextpad=0.4)
# Rebuild the path from the same wheel counts with two values of B
left = go.left_count.to_numpy(float)
right = go.right_count.to_numpy(float)
dl = np.diff(left, prepend=left[0]) * 2 * np.pi * R_USED / 358.3
dr = np.diff(right, prepend=right[0]) * 2 * np.pi * R_USED / 358.3
lap_no = np.searchsorted(pa.host_t0.to_numpy(), go.host_time_s.to_numpy()) - 1
keep = (lap_no >= 0) & (lap_no < 8)
for b, col, lw, lab in ((m180, "#c9c8c1", 0.6, f"B = {m180:.1f}"), (b_lap, C90, 0.7, f"B = {b_lap:.1f}")):
    dth = (dr - dl) / b
    th_ = np.cumsum(dth)
    ds = (dr + dl) / 2
    px = np.cumsum(ds * np.cos(th_ - dth / 2))
    py = np.cumsum(ds * np.sin(th_ - dth / 2))
    a2.plot(np.where(keep, px, np.nan), np.where(keep, py, np.nan), color=col, lw=lw, label=lab)
# Equal scales, with room above the paths for the label
xy = np.vstack([np.column_stack(l.get_data()) for l in a2.get_lines()])
xy = xy[np.isfinite(xy).all(axis=1)]
(x0, y0), (x1, y1) = xy.min(axis=0), xy.max(axis=0)
a2.set_xlim(x0 - 0.04 * (x1 - x0), x1 + 0.04 * (x1 - x0))
a2.set_ylim(y0 - 0.04 * (y1 - y0), y1 + 0.30 * (y1 - y0))
a2.set_aspect("equal", adjustable="box")
a2.set_xticks([])
a2.set_yticks([])
for sp in a2.spines.values():
    sp.set_visible(False)
a2.legend(loc="lower center", bbox_to_anchor=(0.5, -0.2), frameon=False, fontsize=5.8, ncol=1, handlelength=1.2,
          handletextpad=0.4, labelspacing=0.2)
a2.text(0.5, 1.0, "8 laps rebuilt from\nthe same wheel counts", transform=a2.transAxes, fontsize=5.8,
        color=INK, ha="center", va="top", linespacing=0.95)
fig.tight_layout(pad=0.3, w_pad=0.6)
save(fig, "fig_lap")

# ---- Figure: B per run, stage by stage (exploration of direction) ------------------------
fig, ax = plt.subplots(figsize=SIZE)
stages = [(pilot, C180, False, (0.0, 1.0), "Pilot, 180°\n16 Nov"),
          (b90, C90, True, (2.5, 3.5), "Check, 90°\n23–24 Nov"),
          (b180, C180, True, (5.0, 6.0), "Repeat, 180°\n24 Nov"),
          (c360, C360, True, (7.5, 8.5), "Check, 360°\n26 Nov")]
ax.axvspan(-0.55, 1.55, color=SHADE, lw=0, zorder=0)
for d, col, filled, xs_, label in stages:
    means = []
    for x0, way in zip(xs_, ("CCW", "CW")):
        v = sel(d, way)
        jit = np.linspace(-0.17, 0.17, len(v))
        ax.scatter(x0 - 0.08 + jit, v, s=10, zorder=3,
                   facecolor=col if filled else "white", edgecolor=col if not filled else "white",
                   linewidth=0.8 if not filled else 0.4)
        lo, hi = ci95(v)
        ax.plot([x0 + 0.24, x0 + 0.24], [lo, hi], color=INK, lw=0.8, zorder=4)
        ax.plot([x0 + 0.16, x0 + 0.32], [v.mean()] * 2, color=INK, lw=1.2, zorder=4)
        means.append(v.mean())
    xc = (xs_[0] + xs_[1]) / 2
    ax.text(xc, 92.25, f"Δ {means[0] - means[1]:+.1f} mm", ha="center", va="top", fontsize=5.8, color=INK2)
    ax.text(xc, -0.15, label, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=5.8, color=INK)
ax.set_xticks([0, 1, 2.5, 3.5, 5, 6, 7.5, 8.5], ["CCW", "CW"] * 4, fontsize=5.8)
ax.tick_params(axis="x", length=0, pad=1.5)
ax.set_xlim(-0.55, 9.1)
ax.set_ylim(82, 92.3)
ax.set_yticks(range(82, 93, 2))
ax.set_ylabel("Effective separation B (mm)", fontsize=6.6, color=INK)
ax.grid(axis="y", color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.text(-0.45, 82.25, "exploration", fontsize=5.8, color=INK2, va="bottom")
fig.tight_layout(pad=0.3)
save(fig, "fig_b")
print("figures written to", OUT)
