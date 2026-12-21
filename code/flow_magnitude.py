"""Measure backward optical-flow magnitudes on annotated project frames."""

import csv
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
VIDEOS = ("C", "V1", "V2", "V3")
BACKGROUND_MARGIN = 15


def _read_frame(path: Path) -> np.ndarray:
    frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if frame is None:
        raise FileNotFoundError(f"Could not read frame: {path}")
    return frame


def _read_reference_mask(path: Path) -> np.ndarray:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Could not read reference mask: {path}")
    return image.max(axis=2) > 0


def _reference_frames(video: str) -> list[int]:
    mask_dir = ROOT / "masks" / video
    frames = sorted(
        int(path.stem)
        for path in mask_dir.glob("*.png")
        if path.stem.isdigit()
    )
    if not frames or frames[0] != 0:
        raise ValueError(f"{video} reference masks must include frame 0")
    return frames


def measure() -> list[dict[str, str | int | float]]:
    config_path = ROOT / "code" / "config.json"
    with config_path.open(encoding="utf-8") as file:
        config: dict[str, Any] = json.load(file)
    flow_params = config.get("flow")
    if not isinstance(flow_params, dict):
        raise ValueError("code/config.json must contain a flow parameter object")

    required = ("pyr_scale", "levels", "winsize", "iterations", "poly_n", "poly_sigma")
    missing = [key for key in required if key not in flow_params]
    if missing:
        raise ValueError(f"Missing locked flow parameters: {', '.join(missing)}")

    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (2 * BACKGROUND_MARGIN + 1, 2 * BACKGROUND_MARGIN + 1),
    )
    rows: list[dict[str, str | int | float]] = []

    for video in VIDEOS:
        for frame_index in _reference_frames(video):
            if frame_index == 0:
                continue

            previous = _read_frame(ROOT / "frames" / video / f"{frame_index - 1:05d}.jpg")
            current = _read_frame(ROOT / "frames" / video / f"{frame_index:05d}.jpg")
            person_mask = _read_reference_mask(
                ROOT / "masks" / video / f"{frame_index:05d}.png"
            )
            if previous.shape != current.shape:
                raise ValueError(f"Adjacent frame dimensions differ for {video}:{frame_index}")
            if person_mask.shape != current.shape[:2]:
                raise ValueError(f"Reference mask and frame dimensions differ for {video}:{frame_index}")
            if not np.any(person_mask):
                raise ValueError(f"Reference mask is empty for {video}:{frame_index}")

            gray_current = cv2.cvtColor(current, cv2.COLOR_BGR2GRAY)
            gray_previous = cv2.cvtColor(previous, cv2.COLOR_BGR2GRAY)
            backward_flow = cv2.calcOpticalFlowFarneback(
                gray_current,
                gray_previous,
                None,
                float(flow_params["pyr_scale"]),
                int(flow_params["levels"]),
                int(flow_params["winsize"]),
                int(flow_params["iterations"]),
                int(flow_params["poly_n"]),
                float(flow_params["poly_sigma"]),
                0,
            )
            magnitude = cv2.magnitude(backward_flow[..., 0], backward_flow[..., 1])

            background_exclusion = cv2.dilate(person_mask.astype(np.uint8), kernel).astype(bool)
            background_mask = ~background_exclusion
            if not np.any(background_mask):
                raise ValueError(f"No background pixels remain for {video}:{frame_index}")

            rows.append(
                {
                    "video": video,
                    "frame": frame_index,
                    "flow_mag_person": round(float(magnitude[person_mask].mean()), 6),
                    "flow_mag_background": round(float(magnitude[background_mask].mean()), 6),
                }
            )

    return rows


def main() -> None:
    rows = measure()
    output_path = ROOT / "results" / "flow_magnitude.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=("video", "frame", "flow_mag_person", "flow_mag_background"),
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {output_path}")
    v3_slow = [row["flow_mag_person"] for row in rows if row["video"] == "V3" and row["frame"] < 255]
    v3_fast = [row["flow_mag_person"] for row in rows if row["video"] == "V3" and row["frame"] >= 255]
    if v3_slow and v3_fast:
        print(
            "V3 mean flow magnitude: "
            f"before frame 255 = {np.mean(v3_slow):.3f}, "
            f"from frame 255 = {np.mean(v3_fast):.3f} px/frame"
        )
        if np.mean(v3_fast) <= np.mean(v3_slow):
            raise RuntimeError("V3 flow magnitude did not increase after frame 255")


if __name__ == "__main__":
    main()
