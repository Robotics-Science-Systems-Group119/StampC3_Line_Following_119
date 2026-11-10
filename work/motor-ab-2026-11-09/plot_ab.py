"""Plot the three 30 s A/B trajectories on the new A3 track."""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

BASE = Path(r"C:\Users\hbx\AppData\Local\Temp\motor-model-ab-20261109-231733")
RUNS = {
    0: ("mode 0: baseline", "#3368c4", BASE / "mode0" / "CaptureBaseline" / "baseline-30s.csv"),
    1: ("mode 1: deadband only", "#e07b1a", BASE / "mode1" / "CaptureBaseline" / "baseline-30s.csv"),
    2: ("mode 2: measured static", "#159447", BASE / "mode2" / "CaptureBaseline" / "baseline-30s.csv"),
}
TRACK = BASE / "mode0" / "CaptureBaseline" / "data" / "surface.png"

fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
with Image.open(TRACK) as image:
    image = image.convert("RGB")
    axes[0].imshow(image, extent=(-75, 345, -148.5, 148.5), origin="upper", alpha=0.9)

for mode, (label, colour, path) in RUNS.items():
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    x = [float(r["pose_x_mm"]) for r in rows]
    y = [float(r["pose_y_mm"]) for r in rows]
    axes[0].plot(x, y, color=colour, lw=1.4, label=label)
    axes[0].scatter([x[-1]], [y[-1]], color=colour, marker="x", s=55)
    t = [int(r["simulation_time_ms"]) / 1000.0 for r in rows]
    axes[1].plot(t[1:], [math.hypot(float(rows[i]["pose_x_mm"]) - float(rows[i - 1]["pose_x_mm"]),
                                float(rows[i]["pose_y_mm"]) - float(rows[i - 1]["pose_y_mm"])) / 0.01
                    for i in range(1, len(rows))],
                 color=colour, lw=0.9, label=label)

axes[0].set(xlabel="World x (mm)", ylabel="World y (mm)",
            title="30 s trajectories on the new A3 track")
axes[0].set_aspect("equal")
axes[0].legend(fontsize=8, loc="lower left")
axes[0].grid(alpha=0.15)
axes[1].set(xlabel="Simulation time (s)", ylabel="Path speed (mm/s)",
            title="Instantaneous path speed")
axes[1].legend(fontsize=8)
axes[1].grid(alpha=0.2)
fig.tight_layout()
out = BASE / "ab-comparison.png"
fig.savefig(out, dpi=170)
plt.close(fig)
print(out)
