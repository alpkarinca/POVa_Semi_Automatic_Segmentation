"""Per-frame image measurements on the reference frames (for H8).

Uses only the frames and our reference masks, no method output.
  brightness  mean grayscale value of the frame (0-255)
  color_dist  Euclidean distance between the mean Lab colour (OpenCV 8-bit scale)
              of the person and of a 15-pixel ring around the person
  speed       movement of the mask centre since the previous reference frame,
              divided by the number of frames in between (px/frame); empty for frame 0

Usage (from the repo root):
  python code/measurements.py
writes results/measurements.csv: video,frame,brightness,color_dist,speed
"""

import csv
import os

import cv2
import numpy as np

FRAMES_DIR = "frames"
MASKS_DIR = "masks"
OUT = os.path.join("results", "measurements.csv")
VIDEOS = ["C", "V1", "V2", "V3"]
RING = 15


def read_gt(path):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img.max(axis=2) > 0


def lab(frame_bgr):
    """OpenCV 8-bit Lab (L, a, b each 0..255). This is the scale used for the
    numbers in docs/hypotheses.md, so we keep it for consistency."""
    return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2Lab).astype(np.float64)


def color_dist(frame_bgr, mask):
    # ring = square dilation by RING px minus the mask (definition of docs/hypotheses.md)
    ring_k = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * RING + 1, 2 * RING + 1))
    ring = cv2.dilate(mask.astype(np.uint8), ring_k).astype(bool) & ~mask
    img = lab(frame_bgr)
    return float(np.linalg.norm(img[mask].mean(axis=0) - img[ring].mean(axis=0)))


def centre(mask):
    ys, xs = np.nonzero(mask)
    return np.array([xs.mean(), ys.mean()])


def main():
    rows = []
    for video in VIDEOS:
        refs = sorted(int(f[:-4]) for f in os.listdir(os.path.join(MASKS_DIR, video)) if f.endswith(".png"))
        prev = None
        for frame in refs:
            img = cv2.imread(os.path.join(FRAMES_DIR, video, f"{frame:05d}.jpg"))
            mask = read_gt(os.path.join(MASKS_DIR, video, f"{frame:05d}.png"))
            c = centre(mask)
            speed = ""
            if prev is not None:
                speed = round(float(np.linalg.norm(c - prev[1]) / (frame - prev[0])), 3)
            prev = (frame, c)
            rows.append(dict(video=video, frame=frame,
                             brightness=round(float(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).mean()), 2),
                             color_dist=round(color_dist(img, mask), 2),
                             speed=speed))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["video", "frame", "brightness", "color_dist", "speed"])
        w.writeheader()
        w.writerows(rows)

    print(f"{'video':5s} {'speed med/max':>14s} {'color_dist':>10s} {'brightness':>10s}")
    for video in VIDEOS:
        sel = [r for r in rows if r["video"] == video]
        sp = [r["speed"] for r in sel if r["speed"] != ""]
        print(f"{video:5s} {np.median(sp):6.1f} / {max(sp):5.1f} "
              f"{np.mean([r['color_dist'] for r in sel]):10.0f} {np.mean([r['brightness'] for r in sel]):10.0f}")
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
