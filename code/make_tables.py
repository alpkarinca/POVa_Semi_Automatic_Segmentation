"""Phase 4 tables: how much, when, why (errors), runtime and SAM 2 cost.

Reads only results/<method>/scores.csv and runtime.csv (see tasks/shared_rules.md).
Writes CSV + Markdown to results/tables/:
  summary      mean J, F, F2, J&F per method x video x mode, plus
               a compact report table, the GrabCut gain (H2c) and the drop vs C (H3)
  track_loss   first reference frame with J < 0.5 in full tracking, and the
               local (re-init) J at that frame: drift vs sudden loss
  errors       mean FP, FN pixels and FP share per method x video x mode
  runtime      ms/frame (re-init = main, full = extra) and device
  cost         SAM 2 vs Flow + GrabCut: accuracy gap vs time ratio

Usage (from the repo root):  python code/make_tables.py
"""

import csv
import os
from collections import defaultdict

import numpy as np

RESULTS = "results"
OUT = os.path.join(RESULTS, "tables")
METHODS = ["copy", "flow", "flow_grabcut", "sam2"]
NAMES = {"copy": "Copy", "flow": "Flow Only", "flow_grabcut": "Flow + GrabCut", "sam2": "SAM 2"}
VIDEOS = ["C", "V1", "V2", "V3"]
VIDEO_LABELS = {"C": "C (control)", "V1": "V1 (camouflage)", "V2": "V2 (low light)", "V3": "V3 (acceleration)"}
FPS = {"C": 30, "V1": 30, "V2": 24, "V3": 30}
DEVICE = {"copy": "CPU", "flow": "CPU", "flow_grabcut": "CPU", "sam2": "MPS (Apple M5)"}
MODES = ["full", "reinit"]
LOSS_J = 0.5


# ---------------------------------------------------------------- loading

def load_scores():
    """{(method, mode, video): [row, ...]} sorted by frame, numbers converted."""
    data = defaultdict(list)
    for m in METHODS:
        with open(os.path.join(RESULTS, m, "scores.csv")) as fh:
            for r in csv.DictReader(fh):
                row = dict(frame=int(r["frame"]), start=int(r["start"]),
                           J=float(r["J"]), F=float(r["F"]), F2=float(r["F2"]),
                           FP=int(r["FP"]), FN=int(r["FN"]))
                data[(m, r["mode"], r["video"])].append(row)
    for rows in data.values():
        rows.sort(key=lambda r: r["frame"])
    for m in METHODS:
        for mode in MODES:
            for v in VIDEOS:
                if not data.get((m, mode, v)):
                    raise SystemExit(f"missing scores for {m} {mode} {v}")
    return data


def load_runtime():
    rt = {}
    for m in METHODS:
        with open(os.path.join(RESULTS, m, "runtime.csv")) as fh:
            for r in csv.DictReader(fh):
                rt[(m, r["mode"], r["video"])] = float(r["ms_per_frame"])
    return rt


def mean(rows, key):
    return float(np.mean([r[key] for r in rows]))


# ---------------------------------------------------------------- output

def fmt(x, nd=3):
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def write(name, header, rows, md_tables):
    """rows -> results/tables/<name>.csv; md_tables = [(title, header, rows), ...] -> <name>.md"""
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for r in rows:
            w.writerow([fmt(x, 5) if isinstance(x, float) else x for x in r])
    lines = []
    for title, h, rs in md_tables:
        lines += [f"### {title}", "", "| " + " | ".join(h) + " |", "|" + "---|" * len(h)]
        lines += ["| " + " | ".join(fmt(x) for x in r) + " |" for r in rs]
        lines.append("")
    with open(os.path.join(OUT, name + ".md"), "w") as fh:
        fh.write("\n".join(lines))
    print(f"wrote {OUT}/{name}.csv, .md")


# ---------------------------------------------------------------- tables

def summary(data):
    header = ["method", "video", "mode", "n", "J", "F", "F2", "JF"]
    rows = []
    for m in METHODS:
        for v in VIDEOS:
            for mode in MODES:
                s = data[(m, mode, v)]
                j, f = mean(s, "J"), mean(s, "F")
                rows.append([m, v, mode, len(s), j, f, mean(s, "F2"), (j + f) / 2])

    def cell(m, v, mode, key):
        return mean(data[(m, mode, v)], key)

    compact = [[NAMES[m]] + [f"{cell(m, v, 'full', 'J'):.2f} ({cell(m, v, 'full', 'F2'):.2f})" for v in VIDEOS]
               for m in METHODS]
    detail = {}
    for mode in MODES:
        detail[mode] = [[NAMES[m], VIDEO_LABELS[v], cell(m, v, mode, "J"), cell(m, v, mode, "F"),
                         cell(m, v, mode, "F2"), (cell(m, v, mode, "J") + cell(m, v, mode, "F")) / 2]
                        for m in METHODS for v in VIDEOS]
    # H2(c): what GrabCut adds on top of the flow
    gain = []
    for mode in MODES:
        for v in VIDEOS:
            gain.append([mode, VIDEO_LABELS[v]] +
                        [cell("flow_grabcut", v, mode, k) - cell("flow", v, mode, k) for k in ("J", "F", "F2")])
    # H3 / H4 / H6(b): drop of mean J compared with the control video
    drop = [[NAMES[m]] + [cell(m, "C", "full", "J") - cell(m, v, "full", "J") for v in VIDEOS[1:]]
            for m in METHODS]

    write("summary", header, rows, [
        ("Mean J (F2 in brackets), full tracking", ["Method"] + [VIDEO_LABELS[v] for v in VIDEOS], compact),
        ("Full tracking", ["Method", "Video", "J", "F", "F2", "J&F"], detail["full"]),
        ("Re-initialisation (local)", ["Method", "Video", "J", "F", "F2", "J&F"], detail["reinit"]),
        ("GrabCut gain: Flow + GrabCut minus Flow Only (H2c)", ["Mode", "Video", "ΔJ", "ΔF", "ΔF2"], gain),
        ("Drop of mean J vs C, full tracking: J(C) − J(video) (H3, H4, H6b)",
         ["Method", "C − V1", "C − V2", "C − V3"], drop),
    ])


