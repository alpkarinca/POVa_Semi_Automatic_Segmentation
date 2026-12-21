"""Create method-comparison overlays at track loss and a later reference frame."""

import csv
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[1]
VIDEOS = ("C", "V1", "V2", "V3")
VIDEO_LABELS = {
    "C": "C (control)",
    "V1": "V1 (camouflage)",
    "V2": "V2 (low light)",
    "V3": "V3 (acceleration)",
}
METHODS = ("copy", "flow", "flow_grabcut", "sam2")
METHOD_LABELS = {
    "copy": "Copy",
    "flow": "Flow Only",
    "flow_grabcut": "Flow + GrabCut",
    "sam2": "SAM 2",
}
METHOD_COLORS = {
    "copy": "#9e9e9e",
    "flow": "#257de0",
    "flow_grabcut": "#f47230",
    "sam2": "#00b894",
}
COLORS_RGB = {
    "TP": (0, 210, 0),
    "FP": (235, 0, 0),
    "FN": (0, 80, 255),
}
OVERLAY_ALPHA = 0.48
CROP_MARGIN = 55


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Required score CSV is missing: {path}")
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _read_frame(video: str, frame_index: int) -> np.ndarray:
    path = ROOT / "frames" / video / f"{frame_index:05d}.jpg"
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Could not read frame: {path}")
    return image


def _read_ground_truth(video: str, frame_index: int) -> np.ndarray:
    path = ROOT / "masks" / video / f"{frame_index:05d}.png"
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Could not read reference mask: {path}")
    return image.max(axis=2) > 0


def _read_prediction(method: str, video: str, frame_index: int) -> np.ndarray:
    path = ROOT / "results" / method / "full" / video / f"{frame_index:05d}.png"
    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise FileNotFoundError(f"Could not read predicted mask: {path}")
    return image > 127


def _full_scores() -> dict[tuple[str, str, int], float]:
    scores: dict[tuple[str, str, int], float] = {}
    for method in METHODS:
        for row in _read_csv(ROOT / "results" / method / "scores.csv"):
            if row["mode"] != "full":
                continue
            key = (method, row["video"], int(row["frame"]))
            if key in scores:
                raise ValueError(f"Duplicate full-tracking score for {key}")
            scores[key] = float(row["J"])
    return scores


def _reference_frames(video: str) -> list[int]:
    mask_dir = ROOT / "masks" / video
    frames = sorted(
        int(path.stem)
        for path in mask_dir.glob("*.png")
        if path.stem.isdigit()
    )
    if not frames:
        raise FileNotFoundError(f"No reference masks found in {mask_dir}")
    return frames


def _select_frames(
    scores: dict[tuple[str, str, int], float],
) -> dict[str, tuple[int, int]]:
    selected: dict[str, tuple[int, int]] = {}
    for video in VIDEOS:
        references = _reference_frames(video)
        losses = []
        for frame_index in references:
            if frame_index == 0:
                continue
            key = ("flow_grabcut", video, frame_index)
            if key not in scores:
                raise KeyError(f"No full-tracking J score found for {key}")
            if scores[key] < 0.5:
                losses.append(frame_index)
        if not losses:
            raise ValueError(f"Flow + GrabCut never loses the track in {video}")
        loss_frame = losses[0]
        later = [frame_index for frame_index in references if frame_index > loss_frame]
        if not later:
            raise ValueError(f"No reference frame after track loss in {video}")
        selected[video] = (loss_frame, later[0])
    return selected


