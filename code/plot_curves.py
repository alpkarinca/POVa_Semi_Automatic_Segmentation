"""Phase 4 figures: per-frame J / F2 curves, FP vs FN, and the SAM 2 cost.

Reads only results/<method>/scores.csv and runtime.csv (see tasks/shared_rules.md).
Writes to figures/ (PNG, 200 dpi):
  curves_<video>.png   J (top) and F2 (bottom) over the frame number;
                       full tracking = line with filled markers at the reference frames,
                       re-initialisation (local J) = hollow markers, same colour
  fp_fn.png            mean FP and FN pixels per method, one panel per video (full tracking)
  cost.png             mean J (full, all videos) vs ms/frame (re-init, log scale)

Usage (from the repo root):  python code/plot_curves.py
"""

import csv
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

RESULTS = "results"
OUT = "figures"
DPI = 200
METHODS = ["copy", "flow", "flow_grabcut", "sam2"]
NAMES = {"copy": "Copy", "flow": "Flow Only", "flow_grabcut": "Flow + GrabCut", "sam2": "SAM 2"}
# colour-blind safe (tasks/shared_rules.md, section 8)
COLORS = {"copy": "#9e9e9e", "flow": "#257de0", "flow_grabcut": "#f47230", "sam2": "#00b894"}
VIDEOS = ["C", "V1", "V2", "V3"]
VIDEO_LABELS = {"C": "C (control)", "V1": "V1 (camouflage)", "V2": "V2 (low light)", "V3": "V3 (acceleration)"}
DEVICE = {"copy": "CPU", "flow": "CPU", "flow_grabcut": "CPU", "sam2": "MPS"}
V3_FAST_FROM = 255

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "text.color": TEXT, "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
    "axes.edgecolor": GRID, "axes.linewidth": 1, "axes.facecolor": SURFACE, "figure.facecolor": SURFACE,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1, "grid.linestyle": "-",
    "axes.axisbelow": True, "legend.frameon": False,
})


def load_scores():
    data = defaultdict(list)
    for m in METHODS:
        with open(os.path.join(RESULTS, m, "scores.csv")) as fh:
            for r in csv.DictReader(fh):
                data[(m, r["mode"], r["video"])].append(
                    dict(frame=int(r["frame"]), J=float(r["J"]), F2=float(r["F2"]),
                         FP=int(r["FP"]), FN=int(r["FN"])))
    for rows in data.values():
        rows.sort(key=lambda r: r["frame"])
    return data


def load_runtime():
    rt = {}
    for m in METHODS:
        with open(os.path.join(RESULTS, m, "runtime.csv")) as fh:
            for r in csv.DictReader(fh):
                rt[(m, r["mode"], r["video"])] = float(r["ms_per_frame"])
    return rt


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path}")


# ---------------------------------------------------------------- curves

def curves(data, video):
    fig, axes = plt.subplots(2, 1, figsize=(7.5, 5.6), sharex=True)
    full_frames = [0] + [r["frame"] for r in data[("sam2", "full", video)]]
    for ax, key, label in zip(axes, ["J", "F2"], ["J (IoU)", "F2 (boundary, 2 px)"]):
        if video == "V3":
            ax.axvspan(V3_FAST_FROM, full_frames[-1] + 5, color="#f0f0f0", zorder=0, lw=0)
        for m in METHODS:
            full = data[(m, "full", video)]
            local = data[(m, "reinit", video)]
            # frame 0 is the given mask: score 1 by definition, plotted as the start
            xs = [0] + [r["frame"] for r in full]
            ys = [1.0] + [r[key] for r in full]
            ax.plot(xs, ys, color=COLORS[m], lw=2, solid_joinstyle="round", solid_capstyle="round",
                    marker="o", ms=5, mfc=COLORS[m], mec=SURFACE, mew=1.5, zorder=3)
            ax.plot([r["frame"] for r in local], [r[key] for r in local], ls="none",
                    marker="o", ms=6, mfc=SURFACE, mec=COLORS[m], mew=1.6, zorder=4)
        ax.set_ylim(-0.03, 1.05)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_ylabel(label)
    # reference line: track-loss threshold, with its name and number
    axes[0].axhline(0.5, color=TEXT_2, lw=1.5, ls=(0, (6, 4)), zorder=2)
    # labels sit outside the plot area so they never cover data
    axes[0].text(full_frames[-1] + 9, 0.5, "track loss\nJ = 0.5", color=TEXT_2, ha="left", va="center",
                 fontsize=8, clip_on=False)
    if video == "V3":
        axes[0].text(V3_FAST_FROM, 1.07, "fast part (frame ≥ 255)", color=TEXT_2, ha="left", va="bottom",
                     fontsize=8, clip_on=False)
    axes[1].set_xlabel("frame")
    axes[1].set_xlim(-5, full_frames[-1] + 5)

    handles = [Line2D([], [], color=COLORS[m], lw=2, marker="o", ms=5, mec=SURFACE, label=NAMES[m])
               for m in METHODS]
    handles += [Line2D([], [], color=TEXT_2, lw=2, marker="o", ms=5, mec=SURFACE, label="full tracking"),
                Line2D([], [], ls="none", marker="o", ms=6, mfc=SURFACE, mec=TEXT_2, mew=1.6,
                       label="re-init (local)")]
    fig.suptitle(f"{VIDEO_LABELS[video]}: per-frame accuracy at the reference frames", x=0.01, ha="left",
                 y=0.995, fontsize=11)
    fig.legend(handles=handles, loc="upper left", ncol=6, bbox_to_anchor=(0.0, 0.955), fontsize=8,
               handlelength=1.8, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.935))
    save(fig, f"curves_{video}.png")