def track_loss(data):
    """First reference frame with J < 0.5 (full) + local J (re-init) there.
    Local J high but full J low -> errors accumulated (gradual drift);
    local J low too -> the step itself fails there (sudden / local loss)."""
    header = ["method", "video", "loss_frame", "loss_time_s", "full_J_at_loss", "local_J_at_loss",
              "frames_lost_share"]
    rows, md = [], []
    for m in METHODS:
        for v in VIDEOS:
            full = data[(m, "full", v)]
            local = {r["frame"]: r["J"] for r in data[(m, "reinit", v)]}
            lost = next((r for r in full if r["J"] < LOSS_J), None)
            share = sum(r["J"] < LOSS_J for r in full) / len(full)
            if lost is None:
                rows.append([m, v, "never", "", "", "", share])
                md.append([NAMES[m], VIDEO_LABELS[v], "never", "", "", "", f"{share:.0%}"])
            else:
                f = lost["frame"]
                t = f / FPS[v]
                rows.append([m, v, f, round(t, 2), lost["J"], local[f], share])
                md.append([NAMES[m], VIDEO_LABELS[v], f, f"{t:.2f}", lost["J"], local[f], f"{share:.0%}"])
    write("track_loss", header, rows, [(
        "Track loss: first reference frame with J < 0.5 in full tracking",
        ["Method", "Video", "Frame", "Time (s)", "Full J", "Local J (re-init)", "Ref. frames lost"], md)])


def errors(data):
    header = ["method", "video", "mode", "FP", "FN", "FP_share"]
    rows, md = [], {mode: [] for mode in MODES}
    for m in METHODS:
        for v in VIDEOS:
            for mode in MODES:
                s = data[(m, mode, v)]
                fp, fn = mean(s, "FP"), mean(s, "FN")
                share = fp / (fp + fn) if fp + fn else float("nan")
                rows.append([m, v, mode, fp, fn, share])
                md[mode].append([NAMES[m], VIDEO_LABELS[v], f"{fp:.0f}", f"{fn:.0f}", f"{share:.0%}"])
    write("errors", header, rows, [
        ("Errors, full tracking (mean pixels per reference frame)", ["Method", "Video", "FP", "FN", "FP share"],
         md["full"]),
        ("Errors, re-initialisation", ["Method", "Video", "FP", "FN", "FP share"], md["reinit"]),
    ])


def runtime(rt):
    header = ["method", "video", "device", "ms_reinit", "ms_full"]
    rows, md = [], []
    for m in METHODS:
        for v in VIDEOS:
            rows.append([m, v, DEVICE[m], rt[(m, "reinit", v)], rt[(m, "full", v)]])
        md.append([NAMES[m], DEVICE[m]] + [f"{rt[(m, 'reinit', v)]:.1f}" for v in VIDEOS] +
                  [f"{np.mean([rt[(m, 'reinit', v)] for v in VIDEOS]):.1f}"])
    write("runtime", header, rows, [(
        "Runtime, ms per frame (re-initialisation; full tracking in the CSV)",
        ["Method", "Device"] + VIDEOS + ["Mean"], md)])


def cost(data, rt):
    header = ["video", "J_sam2", "J_flow_grabcut", "J_gap", "ms_sam2", "ms_flow_grabcut", "time_ratio"]
    rows, md = [], []
    for v in VIDEOS:
        js, jg = mean(data[("sam2", "full", v)], "J"), mean(data[("flow_grabcut", "full", v)], "J")
        ms, mg = rt[("sam2", "reinit", v)], rt[("flow_grabcut", "reinit", v)]
        rows.append([v, js, jg, js - jg, ms, mg, ms / mg])
        md.append([VIDEO_LABELS[v], js, jg, js - jg, f"{ms:.0f}", f"{mg:.0f}", f"{ms / mg:.1f}×"])
    write("cost", header, rows, [(
        "SAM 2 vs Flow + GrabCut: accuracy gap (mean J, full) vs time (ms/frame, re-init)",
        ["Video", "J SAM 2", "J Flow + GrabCut", "J gap", "ms SAM 2", "ms Flow + GrabCut", "Time ratio"], md)])


def main():
    data = load_scores()
    rt = load_runtime()
    summary(data)
    track_loss(data)
    errors(data)
    runtime(rt)
    cost(data, rt)


if __name__ == "__main__":
    main()
