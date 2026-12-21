"""Run one classical tracking method on the project videos."""

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from tracker import step


ROOT = Path(__file__).resolve().parents[1]
VIDEOS = ("C", "V1", "V2", "V3")


def _read_frame(path: Path) -> np.ndarray:
    frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if frame is None:
        raise FileNotFoundError(f"Could not read frame: {path}")
    return frame


def _read_mask(path: Path) -> np.ndarray:
    color_mask = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if color_mask is None:
        raise FileNotFoundError(f"Could not read reference mask: {path}")
    return color_mask.max(axis=2) > 0


def _frame_paths(video: str) -> list[Path]:
    directory = ROOT / "frames" / video
    paths = sorted(directory.glob("*.jpg"))
    if not paths:
        raise FileNotFoundError(f"No extracted frames found in {directory}")
    for index, path in enumerate(paths):
        if path.name != f"{index:05d}.jpg":
            raise ValueError(f"Frame sequence is not contiguous at {path}")
    return paths


def _write_mask(path: Path, mask: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    written = cv2.imwrite(str(path), mask.astype(np.uint8) * 255)
    if not written:
        raise OSError(f"Could not write predicted mask: {path}")


def _run_full(
    method: str,
    video: str,
    params: dict[str, Any],
    output_root: Path,
) -> tuple[int, float]:
    frames = _frame_paths(video)
    references = ROOT / "masks" / video
    mask = _read_mask(references / "00000.png")
    previous_frame = _read_frame(frames[0])
    if mask.shape != previous_frame.shape[:2]:
        raise ValueError(f"Initial mask and frame dimensions differ for {video}")

    elapsed = 0.0
    for index in range(1, len(frames)):
        next_frame = _read_frame(frames[index])
        started = time.perf_counter()
        next_mask = step(method, previous_frame, mask, next_frame, params)
        elapsed += time.perf_counter() - started
        _write_mask(output_root / "full" / video / f"{index:05d}.png", next_mask)
        previous_frame, mask = next_frame, next_mask
    return len(frames) - 1, elapsed


def _run_reinit(
    method: str,
    video: str,
    params: dict[str, Any],
    output_root: Path,
) -> tuple[int, float]:
    frames = _frame_paths(video)
    references_dir = ROOT / "masks" / video
    references = sorted(
        (int(path.stem), path)
        for path in references_dir.glob("*.png")
        if path.stem.isdigit()
    )
    if len(references) < 2 or references[0][0] != 0:
        raise ValueError(f"{video} needs at least two reference masks, starting at frame 0")
    if references[-1][0] >= len(frames):
        raise ValueError(f"Reference frame outside extracted video: {video}")

    processed = 0
    elapsed = 0.0
    for (start, start_mask_path), (end, _) in zip(references, references[1:]):
        previous_frame = _read_frame(frames[start])
        mask = _read_mask(start_mask_path)
        if mask.shape != previous_frame.shape[:2]:
            raise ValueError(f"Reference mask and frame dimensions differ for {video}:{start}")

        for index in range(start + 1, end + 1):
            next_frame = _read_frame(frames[index])
            started = time.perf_counter()
            next_mask = step(method, previous_frame, mask, next_frame, params)
            elapsed += time.perf_counter() - started
            _write_mask(
                output_root / "reinit" / video / f"{start:05d}" / f"{index:05d}.png",
                next_mask,
            )
            previous_frame, mask = next_frame, next_mask
            processed += 1
    return processed, elapsed


def run(method: str, videos: list[str]) -> None:
    config_path = ROOT / "code" / "config.json"
    with config_path.open(encoding="utf-8") as file:
        params: dict[str, Any] = json.load(file)

    output_root = ROOT / "results" / method
    runtime_rows: list[dict[str, Any]] = []
    for video in videos:
        for mode in ("full", "reinit"):
            if mode == "full":
                n_frames, elapsed = _run_full(method, video, params, output_root)
            else:
                n_frames, elapsed = _run_reinit(method, video, params, output_root)
            runtime_rows.append(
                {
                    "video": video,
                    "mode": mode,
                    "n_frames": n_frames,
                    "ms_per_frame": round(elapsed * 1000 / n_frames, 3) if n_frames else 0.0,
                }
            )
            print(f"{video} {mode}: {n_frames} frames")

    runtime_path = output_root / "runtime.csv"
    runtime_path.parent.mkdir(parents=True, exist_ok=True)
    with runtime_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=("video", "mode", "n_frames", "ms_per_frame"),
        )
        writer.writeheader()
        writer.writerows(runtime_rows)
    print(f"Runtime written to {runtime_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("copy", "flow", "flow_grabcut"))
    parser.add_argument("--videos", nargs="+", choices=VIDEOS, default=list(VIDEOS))
    args = parser.parse_args()
    run(args.method, args.videos)


if __name__ == "__main__":
    main()