# ---------------------------------------------------------------- FP / FN

def fp_fn(data):
    totals = {(m, v): (np.mean([r["FP"] for r in data[(m, "full", v)]]),
                       np.mean([r["FN"] for r in data[(m, "full", v)]])) for m in METHODS for v in VIDEOS}
    ymax = max(fp + fn for fp, fn in totals.values()) * 1.12
    fig, axes = plt.subplots(1, 4, figsize=(10, 3.6), sharey=True)
    x = np.arange(len(METHODS))
    for ax, v in zip(axes, VIDEOS):
        for i, m in enumerate(METHODS):
            fp, fn = totals[(m, v)]
            # FN = solid at the baseline, FP = light tint of the same hue stacked on top; 2 px surface gap
            ax.bar(i, fn, width=0.55, color=COLORS[m], edgecolor=SURFACE, linewidth=2)
            ax.bar(i, fp, bottom=fn, width=0.55, color=COLORS[m], alpha=0.35, edgecolor=SURFACE, linewidth=2)
            share = fp / (fp + fn) if fp + fn else 0
            ax.text(i, fp + fn + ymax * 0.015, f"{share:.0%}", ha="center", va="bottom", fontsize=8, color=TEXT)
        ax.set_xticks(x, [NAMES[m].replace(" + ", "\n+ ") for m in METHODS], fontsize=8)
        ax.set_title(VIDEO_LABELS[v])
        ax.set_ylim(0, ymax)
        ax.grid(axis="x", visible=False)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda y, _: f"{y / 1000:.0f}K" if y >= 1000 else f"{y:.0f}"))
    axes[0].set_ylabel("mean pixels per reference frame")
    handles = [Patch(facecolor=TEXT_2, label="FN (person missed)"),
               Patch(facecolor=TEXT_2, alpha=0.35, label="FP (background added)")]
    fig.legend(handles=handles, loc="upper right", ncol=2, bbox_to_anchor=(1.0, 1.02), fontsize=8)
    fig.suptitle("Errors in full tracking: false negatives vs false positives (label = FP share)",
                 x=0.01, ha="left", y=1.02, fontsize=11)
    fig.tight_layout()
    save(fig, "fp_fn.png")


# ---------------------------------------------------------------- cost

def cost(data, rt):
    fig, ax = plt.subplots(figsize=(6, 4))
    offsets = {"copy": (8, 6), "flow": (8, 6), "flow_grabcut": (8, -14), "sam2": (-8, -14)}
    for m in METHODS:
        j = np.mean([np.mean([r["J"] for r in data[(m, "full", v)]]) for v in VIDEOS])
        ms = np.mean([rt[(m, "reinit", v)] for v in VIDEOS])
        ax.scatter(ms, j, s=70, color=COLORS[m], edgecolors=SURFACE, linewidths=2, zorder=3)
        dx, dy = offsets[m]
        ms_txt = f"{ms:.1f}" if ms < 10 else f"{ms:.0f}"
        ax.annotate(f"{NAMES[m]} ({DEVICE[m]})\nJ {j:.2f} · {ms_txt} ms", (ms, j), xytext=(dx, dy),
                    textcoords="offset points", ha="left" if dx > 0 else "right", va="center",
                    fontsize=8, color=TEXT)
    ax.set_xscale("log")
    ax.set_xlim(0.03, 4000)
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlabel("time per frame, ms (re-initialisation, log scale)")
    ax.set_ylabel("mean J, full tracking (all 4 videos)")
    ax.set_title("Accuracy vs cost", loc="left")
    fig.tight_layout()
    save(fig, "cost.png")


def main():
    data = load_scores()
    rt = load_runtime()
    for v in VIDEOS:
        curves(data, v)
    fp_fn(data)
    cost(data, rt)


if __name__ == "__main__":
    main()
