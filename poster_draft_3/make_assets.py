"""Poster-only assets for poster_draft_3. Run from the repo root:  python3 poster_draft_3/make_assets.py

- curves_V2_poster.png: the same plot as figures/curves_V2.png (same data, colours, markers;
  drawing logic copied from code/plot_curves.py), only with a smaller canvas and larger fonts
  so that it stays readable on A3. figures/ itself is not touched.
- cond_<video>.jpg: one reference frame per video with its manual mask outlined in white
  (V2 brightened x3 for display only).
"""
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

sys.path.insert(0, "code")
import plot_curves as pc  # noqa: E402  (data loading, colours, names)

OUT = Path("poster_draft_3/assets")
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- V2 curves, poster size
plt.rcParams.update({"font.size": 11, "axes.labelsize": 11, "xtick.labelsize": 10.5, "ytick.labelsize": 10.5})
data = pc.load_scores()
video = "V2"
fig, axes = plt.subplots(2, 1, figsize=(6.4, 5.0), sharex=True)
full_frames = [0] + [r["frame"] for r in data[("sam2", "full", video)]]
for ax, key, label in zip(axes, ["J", "F2"], ["J (IoU)", "F2 (boundary, 2 px)"]):
    for m in pc.METHODS:
        full = data[(m, "full", video)]
        local = data[(m, "reinit", video)]
        xs = [0] + [r["frame"] for r in full]
        ys = [1.0] + [r[key] for r in full]
        ax.plot(xs, ys, color=pc.COLORS[m], lw=2.2, solid_joinstyle="round", solid_capstyle="round",
                marker="o", ms=5.5, mfc=pc.COLORS[m], mec=pc.SURFACE, mew=1.5, zorder=3)
        ax.plot([r["frame"] for r in local], [r[key] for r in local], ls="none",
                marker="o", ms=6.5, mfc=pc.SURFACE, mec=pc.COLORS[m], mew=1.7, zorder=4)
    ax.set_ylim(-0.03, 1.05)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_ylabel(label)
axes[0].axhline(0.5, color=pc.TEXT_2, lw=1.5, ls=(0, (6, 4)), zorder=2)
axes[0].text(full_frames[-1] + 8, 0.5, "track loss\nJ = 0.5", color=pc.TEXT_2, ha="left", va="center",
             fontsize=10, clip_on=False)
axes[1].set_xlabel("frame")
axes[1].set_xlim(-5, full_frames[-1] + 5)
handles = [Line2D([], [], color=pc.COLORS[m], lw=2.2, marker="o", ms=5.5, mec=pc.SURFACE, label=pc.NAMES[m])
           for m in pc.METHODS]
handles += [Line2D([], [], color=pc.TEXT_2, lw=2.2, marker="o", ms=5.5, mec=pc.SURFACE, label="full tracking"),
            Line2D([], [], ls="none", marker="o", ms=6.5, mfc=pc.SURFACE, mec=pc.TEXT_2, mew=1.7,
                   label="re-init (local)")]
fig.legend(handles=handles, loc="upper left", ncol=3, bbox_to_anchor=(0.0, 1.0), fontsize=10.5,
           handlelength=1.8, columnspacing=1.4)
fig.tight_layout(rect=(0, 0, 1, 0.885))
fig.savefig(OUT / "curves_V2_poster.png", dpi=250, bbox_inches="tight", facecolor=pc.SURFACE)
plt.close(fig)

# ---------------------------------------------------------------- condition thumbnails
def read_mask(v, f):
    return cv2.imread(f"masks/{v}/{f:05d}.png", cv2.IMREAD_COLOR).max(axis=2) > 0


for v, f, gain in [("C", 100, 1), ("V1", 100, 1), ("V2", 96, 3), ("V3", 300, 1)]:
    img, m = cv2.imread(f"frames/{v}/{f:05d}.jpg"), read_mask(v, f)
    if gain != 1:
        img = cv2.convertScaleAbs(img, alpha=gain)
    cnts, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(img, cnts, -1, (255, 255, 255), 2, cv2.LINE_AA)
    ys, xs = np.nonzero(m)
    h = (ys.max() - ys.min()) * 1.15
    w = h * 0.85
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    y0 = int(np.clip(cy - h / 2, 0, img.shape[0] - h)); x0 = int(np.clip(cx - w / 2, 0, img.shape[1] - w))
    crop = img[y0:y0 + int(h), x0:x0 + int(w)]
    cv2.imwrite(str(OUT / f"cond_{v}.jpg"), cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
print("assets written to", OUT)
