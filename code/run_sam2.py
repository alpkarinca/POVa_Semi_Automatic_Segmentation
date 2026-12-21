"""Run SAM 2 (Hiera-B+) on our videos: full tracking and re-initialisation.

Usage (from the repo root):
  python code/run_sam2.py [--videos C V1 V2 V3] [--modes full reinit]

Output (see tasks/shared_rules.md):
  results/sam2/full/<video>/<frame>.png              frames 1 .. last
  results/sam2/reinit/<video>/<start>/<frame>.png    frames start+1 .. next reference frame
  results/sam2/runtime.csv                           video,mode,n_frames,ms_per_frame
Masks: single-channel PNG, 0 = background, 255 = person.
Runtime: only the propagation (MPS synchronised), not loading, init_state or file writing.
"""

import argparse
import csv
import os
import time

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

import cv2
import numpy as np
import torch
from sam2.build_sam import build_sam2_video_predictor

SAM2_DIR = os.environ.get("SAM2_DIR", os.path.expanduser("~/sam2"))
CONFIG = "configs/sam2.1/sam2.1_hiera_b+.yaml"
CHECKPOINT = os.path.join(SAM2_DIR, "checkpoints", "sam2.1_hiera_base_plus.pt")
FRAMES_DIR = "frames"
MASKS_DIR = "masks"
OUT_DIR = os.path.join("results", "sam2")
VIDEOS = ["C", "V1", "V2", "V3"]


def read_gt(path):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img.max(axis=2) > 0


def ref_frames(video):
    names = sorted(f for f in os.listdir(os.path.join(MASKS_DIR, video)) if f.endswith(".png"))
    return [int(os.path.splitext(f)[0]) for f in names]


def sync(device):
    if device.type == "mps":
        torch.mps.synchronize()


def track(predictor, state, start, mask, max_frames, device):
    """Start from `mask` at frame `start`, propagate forward.
    Returns ({frame: bool mask} for frames after start, propagation seconds)."""
    predictor.reset_state(state)
    predictor.add_new_mask(state, frame_idx=start, obj_id=1, mask=mask)
    gen = predictor.propagate_in_video(state, start_frame_idx=start,
                                       max_frame_num_to_track=max_frames)
    out, seconds = {}, 0.0
    while True:
        t0 = time.perf_counter()
        try:
            frame_idx, _, logits = next(gen)
        except StopIteration:
            break
        m = (logits[0, 0] > 0.0)
        sync(device)
        seconds += time.perf_counter() - t0
        if frame_idx != start:
            out[frame_idx] = m.cpu().numpy()
    return out, seconds


def save(masks, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for frame, m in masks.items():
        cv2.imwrite(os.path.join(out_dir, f"{frame:05d}.png"), m.astype(np.uint8) * 255)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", nargs="+", default=VIDEOS)
    ap.add_argument("--modes", nargs="+", default=["full", "reinit"], choices=["full", "reinit"])
    args = ap.parse_args()

    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"device: {device}")
    predictor = build_sam2_video_predictor(CONFIG, CHECKPOINT, device=device)

    runtime_path = os.path.join(OUT_DIR, "runtime.csv")
    runtime = {}
    if os.path.exists(runtime_path):
        with open(runtime_path) as fh:
            for r in csv.DictReader(fh):
                runtime[(r["video"], r["mode"])] = r

    with torch.inference_mode():
        for video in args.videos:
            frames_dir = os.path.join(FRAMES_DIR, video)
            n_frames = len([f for f in os.listdir(frames_dir) if f.endswith(".jpg")])
            refs = ref_frames(video)
            state = predictor.init_state(video_path=frames_dir, offload_video_to_cpu=True)

            if "full" in args.modes:
                gt0 = read_gt(os.path.join(MASKS_DIR, video, f"{refs[0]:05d}.png"))
                masks, sec = track(predictor, state, 0, gt0, n_frames - 1, device)
                assert len(masks) == n_frames - 1, (video, len(masks))
                save(masks, os.path.join(OUT_DIR, "full", video))
                ms = 1000 * sec / len(masks)
                runtime[(video, "full")] = dict(video=video, mode="full", n_frames=len(masks),
                                                ms_per_frame=round(ms, 2))
                print(f"{video} full: {len(masks)} frames, {ms:.1f} ms/frame")

            if "reinit" in args.modes:
                total_frames, total_sec = 0, 0.0
                for start, nxt in zip(refs[:-1], refs[1:]):
                    gt = read_gt(os.path.join(MASKS_DIR, video, f"{start:05d}.png"))
                    masks, sec = track(predictor, state, start, gt, nxt - start, device)
                    assert sorted(masks) == list(range(start + 1, nxt + 1)), (video, start)
                    save(masks, os.path.join(OUT_DIR, "reinit", video, f"{start:05d}"))
                    total_frames += len(masks)
                    total_sec += sec
                ms = 1000 * total_sec / total_frames
                runtime[(video, "reinit")] = dict(video=video, mode="reinit", n_frames=total_frames,
                                                  ms_per_frame=round(ms, 2))
                print(f"{video} reinit: {len(refs) - 1} intervals, {total_frames} frames, {ms:.1f} ms/frame")

            del state
            if device.type == "mps":
                torch.mps.empty_cache()

            os.makedirs(OUT_DIR, exist_ok=True)
            with open(runtime_path, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=["video", "mode", "n_frames", "ms_per_frame"])
                w.writeheader()
                for v in VIDEOS:
                    for mode in ("full", "reinit"):
                        if (v, mode) in runtime:
                            w.writerow(runtime[(v, mode)])


if __name__ == "__main__":
    main()
