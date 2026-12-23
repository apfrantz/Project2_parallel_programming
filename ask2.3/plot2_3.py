#!/usr/bin/env python3
"""Averages the runs of run2_3.sh and draws the graphs of Exercise 2.3.

Usage: python3 plot2_3.py
Reads  results/results_2_3.csv
Writes results/summary_2_3.csv and results/c_*.png
"""
import csv
import os
from collections import defaultdict

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
INK, GRAY, GRID = "#191919", "#666666", "#e5e5e5"
BLUES = ["#84b9f3", "#257de0", "#0e3d7e"]       # small size -> large size
BLUE, ORANGE = "#257de0", "#f47230"

# ---------- Averages ----------
runs = defaultdict(list)
with open(f"{DIR}/results_2_3.csv") as f:
    for r in csv.DictReader(f):
        runs[r["experiment"], int(r["size"]), r["mode"], int(r["threads"]),
             int(r["cutoff"])].append(float(r["time"]))
avg = {k: sum(v) / len(v) for k, v in runs.items()}
serial = {k[1]: t for k, t in avg.items() if k[2] == "serial"}
sort = {(k[1], k[3]): t for k, t in avg.items() if k[0] == "sort" and k[2] == "parallel"}
cut = {k[4]: t for k, t in avg.items() if k[0] == "cutoff"}

with open(f"{DIR}/summary_2_3.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["experiment", "size", "mode", "threads", "cutoff", "runs",
                "time_avg", "speedup", "efficiency"])
    for k, t in avg.items():
        s = serial.get(k[1])
        extra = [f"{s/t:.2f}", f"{s/t/k[3]:.2f}"] if s else ["", ""]
        w.writerow([*k, len(runs[k]), f"{t:.6f}", *extra])
print("Wrote results/summary_2_3.csv")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    raise SystemExit("matplotlib is not installed here: the averages are ready, "
                     "run this script on another computer for the graphs")

plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": GRAY,
                     "xtick.color": GRAY, "ytick.color": GRAY, "axes.edgecolor": "#b5b5b5",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.axisbelow": True, "axes.titlelocation": "left"})


def finish(fig, name):
    fig.savefig(f"{DIR}/{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote results/{name}.png")


def bars(ax, labels, heights, colors):
    b = ax.bar(range(len(labels)), heights, 0.55, color=colors)
    ax.bar_label(b, fmt="%.3g", padding=2, color=INK, fontsize=9)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_ylabel("Time (seconds)")
    ax.grid(axis="y", color=GRID)
    ax.margins(y=0.12)


sizes = sorted(serial)
threads = sorted({t for _, t in sort})

# ---------- Speedup against threads, one line for each size ----------
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.plot(threads, threads, "--", color="#9c9c9c", lw=1.5, label="ideal")
shades = BLUES[-len(sizes):] if len(sizes) <= 3 else plt.cm.Blues(
    [0.4 + 0.6 * i / (len(sizes) - 1) for i in range(len(sizes))])
for size, color in zip(sizes, shades):
    ax.plot(threads, [serial[size] / sort[size, t] for t in threads], "o-",
            color=color, lw=2, ms=6, label=f"{size:,} elements")
ax.set_title("Mergesort: speedup")
ax.set_xlabel("Threads")
ax.set_ylabel("Speedup (serial / parallel)")
ax.set_xticks(threads)
ax.set_ylim(bottom=0)
ax.grid(color=GRID)
lines, names = ax.get_legend_handles_labels()
ax.legend(lines[::-1], names[::-1], frameon=False, loc="center left", bbox_to_anchor=(1, 0.5))
finish(fig, "c_speedup")

# ---------- Time for the largest size ----------
size = sizes[-1]
fig, ax = plt.subplots(figsize=(6.4, 4))
bars(ax, ["Serial"] + [f"{t} thread{'s' if t > 1 else ''}" for t in threads],
     [serial[size]] + [sort[size, t] for t in threads], [ORANGE] + [BLUE] * len(threads))
ax.set_title(f"Mergesort: time for {size:,} elements")
finish(fig, "c_times")

# ---------- Time for each cutoff ----------
if cut:
    k = next(k for k in avg if k[0] == "cutoff")
    fig, ax = plt.subplots(figsize=(6.4, 4))
    bars(ax, [f"{c:,}" for c in sorted(cut)], [cut[c] for c in sorted(cut)], BLUE)
    ax.set_title(f"Mergesort: time for each cutoff ({k[1]:,} elements, {k[3]} threads)")
    ax.set_xlabel("TASK_CUTOFF (no new tasks for parts of this size or smaller)")
    finish(fig, "c_cutoff")