"""Choose classical-tracker parameters using the selected DAVIS sequences."""

import csv
import itertools
import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
from PIL import Image

from tracker import step


ROOT = Path(__file__).resolve().parents[1]
SEQUENCE_OBJECT_IDS = {
    "hike": 1,
    "lucia": 1,
    "parkour": 1,
    "dance-twirl": 1,
    "breakdance": 1,
}


@dataclass(frozen=True)
class DavisSequence:
    name: str
    object_id: int
    frames: tuple[Path, ...]
    annotations: tuple[Path, ...]


def _read_frame(path: Path) -> np.ndarray:
    frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if frame is None:
        raise FileNotFoundError(f"Could not read DAVIS frame: {path}")
    return frame


def _read_mask(path: Path, object_id: int) -> np.ndarray:
    with Image.open(path) as image:
        labels = np.array(image)
    object_ids = np.unique(labels)
    unexpected = set(object_ids.tolist()) - {0, object_id}
    if unexpected:
        raise ValueError(f"{path} contains unexpected object IDs: {sorted(unexpected)}")
    return labels == object_id


def load_sequences() -> list[DavisSequence]:
    dataset_root = ROOT / "data" / "DAVIS"
    sequences: list[DavisSequence] = []
    for name, object_id in SEQUENCE_OBJECT_IDS.items():
        frame_dir = dataset_root / "JPEGImages" / "480p" / name
        annotation_dir = dataset_root / "Annotations" / "480p" / name
        frame_paths = tuple(sorted(frame_dir.glob("*.jpg")))
        annotation_paths = tuple(sorted(annotation_dir.glob("*.png")))
        if not frame_paths or not annotation_paths:
            raise FileNotFoundError(f"Missing DAVIS frames or annotations for {name}")
        if [path.stem for path in frame_paths] != [path.stem for path in annotation_paths]:
            raise ValueError(f"Frame and annotation names do not match for {name}")

        for annotation in annotation_paths:
            _read_mask(annotation, object_id)
        sequences.append(DavisSequence(name, object_id, frame_paths, annotation_paths))
    return sequences


def _score_configuration(
    method: str,
    params: dict,
    sequences: list[DavisSequence],
    j_score: Callable[[np.ndarray, np.ndarray], float],
    f_score: Callable[[np.ndarray, np.ndarray], float],
) -> dict[str, float | int]:
    j_values: list[float] = []
    f_values: list[float] = []

    for sequence in sequences:
        previous_frame = _read_frame(sequence.frames[0])
        mask = _read_mask(sequence.annotations[0], sequence.object_id)
        if mask.shape != previous_frame.shape[:2]:
            raise ValueError(f"Mask and frame dimensions differ in {sequence.name}")
        j_values.append(j_score(mask, mask))
        f_values.append(f_score(mask, mask))

        for frame_path, annotation_path in zip(
            sequence.frames[1:],
            sequence.annotations[1:],
        ):
            next_frame = _read_frame(frame_path)
            ground_truth = _read_mask(annotation_path, sequence.object_id)
            if ground_truth.shape != next_frame.shape[:2]:
                raise ValueError(f"Mask and frame dimensions differ in {sequence.name}")

            mask = step(method, previous_frame, mask, next_frame, params)
            j_values.append(j_score(mask, ground_truth))
            f_values.append(f_score(mask, ground_truth))
            previous_frame = next_frame

    mean_j = float(np.mean(j_values))
    mean_f = float(np.mean(f_values))
    return {
        "mean_j": mean_j,
        "mean_f": mean_f,
        "mean_jf": (mean_j + mean_f) / 2,
        "n_frames": len(j_values),
    }


def _candidate_row(
    stage: str,
    method: str,
    params: dict,
    scores: dict[str, float | int],
) -> dict[str, str | float | int]:
    flow = params["flow"]
    grabcut = params["grabcut"]
    return {
        "stage": stage,
        "method": method,
        "winsize": flow["winsize"],
        "levels": flow["levels"],
        "band": grabcut["band"],
        "iterations": grabcut["iterations"],
        **scores,
    }


def calibrate(
    j_score: Callable[[np.ndarray, np.ndarray], float],
    f_score: Callable[[np.ndarray, np.ndarray], float],
) -> None:
    config_path = ROOT / "code" / "config.json"
    with config_path.open(encoding="utf-8") as file:
        base_params: dict = json.load(file)
    sequences = load_sequences()
    rows: list[dict[str, str | float | int]] = []

    flow_results: list[tuple[dict, dict[str, float | int]]] = []
    for winsize, levels in itertools.product((9, 15, 21), (3, 5)):
        params = deepcopy(base_params)
        params["flow"]["winsize"] = winsize
        params["flow"]["levels"] = levels
        scores = _score_configuration("flow", params, sequences, j_score, f_score)
        flow_results.append((params, scores))
        rows.append(_candidate_row("flow", "flow", params, scores))
        print(f"Flow winsize={winsize}, levels={levels}: J&F={scores['mean_jf']:.4f}")

    best_flow, best_flow_scores = max(
        flow_results,
        key=lambda result: (result[1]["mean_jf"], result[1]["mean_j"]),
    )
    print(
        "Best flow: "
        f"winsize={best_flow['flow']['winsize']}, "
        f"levels={best_flow['flow']['levels']} "
        f"(J&F={best_flow_scores['mean_jf']:.4f})"
    )

    grabcut_results: list[tuple[dict, dict[str, float | int]]] = []
    for band, iterations in itertools.product((5, 10, 15), (1, 3, 5)):
        params = deepcopy(best_flow)
        params["grabcut"]["band"] = band
        params["grabcut"]["iterations"] = iterations
        scores = _score_configuration(
            "flow_grabcut",
            params,
            sequences,
            j_score,
            f_score,
        )
        grabcut_results.append((params, scores))
        rows.append(_candidate_row("grabcut", "flow_grabcut", params, scores))
        print(f"GrabCut band={band}, iterations={iterations}: J&F={scores['mean_jf']:.4f}")

    best_params, best_grabcut_scores = max(
        grabcut_results,
        key=lambda result: (result[1]["mean_jf"], result[1]["mean_j"]),
    )
    calibration_path = ROOT / "results" / "calibration.csv"
    calibration_path.parent.mkdir(parents=True, exist_ok=True)
    with calibration_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=(
                "stage",
                "method",
                "winsize",
                "levels",
                "band",
                "iterations",
                "mean_j",
                "mean_f",
                "mean_jf",
                "n_frames",
            ),
        )
        writer.writeheader()
        writer.writerows(rows)

    temporary_config = config_path.with_suffix(".json.tmp")
    temporary_config.write_text(
        json.dumps(best_params, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_config.replace(config_path)
    print(
        "Best GrabCut: "
        f"band={best_params['grabcut']['band']}, "
        f"iterations={best_params['grabcut']['iterations']} "
        f"(J&F={best_grabcut_scores['mean_jf']:.4f})"
    )
    print(f"Calibration grid written to {calibration_path}")
    print(f"Calibrated parameters written to {config_path}")


def main() -> None:
    try:
        from evaluate import f_score, j_score
    except ModuleNotFoundError as exc:
        if exc.name == "evaluate":
            raise SystemExit(
                "Calibration requires code/evaluate.py from Alp; "
                "wait for that file before running this script."
            ) from exc
        raise

    calibrate(j_score, f_score)


if __name__ == "__main__":
    main()
