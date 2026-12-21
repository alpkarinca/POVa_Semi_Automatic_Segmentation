# Task: Alp: SAM 2 and evaluation

**Read [../shared_rules.md](../shared_rules.md) first.** All folder names, formats and function signatures come from there; follow them exactly. Giulia works on the classical tracker at the same time, so this task must not wait for or depend on her results.

## Your files (only you edit these)
- `code/evaluate.py`
- `code/run_sam2.py`
- `code/measurements.py`
- `code/install_sam2.sh`

## Steps

### 0. Install SAM 2 (in the background, first)
`code/install_sam2.sh`:
- Clone `https://github.com/facebookresearch/sam2` **outside the repo** (e.g. `~/sam2`) and install it with `SAM2_BUILD_CUDA=0 pip install -e .`
- Download `sam2.1_hiera_base_plus.pt` to `checkpoints/` in the repo (git-ignored).
- Our system Python is 3.14 (torch 2.15, MPS works). If SAM 2 does not install on 3.14, make a venv with Python 3.12 and write that into the script.
- Check that MPS works: `torch.backends.mps.is_available()`.

### 1. `code/evaluate.py`
Signatures and CSV format are in the shared rules.
- `j_score`: IoU; both empty → 1.0.
- `f_score`: the **DAVIS boundary F-measure** (reference [2] in the proposal). Boundary maps of pred and gt (one-pixel contour), match them with a tolerance of `bound_th = 0.008 × image diagonal` (≈ 8 px at 854×480) by dilating with a disk, then precision, recall and F. Follow the official DAVIS implementation (`davis2017-evaluation`, `f_boundary`); both empty → 1.0.
- `fp_fn`: pixel counts.
- CLI: `python code/evaluate.py results/<method>` → `results/<method>/scores.csv`. Evaluated frames: reference frames only, never `00000` and never the start frame of a re-init interval.
- Test: every mask of `C` against itself gives J = F = 1, FP = FN = 0; an empty mask against a mask gives J = 0.

### 2. `code/run_sam2.py`
`python code/run_sam2.py [--videos C V1 V2 V3]`, device MPS:
- SAM 2 video predictor (`build_sam2_video_predictor`, config `configs/sam2.1/sam2.1_hiera_b+.yaml`), `init_state(video_path="frames/<video>")` (our JPG names already fit). If memory is a problem, use `offload_video_to_cpu=True`.
- **Full tracking:** `add_new_mask` with `masks/<video>/00000.png` at frame 0, `propagate_in_video`; save frames 1 … last.
- **Re-initialisation:** for each reference frame `start` except the last: `reset_state`, `add_new_mask` with that reference mask at `start`, `propagate_in_video(start_frame_idx=start, max_frame_num_to_track=next_ref - start)`; save frames `start+1 … next_ref`.
- Mask = logits > 0. Save single-channel 0/255 PNGs in the folders from the shared rules.
- Runtime: time only the propagation loop → `results/sam2/runtime.csv`. On MPS, call `torch.mps.synchronize()` before reading the timer.

### 3. Evaluate SAM 2
`python code/evaluate.py results/sam2` → `results/sam2/scores.csv`. This is a real result (the SAM 2 rows of our tables) and the first real test of `evaluate.py`. Look at a few overlays where J is lowest.

### 4. `code/measurements.py` (if time allows; for H8)
For every reference frame of our 4 videos, using only the frame and our reference mask:
- mean brightness of the frame (grayscale, 0–255),
- person vs surroundings colour distance: mean Lab colour of the mask vs a 15-pixel ring around it (same definition as in [docs/hypotheses.md](../../docs/hypotheses.md)),
- person speed: movement of the mask centre since the previous reference frame, divided by the number of frames (px/frame).

Write `results/measurements.csv`: `video,frame,brightness,color_dist,speed`. (Flow magnitude per frame needs the calibrated flow, so it comes later.)

## Done when
- [x] SAM 2 is installed and runs on MPS. (Python 3.14 works, no venv needed; repo and checkpoints in `~/sam2`.)
- [x] `evaluate.py` passes the tests above and has exactly the interface from the shared rules. Added a strict `F2` column (2 px tolerance), because the official F saturates near 1 on our small person.
- [x] SAM 2 full + reinit is done for all 4 videos, with `scores.csv` and `runtime.csv`.
- [x] (optional) `measurements.csv`. Values match the table in `docs/hypotheses.md` (colour distance uses OpenCV 8-bit Lab and a square 15 px ring, as there).
- [x] Your files, the predicted PNGs and the CSVs are committed (not the checkpoint).

**Status (21 Dec):** done, commit `30b81a6`.

| Video | J (full) | F | F2 | J (reinit) | ms/frame (full, MPS) |
|---|---|---|---|---|---|
| C | 0.962 | 1.000 | 0.992 | 0.960 | 854 |
| V1 | 0.952 | 0.998 | 0.980 | 0.954 | 867 |
| V2 | 0.881 | 0.967 | 0.713 | 0.888 | 863 |
| V3 | 0.951 | 0.998 | 0.972 | 0.951 | 887 |