def _crop_bounds(mask: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.nonzero(mask)
    if xs.size == 0:
        raise ValueError("Cannot crop around an empty reference mask")
    height, width = mask.shape
    x0 = max(int(xs.min()) - CROP_MARGIN, 0)
    y0 = max(int(ys.min()) - CROP_MARGIN, 0)
    x1 = min(int(xs.max()) + 1 + CROP_MARGIN, width)
    y1 = min(int(ys.max()) + 1 + CROP_MARGIN, height)
    return x0, y0, x1, y1


def _check_score(prediction: np.ndarray, ground_truth: np.ndarray, recorded_j: float, key: tuple[str, str, int]) -> None:
    union = np.logical_or(prediction, ground_truth).sum()
    actual_j = 1.0 if union == 0 else float(np.logical_and(prediction, ground_truth).sum() / union)
    if abs(actual_j - recorded_j) > 0.000011:
        raise ValueError(
            f"Score mismatch for {key}: CSV has {recorded_j:.5f}, "
            f"predicted/reference masks give {actual_j:.5f}"
        )


def _overlay_rgb(
    frame_bgr: np.ndarray,
    prediction: np.ndarray,
    ground_truth: np.ndarray,
    video: str,
) -> np.ndarray:
    display_frame = (
        cv2.convertScaleAbs(frame_bgr, alpha=3)
        if video == "V2"
        else frame_bgr
    )
    rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
    result = rgb.astype(np.float32)
    true_positive = prediction & ground_truth
    false_positive = prediction & ~ground_truth
    false_negative = ~prediction & ground_truth
    for mask, color in (
        (true_positive, COLORS_RGB["TP"]),
        (false_positive, COLORS_RGB["FP"]),
        (false_negative, COLORS_RGB["FN"]),
    ):
        if np.any(mask):
            result[mask] = (
                (1.0 - OVERLAY_ALPHA) * result[mask]
                + OVERLAY_ALPHA * np.asarray(color, dtype=np.float32)
            )
    return np.clip(result, 0, 255).astype(np.uint8)


def _legend_handles() -> list[Patch]:
    return [
        Patch(facecolor=np.asarray(color) / 255.0, label=label)
        for label, color in COLORS_RGB.items()
    ]


def _draw_video_frame(
    video: str,
    frame_index: int,
    scores: dict[tuple[str, str, int], float],
    output_path: Path,
) -> None:
    frame = _read_frame(video, frame_index)
    ground_truth = _read_ground_truth(video, frame_index)
    if frame.shape[:2] != ground_truth.shape:
        raise ValueError(f"Frame and ground truth dimensions differ for {video}:{frame_index}")
    crop_x0, crop_y0, crop_x1, crop_y1 = _crop_bounds(ground_truth)

    figure, axes = plt.subplots(1, len(METHODS), figsize=(16, 5))
    for axis, method in zip(axes, METHODS):
        prediction = _read_prediction(method, video, frame_index)
        if prediction.shape != ground_truth.shape:
            raise ValueError(f"Prediction dimensions differ for {method} {video}:{frame_index}")
        key = (method, video, frame_index)
        recorded_j = scores.get(key)
        if recorded_j is None:
            raise KeyError(f"No full-tracking J score found for {key}")
        _check_score(prediction, ground_truth, recorded_j, key)
        overlay = _overlay_rgb(frame, prediction, ground_truth, video)
        crop = overlay[crop_y0:crop_y1, crop_x0:crop_x1]
        axis.imshow(crop)
        axis.set_title(
            f"{METHOD_LABELS[method]}\nJ = {recorded_j:.3f}",
            color=METHOD_COLORS[method],
        )
        axis.axis("off")

    if video == "V2":
        title = (
            f"{VIDEO_LABELS[video]}; displayed frame brightened x3"
            f" - frame {frame_index:05d}"
        )
    else:
        title = f"{VIDEO_LABELS[video]} - frame {frame_index:05d}"
    figure.suptitle(title, fontsize=14)
    figure.subplots_adjust(top=0.80, bottom=0.20, wspace=0.08)
    figure.legend(
        handles=_legend_handles(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.01),
        ncol=3,
        title="Overlay pixels",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(figure)


def _draw_summary_grid(
    selected: dict[str, tuple[int, int]],
    scores: dict[tuple[str, str, int], float],
    output_path: Path,
) -> None:
    figure, axes = plt.subplots(
        nrows=len(VIDEOS),
        ncols=len(METHODS),
        figsize=(16, 13),
    )
    for row_index, video in enumerate(VIDEOS):
        loss_frame, _ = selected[video]
        frame = _read_frame(video, loss_frame)
        ground_truth = _read_ground_truth(video, loss_frame)
        if frame.shape[:2] != ground_truth.shape:
            raise ValueError(f"Frame and ground truth dimensions differ for {video}:{loss_frame}")
        crop_x0, crop_y0, crop_x1, crop_y1 = _crop_bounds(ground_truth)

        for column_index, method in enumerate(METHODS):
            axis = axes[row_index, column_index]
            prediction = _read_prediction(method, video, loss_frame)
            if prediction.shape != ground_truth.shape:
                raise ValueError(f"Prediction dimensions differ for {method} {video}:{loss_frame}")
            key = (method, video, loss_frame)
            recorded_j = scores.get(key)
            if recorded_j is None:
                raise KeyError(f"No full-tracking J score found for {key}")
            _check_score(prediction, ground_truth, recorded_j, key)
            overlay = _overlay_rgb(frame, prediction, ground_truth, video)
            crop = overlay[crop_y0:crop_y1, crop_x0:crop_x1]
            axis.imshow(crop)
            axis.set_title(
                f"{METHOD_LABELS[method]} | J = {recorded_j:.3f}",
                color=METHOD_COLORS[method],
            )
            axis.axis("off")

        row_label = f"{VIDEO_LABELS[video]}\nframe {loss_frame:05d}"
        if video == "V2":
            row_label += "\ndisplayed x3"
        axes[row_index, 0].text(
            -0.18,
            0.5,
            row_label,
            transform=axes[row_index, 0].transAxes,
            ha="right",
            va="center",
            clip_on=False,
            fontsize=10,
        )

    figure.suptitle(
        "Full-tracking masks at Flow + GrabCut track loss (V2 displayed x3)",
        fontsize=15,
    )
    figure.subplots_adjust(
        left=0.17,
        right=0.99,
        top=0.93,
        bottom=0.08,
        wspace=0.08,
        hspace=0.28,
    )
    figure.legend(
        handles=_legend_handles(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.005),
        ncol=3,
        title="Overlay pixels",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(figure)


def generate() -> dict[str, tuple[int, int]]:
    scores = _full_scores()
    selected = _select_frames(scores)
    figures_dir = ROOT / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    for video, (loss_frame, later_frame) in selected.items():
        for frame_index in (loss_frame, later_frame):
            output_path = figures_dir / f"overlay_{video}_{frame_index:05d}.png"
            _draw_video_frame(video, frame_index, scores, output_path)
            print(f"Wrote {output_path}")
        print(f"{video}: Flow + GrabCut first J<0.5 at {loss_frame}, later reference {later_frame}")

    grid_path = figures_dir / "overlay_grid.png"
    _draw_summary_grid(selected, scores, grid_path)
    print(f"Wrote {grid_path}")
    return selected


def main() -> None:
    generate()


if __name__ == "__main__":
    main()
