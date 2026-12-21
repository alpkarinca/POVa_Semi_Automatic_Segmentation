"""Evaluation of predicted masks against our reference masks.

Metrics (DAVIS 2017, Pont-Tuset et al.):
  J  = region similarity (IoU)
  F  = boundary F-measure, boundary tolerance bound_th = 0.008 x image diagonal
  JF = (J + F) / 2
  FP / FN = pixel counts (pred & ~gt, ~pred & gt)
  F2 = the same boundary F-measure with a strict 2 px tolerance. The official
       tolerance (~8 px at 854x480) is large compared with our person (~50 px
       wide), so F saturates near 1; F2 separates boundary quality better.
       Reported in addition to F, not instead of it.

Usage (from the repo root):
  python code/evaluate.py results/<method>
writes results/<method>/scores.csv with columns
  method,mode,video,start,frame,J,F,JF,FP,FN,F2

Only reference frames are evaluated, never frame 0 and never the start
frame of a re-initialisation interval (those are inputs, not predictions).
"""

import argparse
import csv
import os
import sys

import cv2
import numpy as np

MASKS_DIR = "masks"
VIDEOS = ["C", "V1", "V2", "V3"]
BOUND_TH = 0.008
STRICT_PX = 2          # tolerance of F2, in pixels


# ---------------------------------------------------------------- metrics

def j_score(pred, gt):
    """IoU of two bool masks; both empty -> 1.0."""
    pred = np.asarray(pred, dtype=bool)
    gt = np.asarray(gt, dtype=bool)
    union = np.logical_or(pred, gt).sum()
    if union == 0:
        return 1.0
    return float(np.logical_and(pred, gt).sum() / union)


def _seg2bmap(seg):
    """One-pixel boundary map of a bool mask (DAVIS `_seg2bmap`, same size)."""
    seg = seg.astype(bool)
    e = np.zeros_like(seg)
    s = np.zeros_like(seg)
    se = np.zeros_like(seg)
    e[:, :-1] = seg[:, 1:]
    s[:-1, :] = seg[1:, :]
    se[:-1, :-1] = seg[1:, 1:]
    b = (seg ^ e) | (seg ^ s) | (seg ^ se)
    b[-1, :] = seg[-1, :] ^ e[-1, :]
    b[:, -1] = seg[:, -1] ^ s[:, -1]
    b[-1, -1] = False
    return b


def _disk(radius):
    """Same as skimage.morphology.disk: x^2 + y^2 <= r^2."""
    r = int(radius)
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y <= r * r).astype(np.uint8)


def f_score(pred, gt, bound_th=BOUND_TH):
    """DAVIS boundary F-measure of two bool masks; both empty -> 1.0."""
    pred = np.asarray(pred, dtype=bool)
    gt = np.asarray(gt, dtype=bool)
    bound_pix = bound_th if bound_th >= 1 else int(np.ceil(bound_th * np.linalg.norm(pred.shape)))

    fg_b = _seg2bmap(pred)
    gt_b = _seg2bmap(gt)
    kernel = _disk(bound_pix)
    fg_dil = cv2.dilate(fg_b.astype(np.uint8), kernel).astype(bool)
    gt_dil = cv2.dilate(gt_b.astype(np.uint8), kernel).astype(bool)

    n_fg = fg_b.sum()
    n_gt = gt_b.sum()
    if n_fg == 0 and n_gt == 0:
        precision, recall = 1.0, 1.0
    elif n_fg == 0:
        precision, recall = 1.0, 0.0
    elif n_gt == 0:
        precision, recall = 0.0, 1.0
    else:
        precision = (fg_b & gt_dil).sum() / n_fg
        recall = (gt_b & fg_dil).sum() / n_gt

    if precision + recall == 0:
        return 0.0
    return float(2 * precision * recall / (precision + recall))


def fp_fn(pred, gt):
    """(false positive pixels, false negative pixels)."""
    pred = np.asarray(pred, dtype=bool)
    gt = np.asarray(gt, dtype=bool)
    return int((pred & ~gt).sum()), int((~pred & gt).sum())


# ---------------------------------------------------------------- I/O

def read_gt(path):
    """Our reference masks: 3-channel colour PNG, black = background."""
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img.max(axis=2) > 0


def read_pred(path):
    """Predicted masks: single-channel PNG, 0 / 255."""
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(path)
    return img > 127


def ref_frames(video):
    names = sorted(f for f in os.listdir(os.path.join(MASKS_DIR, video)) if f.endswith(".png"))
    return [int(os.path.splitext(f)[0]) for f in names]


