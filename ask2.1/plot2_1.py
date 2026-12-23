#!/usr/bin/env python3
"""Averages the runs of run_2_1.sh and draws the graphs of Exercise 2.1.

Usage: python3 plot_2_1.py
Reads  results/results_2_1.csv
Writes results/summary_2_1.csv and results/*.png
"""
import csv
import os
from collections import defaultdict

DIR = "results"
INK, GRAY, GRID = "#191919", "#666666", "#e5e5e5"
BLUES = ["#84b9f3", "#519ced", "#257de0", "#1757ac", "#0e3d7e"]    # small n -> large n
BLUE, ORANGE = "#257de0", "#f47230"

# ---------- Averages ----------
runs = defaultdict(list)
with open(f"{DIR}/results_2_1.csv") as f:
    for r in csv.DictReader(f):
        if r["ok"] != "1":
            print("WARNING: a run with failed verification is included:", r)
        key = (r["experiment"], r["schedule"], int(r["n"]), int(r["p"]), int(r["threads"]))
        runs[key].append((float(r["serial_time"]), float(r["parallel_time"])))

serial, parallel = {}, {}
with open(f"{DIR}/summary_2_1.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["experiment", "schedule", "n", "p", "threads", "runs",
                "serial_avg", "parallel_avg", "speedup", "efficiency"])
    for key, v in runs.items():
        s = serial[key] = sum(x[0] for x in v) / len(v)
        t = parallel[key] = sum(x[1] for x in v) / len(v)
        w.writerow([*key, len(v), f"{s:.6f}", f"{t:.6f}", f"{s/t:.2f}", f"{s/t/key[4]:.2f}"])
print(f"Wrote {DIR}/summary_2_1.csv")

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


def pick(exp):
    """All the configurations of one experiment, as {(n, p, threads): key}"""
    return {k[2:]: k for k in runs if k[0] == exp}


def values(keys, i):
    return sorted({k[i] for k in keys})


def finish(fig, name):
    fig.savefig(f"{DIR}/{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {DIR}/{name}.png")


def bars(ax, labels, groups):
    """groups = [(name, color, heights)]"""
    width = 0.6 / len(groups)
    for g, (name, color, heights) in enumerate(groups):
        x = [i + (g - (len(groups) - 1) / 2) * width for i in range(len(labels))]
        b = ax.bar(x, heights, width * 0.94, color=color, label=name)
        ax.bar_label(b, fmt="%.3g", padding=2, color=INK, fontsize=9)
    ax.set_xticks(range(len(labels)), labels)
    ax.grid(axis="y", color=GRID)
    ax.margins(y=0.12)


# ---------- Speedup against threads, one line for each n ----------
def speedup_graph(exp, title, name):
    c = pick(exp)
    if not c:
        return
    p = max(values(c, 1))
    ns, all_threads = values(c, 0), values(c, 2)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(all_threads, all_threads, "--", color="#9c9c9c", lw=1.5, label="ideal")
    shades = BLUES[-len(ns):] if len(ns) <= 5 else [BLUE] * len(ns)
    for n, color in zip(ns, shades):
        ts = [t for t in all_threads if (n, p, t) in c]
        ax.plot(ts, [serial[c[n, p, t]] / parallel[c[n, p, t]] for t in ts],
                "o-", color=color, lw=2, ms=6, label=f"n = {n}")
    ax.set_title(f"{title} (p = {p})")
    ax.set_xlabel("Threads")
    ax.set_ylabel("Speedup (serial / parallel)")
    ax.set_xticks(all_threads)
    ax.margins(y=0.08)
    ax.set_ylim(bottom=0)
    ax.grid(color=GRID)
    lines, names = ax.get_legend_handles_labels()
    ax.legend(lines[::-1], names[::-1], frameon=False, loc="center left", bbox_to_anchor=(1, 0.5))
    finish(fig, name)


