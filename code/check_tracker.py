"""Create a few visual checks for the classical tracker on video C."""

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from tracker import step


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINTS = {20, 40, 60}


def _read_frame(index: int) -> np.ndarray:
    path = ROOT / "frames" / "C" / f"{index:05d}.jpg"
    frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if frame is None:
        raise FileNotFoundError(f"Could not read frame: {path}")
    return frame


def _read_initial_mask() -> np.ndarray:
    path = ROOT / "masks" / "C" / "00000.png"
    color_mask = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if color_mask is None:
        raise FileNotFoundError(f"Could not read reference mask: {path}")
    return color_mask.max(axis=2) > 0


def _save_overlay(path: Path, frame: np.ndarray, mask: np.ndarray) -> None:
    overlay = frame.copy()
    overlay[mask] = (0, 0, 255)
    image = cv2.addWeighted(frame, 0.65, overlay, 0.35, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(path), image):
        raise OSError(f"Could not write overlay: {path}")


def check(params: dict[str, Any]) -> None:
    first_frame = _read_frame(0)
    empty = np.zeros(first_frame.shape[:2], dtype=bool)
    empty_result = step("flow", first_frame, empty, first_frame, params)
    if empty_result.shape != empty.shape or empty_result.any():
        raise AssertionError("An empty input mask must stay empty")

    border_mask = np.zeros(first_frame.shape[:2], dtype=bool)
    border_mask[:60, :60] = True
    border_result = step("flow_grabcut", first_frame, border_mask, first_frame, params)
    if border_result.shape != border_mask.shape or not border_result.any():
        raise AssertionError("Border-touching mask did not safely produce a mask")

    for method in ("flow", "flow_grabcut"):
        previous_frame = first_frame
        mask = _read_initial_mask()
        if mask.shape != first_frame.shape[:2]:
            raise ValueError("Initial mask and C frame dimensions differ")
        for index in range(1, max(CHECKPOINTS) + 1):
            next_frame = _read_frame(index)
            mask = step(method, previous_frame, mask, next_frame, params)
            previous_frame = next_frame
            if mask.shape != next_frame.shape[:2] or mask.dtype != np.bool_:
                raise AssertionError(f"{method} returned an invalid mask at frame {index}")
            if index in CHECKPOINTS:
                output = ROOT / "results" / "check_tracker" / f"{method}_{index:05d}.png"
                _save_overlay(output, next_frame, mask)
                print(f"Saved {output}")

    print("Empty-mask and border checks passed. Inspect the saved C overlays.")


def main() -> None:
    config_path = ROOT / "code" / "config.json"
    with config_path.open(encoding="utf-8") as file:
        params: dict[str, Any] = json.load(file)
    check(params)


if __name__ == "__main__":
    main()