def score_row(method, mode, video, start, frame, pred_dir):
    pred_path = os.path.join(pred_dir, f"{frame:05d}.png")
    if not os.path.exists(pred_path):
        raise FileNotFoundError(f"missing prediction {pred_path}")
    pred = read_pred(pred_path)
    gt = read_gt(os.path.join(MASKS_DIR, video, f"{frame:05d}.png"))
    if pred.shape != gt.shape:
        raise ValueError(f"size mismatch {pred_path}: {pred.shape} vs {gt.shape}")
    j = j_score(pred, gt)
    f = f_score(pred, gt)
    fp, fn = fp_fn(pred, gt)
    f2 = f_score(pred, gt, bound_th=STRICT_PX)
    return dict(method=method, mode=mode, video=video, start=start, frame=frame,
                J=round(j, 5), F=round(f, 5), JF=round((j + f) / 2, 5), FP=fp, FN=fn,
                F2=round(f2, 5))


def evaluate_method(method_dir):
    method = os.path.basename(os.path.normpath(method_dir))
    rows = []
    for video in VIDEOS:
        refs = ref_frames(video)

        full_dir = os.path.join(method_dir, "full", video)
        if os.path.isdir(full_dir):
            for frame in refs[1:]:
                rows.append(score_row(method, "full", video, 0, frame, full_dir))

        reinit_root = os.path.join(method_dir, "reinit", video)
        if os.path.isdir(reinit_root):
            for start, nxt in zip(refs[:-1], refs[1:]):
                d = os.path.join(reinit_root, f"{start:05d}")
                if not os.path.isdir(d):
                    raise FileNotFoundError(f"missing re-init interval {d}")
                rows.append(score_row(method, "reinit", video, start, nxt, d))
    return rows


def write_csv(rows, path):
    fields = ["method", "mode", "video", "start", "frame", "J", "F", "JF", "FP", "FN", "F2"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def print_summary(rows):
    print(f"{'mode':7s} {'video':5s} {'n':>3s} {'J':>6s} {'F':>6s} {'J&F':>6s} {'F2':>6s}")
    keys = sorted({(r["mode"], r["video"]) for r in rows}, key=lambda k: (k[0], VIDEOS.index(k[1])))
    for mode, video in keys:
        sel = [r for r in rows if r["mode"] == mode and r["video"] == video]
        j = np.mean([r["J"] for r in sel])
        f = np.mean([r["F"] for r in sel])
        f2 = np.mean([r["F2"] for r in sel])
        print(f"{mode:7s} {video:5s} {len(sel):3d} {j:6.3f} {f:6.3f} {(j + f) / 2:6.3f} {f2:6.3f}")


# ---------------------------------------------------------------- self-test

def self_test():
    for video in VIDEOS:
        for frame in ref_frames(video):
            gt = read_gt(os.path.join(MASKS_DIR, video, f"{frame:05d}.png"))
            assert j_score(gt, gt) == 1.0 and f_score(gt, gt) == 1.0, (video, frame)
            assert fp_fn(gt, gt) == (0, 0)
            empty = np.zeros_like(gt)
            assert j_score(empty, gt) == 0.0 and f_score(empty, gt) == 0.0
            assert fp_fn(empty, gt) == (0, int(gt.sum()))
    e = np.zeros((480, 854), bool)
    assert j_score(e, e) == 1.0 and f_score(e, e) == 1.0
    # a shift by 2 px keeps the boundary inside the 8 px tolerance -> F = 1, J < 1
    gt = read_gt(os.path.join(MASKS_DIR, "C", "00000.png"))
    shifted = np.roll(gt, 2, axis=1)
    assert f_score(shifted, gt) == 1.0 and j_score(shifted, gt) < 1.0
    # a shift by 30 px is outside the tolerance -> F clearly lower
    assert f_score(np.roll(gt, 30, axis=1), gt) < 0.5
    # strict F2: 2 px shift still inside, 5 px shift clearly penalised
    assert f_score(shifted, gt, bound_th=STRICT_PX) == 1.0
    assert f_score(np.roll(gt, 5, axis=1), gt, bound_th=STRICT_PX) < f_score(np.roll(gt, 5, axis=1), gt)
    print("self-test passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("method_dir", nargs="?", help="results/<method>")
    ap.add_argument("--self-test", action="store_true", help="run the metric tests on our masks")
    args = ap.parse_args()

    if args.self_test:
        self_test()
        return
    if not args.method_dir:
        ap.error("give results/<method> or --self-test")

    rows = evaluate_method(args.method_dir)
    if not rows:
        sys.exit(f"no predictions found in {args.method_dir}")
    out = os.path.join(args.method_dir, "scores.csv")
    write_csv(rows, out)
    print_summary(rows)
    print(f"wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