# ---------- Time for each power p, largest n ----------
def power_graph(exp, title, name):
    c = pick(exp)
    if not c:
        return
    n = max(values(c, 0))
    c = {k: v for k, v in c.items() if k[0] == n}
    ps = values(c, 1)
    # the number of threads with the lowest average time over the powers
    best = min(values(c, 2), key=lambda t: sum(parallel[c[n, p, t]] for p in ps))
    fig, ax = plt.subplots(figsize=(6.4, 4))
    bars(ax, [f"p = {p}" for p in ps],
         [("Serial", ORANGE, [serial[c[n, p, best]] for p in ps]),
          (f"OpenMP, {best} threads", BLUE, [parallel[c[n, p, best]] for p in ps])])
    ax.set_title(f"{title} (n = {n})")
    ax.set_ylabel("Time (seconds)")
    ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1, 0.5))
    finish(fig, name)


speedup_graph("A", "Part A: speedup", "a_speedup")
power_graph("A", "Part A: time for each power", "a_powers")
speedup_graph("B", "Part B: speedup", "b_speedup")
power_graph("B", "Part B: time for each power", "b_powers")

# ---------- Part B: schedules ----------
keys = [k for k in runs if k[0] == "schedule"]
if keys:
    _, _, n, p, t = keys[0]
    fig, ax = plt.subplots(figsize=(6.4, 4))
    bars(ax, [k[1].replace("-", ",") for k in keys],
         [("Speedup", BLUE, [serial[k] / parallel[k] for k in keys])])
    ax.set_title(f"Part B: speedup for each schedule (n = {n}, p = {p}, {t} threads)")
    ax.set_ylabel("Speedup (serial / parallel)")
    finish(fig, "b_schedules")

# ---------- Full against triangular, serial time ----------
a, b = pick("A"), pick("B")
common = [k for k in a if k in b]
if common:
    p, t = max(k[1] for k in common), min(k[2] for k in common)
    ns = sorted(k[0] for k in common if k[1:] == (p, t))
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for name, c, color in (("Full (Part A)", a, ORANGE), ("Triangular (Part B)", b, BLUE)):
        ax.plot(ns, [serial[c[n, p, t]] for n in ns], "o-", color=color, lw=2, ms=6, label=name)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(ns, [str(n) for n in ns])
    ax.minorticks_off()
    ax.set_title(f"Serial time: full and triangular matrix (p = {p})")
    ax.set_xlabel("n")
    ax.set_ylabel("Time (seconds, log scale)")
    ax.grid(color=GRID)
    ax.legend(frameon=False)
    finish(fig, "full_vs_triangular")

# ---------- OpenMP against Pthreads, smallest and largest n ----------
c = pick("pthreads")
common = [k for k in a if k in c]
if common:
    p = max(k[1] for k in common)
    ns = values(common, 0)
    ns = [ns[0], ns[-1]] if len(ns) > 1 else ns
    fig, axes = plt.subplots(1, len(ns), figsize=(4.6 * len(ns), 3.8), squeeze=False)
    for ax, n in zip(axes[0], ns):
        ts = sorted(k[2] for k in common if k[:2] == (n, p))
        for name, d, color in (("OpenMP", a, BLUE), ("Pthreads", c, ORANGE)):
            ax.plot(ts, [parallel[d[n, p, t]] * 1000 for t in ts], "o-", color=color,
                    lw=2, ms=6, label=name)
        ax.set_title(f"n = {n}, p = {p}")
        ax.set_xlabel("Threads")
        ax.set_xticks(ts)
        ax.set_ylim(0, 1.1 * max(parallel[d[n, p, t]] * 1000 for d in (a, c) for t in ts))
        ax.grid(color=GRID)
    axes[0][0].set_ylabel("Parallel time (milliseconds)")
    axes[0][-1].legend(frameon=False, loc="center left", bbox_to_anchor=(1, 0.5))
    fig.suptitle("OpenMP and Pthreads", x=0.08, ha="left")
    fig.tight_layout()
    finish(fig, "openmp_vs_pthreads")
