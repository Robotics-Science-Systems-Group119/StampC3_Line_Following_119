"""Validate the six saved trials and reproduce the descriptive analysis."""

from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "exercise02"
OUTPUT = ROOT / "analysis"
COLUMNS = ["test_name", "trial_num", "sample_num", "sample_time", "sensor_num", "sensor_reading"]


def load_trials():
    frames = []
    for trial in range(1, 7):
        condition = "white" if trial <= 3 else "offwhite"
        filename = DATA / f"SurfaceSensors02-{condition}-trial-{trial}.csv"
        frame = pd.read_csv(filename)
        if list(frame.columns) != COLUMNS or len(frame) != 250:
            raise ValueError(f"Unexpected columns or row count in {filename.name}")
        if not frame.trial_num.eq(trial).all() or not frame.test_name.eq(f"offsetTest_{condition}").all():
            raise ValueError(f"Incorrect trial labels in {filename.name}")
        if sorted(frame.sample_num.unique()) != list(range(1, 51)):
            raise ValueError(f"Incomplete sample numbering in {filename.name}")
        for sample_number, snapshot in frame.groupby("sample_num"):
            if sorted(snapshot.sensor_num) != list(range(5)) or snapshot.sample_time.nunique() != 1:
                raise ValueError(f"Incomplete five-channel snapshot {sample_number} in {filename.name}")
        timestamps = frame[frame.sensor_num.eq(0)].sort_values("sample_num").sample_time.to_numpy()
        if not np.all(np.diff(timestamps) > 0):
            raise ValueError(f"Repeated or reversed timestamps in {filename.name}")
        print(f"Trial {trial}: 50 snapshots, {(timestamps[-1] - timestamps[0]) / 1e6:.6f} s")
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def make_figures(data):
    sns.set_theme(style="whitegrid", context="notebook")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    conditions = ["offsetTest_white", "offsetTest_offwhite"]
    titles = ["White reference, trials 1–3", "Off-white, trials 4–6, coverage uncertain"]
    for ax, condition, title in zip(axes, conditions, titles):
        sns.boxplot(data=data[data.test_name.eq(condition)], x="sensor_num", y="sensor_reading",
                    hue="trial_num", ax=ax, palette="colorblind", fliersize=2, linewidth=1)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Sensor array index")
        ax.set_ylabel("Interface discharge-time reading (µs)")
        ax.legend(title="Trial", fontsize=9)
    fig.suptitle("Group 119 surface sensors, 50 snapshots per placement", fontsize=13)
    fig.tight_layout()
    fig.savefig(OUTPUT / "SurfaceSensors02-placements.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(5, 2, figsize=(12, 13), sharex=True)
    colors = ["#0072B2", "#D55E00", "#009E73"]
    for sensor in range(5):
        for column, trials in enumerate([range(1, 4), range(4, 7)]):
            ax = axes[sensor, column]
            for color, trial in zip(colors, trials):
                group = data[data.trial_num.eq(trial) & data.sensor_num.eq(sensor)].sort_values("sample_num")
                elapsed = (group.sample_time.to_numpy() - group.sample_time.iloc[0]) / 1e6
                ax.plot(elapsed, group.sensor_reading, color=color, linewidth=1, marker=".", markersize=3,
                        label=f"Trial {trial}")
            ax.set_ylabel(f"Sensor {sensor} (µs)")
            ax.legend(loc="upper right", fontsize=7, ncol=3)
            if sensor == 0:
                ax.set_title(titles[column])
            if sensor == 4:
                ax.set_xlabel("Elapsed time within trial (s)")
    fig.suptitle("Time order within each stationary placement", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(OUTPUT / "SurfaceSensors02-timeseries.png", dpi=160)
    plt.close(fig)


def main():
    data = load_trials()
    data.to_csv(DATA / "reflectance_exercise02.csv", index=False)
    summary = data.groupby(["test_name", "trial_num", "sensor_num"], as_index=False).agg(
        samples=("sensor_reading", "size"), mean_us=("sensor_reading", "mean"),
        median_us=("sensor_reading", "median"), variance_us2=("sensor_reading", "var"),
        sd_us=("sensor_reading", "std"))
    for row in summary.itertuples():
        values = data[data.trial_num.eq(row.trial_num) & data.sensor_num.eq(row.sensor_num)].sensor_reading.tolist()
        if row.median_us != statistics.median(values) or not np.isclose(row.sd_us, statistics.stdev(values)):
            raise ValueError("Independent summary check failed")
    white = summary[summary.test_name.eq("offsetTest_white")]
    reference = white.groupby("sensor_num", as_index=False).agg(
        white_reference_us=("median_us", "median"), between_placement_sd_us=("median_us", "std"),
        typical_within_sd_us=("sd_us", "median"))
    exploratory = summary[summary.test_name.eq("offsetTest_offwhite")].merge(reference, on="sensor_num", validate="many_to_one")
    exploratory["coverage_status"] = "uncertain_possible_middle_three_only"
    exploratory["white_relative_median_us"] = exploratory.median_us - exploratory.white_reference_us
    summary.to_csv(OUTPUT / "placement_summary.csv", index=False)
    reference.to_csv(OUTPUT / "channel_reference.csv", index=False)
    exploratory.to_csv(OUTPUT / "offwhite_exploratory_summary.csv", index=False)
    make_figures(data)
    print(reference.to_string(index=False))
    print("Off-white trials 4–6 have uncertain surface coverage. See notes/experiment-log.md.")


if __name__ == "__main__":
    main()
