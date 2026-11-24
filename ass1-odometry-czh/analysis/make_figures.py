"""Reproduce the numbers and figures in the Assessment 1 report.

Run from anywhere:  python3 analysis/make_figures.py
Reads  data/rotation_valid_all.csv     (final 20 in-place turns: 90 deg on 23-24 Nov, 180 deg repeat on 24 Nov)
       data/rotation_exploration.csv   (pilot 180 deg turns, 16 Nov, and two 23 Nov checks)
       data/trial_summary.csv          (straight runs; role == calibration gives r)
Writes report/figures/fig_b.pdf and report/figures/fig_twin.pdf.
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

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Wheel separation the firmware used while logging every turn (mm)
B_USED = 90.0
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
# Categorical colours: 90 deg turns, 180 deg turns
C90, C180 = "#2a78d6", "#eb6834"
MM = 1 / 25.4
SIZE = (87.5 * MM, 45 * MM)
if any("Liberation Sans" in f.name for f in font_manager.fontManager.ttflist):
    plt.rcParams["font.family"] = "Liberation Sans"
plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6, "axes.edgecolor": INK2,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.color": INK2,
                     "ytick.color": INK2, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False})


def deg(v):
    """Signed degrees with a typographic minus and no negative zero."""
    if abs(v) < 0.05:
        return "0.0°"
    return f"{v:+.1f}°".replace("-", "\u2212")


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


# ---- data -------------------------------------------------------------------
fin = pd.read_csv(DATA / "rotation_valid_all.csv", dtype={"date": str, "time": str})
exp = pd.read_csv(DATA / "rotation_exploration.csv", dtype={"date": str, "time": str})
tr = pd.read_csv(DATA / "trial_summary.csv")
pilot = exp[exp.date == "20261116"]
b90, b180 = fin[fin.turn_deg == 90], fin[fin.turn_deg == 180]
sel = lambda d, way: d[d.direction == way].B_eff_mm.to_numpy()

# ---- prerequisite: wheel radius -----------------------------------------------
r = tr[tr.role == "calibration"].r_new_mm
summary("r (mm)", r)
r_used = 16.21

# ---- stage by stage: direction ----------------------------------------------
for name, d in (("pilot 180 (16 Nov)", pilot), ("90 (23-24 Nov)", b90), ("180 repeat (24 Nov)", b180)):
    summary(f"  {name} CCW", sel(d, "CCW"))
    summary(f"  {name} CW ", sel(d, "CW"))
    welch(f"  {name} CCW-CW", sel(d, "CCW"), sel(d, "CW"))

# ---- final data: turn size -----------------------------------------------------
summary("B 90 deg", b90.B_eff_mm)
summary("B 180 deg", b180.B_eff_mm)
welch("90 - 180", b90.B_eff_mm, b180.B_eff_mm)
print(f"  Mann-Whitney p = {stats.mannwhitneyu(b90.B_eff_mm, b180.B_eff_mm).pvalue:.4f}")
same_day = b90[b90.date == "20261124"].B_eff_mm
summary("B 90 deg, 24 Nov only", same_day)
welch("90 (24 Nov) - 180 (24 Nov)", same_day, b180.B_eff_mm)
summary("B 180 deg CCW without the late-start run 02:19:54", b180[(b180.direction == "CCW") & (b180.time != "021954")].B_eff_mm)
summary("|actual| 90", b90.actual_deg.abs())
summary("|actual| 180", b180.actual_deg.abs())
summary("|odometry, B=90| 90", b90.odometry_deg_B90.abs())
summary("|odometry, B=90| 180", b180.odometry_deg_B90.abs())
print(f"front-back gap |mean|: 90 {b90.front_back_gap_deg.abs().mean():.1f}, 180 {b180.front_back_gap_deg.abs().mean():.1f} deg")

m90, m180 = b90.B_eff_mm.mean(), b180.B_eff_mm.mean()
print(f"r/B: 180 {r_used / m180:.4f}, 90 {r_used / m90:.4f}; nominal 16.0/90 = {16 / 90:.4f}")
print(f"r CI +/-{(ci95(r)[1] - ci95(r)[0]) / 2 / r.mean() * 100:.1f}% -> B shifts by +/-{m180 * (ci95(r)[1] - ci95(r)[0]) / 2 / r.mean():.1f} mm")

# Per-turn loss model: B(theta) = B_star + c/theta, theta in degrees
c = 180 * (m90 - m180)
b_star = 2 * m180 - m90
delta = c / b_star
se180, se90 = b180.B_eff_mm.std(ddof=1) / np.sqrt(10), b90.B_eff_mm.std(ddof=1) / np.sqrt(10)
b360 = 1.5 * m180 - 0.5 * m90
se360 = np.sqrt(2.25 * se180 ** 2 + 0.25 * se90 ** 2)
print(f"per-turn loss model: B* = {b_star:.2f} mm, delta = {delta:.2f} deg per turn; "
      f"predicted B(360) = {b360:.2f} +/- {1.96 * se360:.2f} mm (constant-B prediction {m180:.2f})")
# Reading bias that would be needed to make a constant B look like this
th90, th180 = b90.actual_deg.abs().mean(), b180.actual_deg.abs().mean()
for beta in np.arange(-8, 0.01, 0.1):
    ratio = (th180 + beta) / th180 * th90 / (th90 + beta)
    if ratio <= m90 / m180:
        print(f"a constant reading bias of {beta:.1f} deg would be needed to fake the 90/180 difference")
        break
print(f"heading lost per closed lap with B = 90: {360 * (1 - m180 / 90):.1f} deg if B_true = {m180:.1f}, "
      f"{360 * (1 - m90 / 90):.1f} deg if B_true = {m90:.1f}")


# ---- twin settings: heading error per turn -------------------------------------
def errors(d, b_twin):
    """Twin-predicted minus measured turn (deg), same wheel counts, B = b_twin (array or scalar)."""
    return d.odometry_deg_B90.abs().to_numpy() * B_USED / b_twin - d.actual_deg.abs().to_numpy()


def loo(d):
    v = d.B_eff_mm.to_numpy()
    return (v.sum() - v) / (len(v) - 1)


settings = [("B = 90 mm\n(nominal)", lambda d: B_USED),
            (f"B = {m90:.1f} mm\n(90° fit)", lambda d: loo(d) if d is b90 else m90),
            (f"B = {m180:.1f} mm\n(180° fit)", lambda d: loo(d) if d is b180 else m180)]
err = {}
for label, f in settings:
    for d, size in ((b90, 90), (b180, 180)):
        e = errors(d, f(d))
        err[(label, size)] = e
        print(f"twin {label.splitlines()[0]:>14s}, {size:3d} deg turns: mean {e.mean():+.2f} deg, RMS {np.sqrt((e ** 2).mean()):.2f} deg")

# ---- Figure 1: B per run, stage by stage ---------------------------------------
fig, ax = plt.subplots(figsize=SIZE)
stages = [(pilot, C180, False, (0.0, 1.0), "Pilot, 180°\n16 Nov"),
          (b90, C90, True, (2.5, 3.5), "Check, 90°\n23–24 Nov"),
          (b180, C180, True, (5.0, 6.0), "Repeat, 180°\n24 Nov")]
ax.axvspan(-0.55, 1.55, color="#f0efec", lw=0, zorder=0)
ax.axhline(B_USED, color=MUTED, lw=0.7, ls=(0, (3, 2)), zorder=1)
ax.text(6.55, B_USED + 0.15, "nominal 90 mm", color=INK2, fontsize=6, ha="right", va="bottom")
for d, col, filled, xs, label in stages:
    means = []
    for x0, way in zip(xs, ("CCW", "CW")):
        v = sel(d, way)
        jit = np.linspace(-0.17, 0.17, len(v))
        ax.scatter(x0 - 0.08 + jit, v, s=11, zorder=3,
                   facecolor=col if filled else "white", edgecolor=col if not filled else "white",
                   linewidth=0.8 if not filled else 0.4)
        lo, hi = ci95(v)
        ax.plot([x0 + 0.24, x0 + 0.24], [lo, hi], color=INK, lw=0.8, zorder=4)
        ax.plot([x0 + 0.16, x0 + 0.32], [v.mean()] * 2, color=INK, lw=1.2, zorder=4)
        means.append(v.mean())
    xc = (xs[0] + xs[1]) / 2
    ax.text(xc, 92.25, f"Δ {means[0] - means[1]:+.1f} mm", ha="center", va="top", fontsize=6, color=INK2)
    ax.text(xc, -0.15, label, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=6.2, color=INK)
ax.set_xticks([0, 1, 2.5, 3.5, 5, 6], ["CCW", "CW"] * 3, fontsize=6.2)
ax.tick_params(axis="x", length=0, pad=1.5)
ax.set_xlim(-0.55, 6.6)
ax.set_ylim(82, 92.3)
ax.set_yticks(range(82, 93, 2))
ax.set_ylabel("Effective separation B (mm)", fontsize=6.8, color=INK)
ax.grid(axis="y", color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.text(-0.45, 82.25, "exploration", fontsize=6, color=INK2, va="bottom")
handles = [Line2D([], [], ls="", marker="o", ms=3.6, mfc=C90, mec="white", mew=0.4, label="90° turn"),
           Line2D([], [], ls="", marker="o", ms=3.6, mfc=C180, mec="white", mew=0.4, label="180° turn"),
           Line2D([], [], ls="", marker="o", ms=3.4, mfc="white", mec=C180, mew=0.8, label="180° pilot"),
           Line2D([], [], color=INK, lw=1.0, label="mean, 95% CI")]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.56, 1.0), ncol=4, frameon=False, fontsize=6,
           handletextpad=0.2, columnspacing=0.9, handlelength=1.0)
fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.93))
fig.savefig(OUT / "fig_b.pdf")
plt.close(fig)

# ---- Figure 2: what each twin setting does to a turn ---------------------------
fig, ax = plt.subplots(figsize=SIZE)
ax.axhspan(-1, 1, color="#f0efec", lw=0, zorder=0)
ax.axhline(0, color=INK2, lw=0.6, zorder=1)
for i, (label, _) in enumerate(settings):
    for size, col, dx in ((90, C90, -0.2), (180, C180, 0.2)):
        e = err[(label, size)]
        x = i + dx + np.linspace(-0.09, 0.09, len(e))
        ax.scatter(x, e, s=10, facecolor=col, edgecolor="white", linewidth=0.4, zorder=3)
        ax.plot([i + dx - 0.14, i + dx + 0.14], [e.mean()] * 2, color=INK, lw=1.2, zorder=4)
        ax.text(i + dx, e.max() + 0.45 if e.mean() > -3 else e.min() - 0.45, deg(e.mean()),
                ha="center", va="bottom" if e.mean() > -3 else "top", fontsize=6, color=INK)
ax.set_xticks(range(3), [s[0] for s in settings], fontsize=6.2)
ax.tick_params(axis="x", length=0, pad=2)
ax.set_xlim(-0.55, 2.55)
ax.set_ylim(-11, 6.5)
ax.set_yticks(range(-10, 7, 2))
ax.set_ylabel("Twin minus real turn (°)", fontsize=6.8, color=INK)
ax.grid(axis="y", color=GRID, lw=0.5)
ax.set_axisbelow(True)
handles = [Line2D([], [], ls="", marker="o", ms=3.6, mfc=C90, mec="white", mew=0.4, label="90° turns"),
           Line2D([], [], ls="", marker="o", ms=3.6, mfc=C180, mec="white", mew=0.4, label="180° turns"),
           Line2D([], [], color=INK, lw=1.0, label="mean"),
           Patch(facecolor="#f0efec", edgecolor="none", label="±1° reading")]
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=6, handletextpad=0.3, ncol=2,
          columnspacing=0.9, handlelength=1.0, bbox_to_anchor=(1.0, -0.02))
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "fig_twin.pdf")
plt.close(fig)
print("figures written to", OUT)
