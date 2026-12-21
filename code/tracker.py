"""Classical mask-propagation methods used by the video-tracking experiments."""

from collections.abc import Mapping
from typing import Any

import cv2
import numpy as np


def step(
    method: str,
    frame_t: np.ndarray,
    mask_t: np.ndarray,
    frame_t1: np.ndarray,
    params: Mapping[str, Any],
) -> np.ndarray:
    """Propagate a boolean mask from ``frame_t`` to ``frame_t1``."""
    if method not in {"copy", "flow", "flow_grabcut"}:
        raise ValueError(f"Unknown tracking method: {method}")

    mask = np.asarray(mask_t, dtype=bool)
    if mask.ndim != 2:
        raise ValueError("mask_t must be a two-dimensional HxW array")

    if method == "copy" or not np.any(mask):
        return mask.copy()

    frame = np.asarray(frame_t)
    next_frame = np.asarray(frame_t1)
    if frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError("frame_t must be a BGR HxWx3 image")
    if next_frame.ndim != 3 or next_frame.shape[2] != 3:
        raise ValueError("frame_t1 must be a BGR HxWx3 image")
    if frame.shape[:2] != mask.shape or next_frame.shape[:2] != mask.shape:
        raise ValueError("Both frames and mask_t must have matching dimensions")
    if frame.dtype != np.uint8 or next_frame.dtype != np.uint8:
        raise ValueError("Frames must use uint8 pixels")

    flow_mask = _warp_mask(frame, mask, next_frame, params)
    if not np.any(flow_mask):
        return mask.copy()
    if method == "flow":
        return flow_mask

    return _refine_with_grabcut(next_frame, flow_mask, params)


def _warp_mask(
    frame_t: np.ndarray,
    mask_t: np.ndarray,
    frame_t1: np.ndarray,
    params: Mapping[str, Any],
) -> np.ndarray:
    flow_params = _section(params, "flow")
    gray_t = cv2.cvtColor(frame_t, cv2.COLOR_BGR2GRAY)
    gray_t1 = cv2.cvtColor(frame_t1, cv2.COLOR_BGR2GRAY)

    backward_flow = cv2.calcOpticalFlowFarneback(
        gray_t1,
        gray_t,
        None,
        _number(flow_params, "pyr_scale", minimum=0.0),
        _integer(flow_params, "levels", minimum=1),
        _integer(flow_params, "winsize", minimum=1),
        _integer(flow_params, "iterations", minimum=1),
        _integer(flow_params, "poly_n", minimum=3),
        _number(flow_params, "poly_sigma", minimum=0.0),
        0,
    )

    height, width = mask_t.shape
    grid_x, grid_y = np.meshgrid(
        np.arange(width, dtype=np.float32),
        np.arange(height, dtype=np.float32),
    )
    map_x = grid_x + backward_flow[..., 0]
    map_y = grid_y + backward_flow[..., 1]
    warped = cv2.remap(
        mask_t.astype(np.float32),
        map_x,
        map_y,
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    return warped >= 0.5


def _refine_with_grabcut(
    frame: np.ndarray,
    warped_mask: np.ndarray,
    params: Mapping[str, Any],
) -> np.ndarray:
    grabcut_params = _section(params, "grabcut")
    band = _integer(grabcut_params, "band", minimum=1)
    iterations = _integer(grabcut_params, "iterations", minimum=1)
    roi_margin = _integer(grabcut_params, "roi_margin", minimum=0)

    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (2 * band + 1, 2 * band + 1),
    )
    mask_u8 = warped_mask.astype(np.uint8)
    dilated = cv2.dilate(mask_u8, kernel).astype(bool)
    sure_foreground = cv2.erode(mask_u8, kernel).astype(bool)
    if not np.any(sure_foreground):
        return warped_mask.copy()

    ys, xs = np.nonzero(dilated)
    if xs.size == 0:
        return warped_mask.copy()

    height, width = warped_mask.shape
    x0 = max(int(xs.min()) - roi_margin, 0)
    y0 = max(int(ys.min()) - roi_margin, 0)
    x1 = min(int(xs.max()) + 1 + roi_margin, width)
    y1 = min(int(ys.max()) + 1 + roi_margin, height)

    roi_mask = np.full((y1 - y0, x1 - x0), cv2.GC_BGD, dtype=np.uint8)
    roi_warped = warped_mask[y0:y1, x0:x1]
    roi_dilated = dilated[y0:y1, x0:x1]
    roi_sure_foreground = sure_foreground[y0:y1, x0:x1]

    roi_mask[roi_dilated & ~roi_warped] = cv2.GC_PR_BGD
    roi_mask[roi_warped & ~roi_sure_foreground] = cv2.GC_PR_FGD
    roi_mask[roi_sure_foreground] = cv2.GC_FGD
    if not np.any(roi_mask == cv2.GC_BGD):
        return warped_mask.copy()

    background_model = np.zeros((1, 65), dtype=np.float64)
    foreground_model = np.zeros((1, 65), dtype=np.float64)
    try:
        cv2.grabCut(
            frame[y0:y1, x0:x1],
            roi_mask,
            None,
            background_model,
            foreground_model,
            iterations,
            cv2.GC_INIT_WITH_MASK,
        )
    except cv2.error:
        return warped_mask.copy()

    roi_result = (roi_mask == cv2.GC_FGD) | (roi_mask == cv2.GC_PR_FGD)
    if not np.any(roi_result):
        return warped_mask.copy()

    result = np.zeros_like(warped_mask, dtype=bool)
    result[y0:y1, x0:x1] = roi_result
    return result


def _section(params: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    value = params.get(name)
    if not isinstance(value, Mapping):
        raise ValueError(f"params[{name!r}] must be a mapping")
    return value


def _integer(params: Mapping[str, Any], name: str, minimum: int) -> int:
    value = params.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"params[{name!r}] must be an integer >= {minimum}")
    return value


def _number(params: Mapping[str, Any], name: str, minimum: float) -> float:
    value = params.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= minimum:
        raise ValueError(f"params[{name!r}] must be a number > {minimum}")
    return float(value)
