# Shared rules (read before starting your task)

Alp and Giulia work at the same time on two separate tasks ([alp/task.md](alp/task.md), [giulia/task.md](giulia/task.md)). Neither task needs the other's results. That only works if both sides follow the rules below exactly. **Do not change a rule alone:** if one has to change, tell the other person first.

Context: [docs/roadmap.md](../docs/roadmap.md), [docs/hypotheses.md](../docs/hypotheses.md), [docs_plan_status/status_and_plan.md](../docs_plan_status/status_and_plan.md).

## 1. What is used for what
- **Experiments and all result tables:** only our 4 videos (`frames/C|V1|V2|V3/`) and our 78 reference masks (`masks/`).
- **DAVIS 2017:** only to choose the parameters of the classical tracker (calibration). It never appears in a result table.
- **SAM 2:** no parameters to tune, so it runs directly on our videos.

## 2. Data on disk
| What | Where | Format |
|---|---|---|
| Frames | `frames/<video>/00000.jpg …` | 854×480 BGR JPG, numbered from 0 |
| Reference masks | `masks/<video>/<frame>.png` | **3-channel** colour PNG; black = background, any colour = person |
| Videos | `C`, `V1`, `V2`, `V3` | C 344, V1 374, V2 274, V3 317 frames |
| DAVIS | `data/DAVIS/` (git-ignored) | `JPEGImages/480p/<seq>/`, `Annotations/480p/<seq>/` (palette PNG, pixel value = object id) |

Reading our reference masks (everyone uses exactly this):
```python
gt = cv2.imread(path, cv2.IMREAD_COLOR).max(axis=2) > 0   # bool H×W
```
Reading a DAVIS mask for object `k`:
```python
gt = np.array(PIL.Image.open(path)) == k                  # bool H×W
```

## 3. Methods and output folders
Method names (used in folder names and CSVs): `copy`, `flow`, `flow_grabcut`, `sam2`.

| Experiment | Folder | Content |
|---|---|---|
| Full tracking | `results/<method>/full/<video>/` | One PNG per frame from `00001.png` to the last frame. Start from `masks/<video>/00000.png`. |
| Re-initialisation | `results/<method>/reinit/<video>/<start>/` | For each reference frame `start` except the last one: start from its reference mask and run up to and **including** the next reference frame. PNGs for frames `start+1 … next_ref`. |

- Predicted masks: **single-channel PNG, 0 = background, 255 = person**, same name as the frame (`00137.png`), same size as the frame (854×480).
- Every frame in the range gets a PNG, also when the mask is empty (then all zeros).
- Predicted PNGs **and** CSVs are committed (all masks together are ~40 MB), so both of us can make figures without re-running anything.

## 4. Runtime
`results/<method>/runtime.csv`, one row per video and experiment:
```
video,mode,n_frames,ms_per_frame
C,full,343,41.2
```
- `mode` is `full` or `reinit` (for `reinit` sum over all intervals of the video).
- Time **only the tracking itself** (for classical methods: the `step` calls; for SAM 2: the propagation). Do not time reading/writing files, model loading or `init_state`.
- Write in the report which device was used (classical: CPU, SAM 2: MPS).

## 5. Interfaces between the two tasks
Both sides write code against these signatures, even before the other side exists.

**Tracker** (`code/tracker.py`, Giulia):
```python
def step(method: str, frame_t, mask_t, frame_t1, params: dict) -> np.ndarray
# frame_t, frame_t1: BGR uint8 H×W×3 ; mask_t: bool H×W ; returns bool H×W
# method in {"copy", "flow", "flow_grabcut"}
```
Parameters live in `code/config.json` (Giulia), e.g.
```json
{"flow": {"pyr_scale": 0.5, "levels": 3, "winsize": 15, "iterations": 3, "poly_n": 5, "poly_sigma": 1.2},
 "grabcut": {"band": 10, "iterations": 3, "roi_margin": 30}}
```
`flow` and `flow_grabcut` **use the same flow parameters**.

**Evaluation** (`code/evaluate.py`, Alp):
```python
def j_score(pred, gt) -> float            # IoU; both empty -> 1.0
def f_score(pred, gt) -> float            # DAVIS boundary F, bound_th = 0.008 (fraction of image diagonal)
def fp_fn(pred, gt) -> tuple[int, int]    # pixel counts: pred & ~gt, ~pred & gt
# pred, gt: bool H×W
```
Command line: `python code/evaluate.py results/<method>` evaluates `full` and `reinit` for every video against `masks/` and writes `results/<method>/scores.csv`:
```
method,mode,video,start,frame,J,F,JF,FP,FN,F2
```
- `F2` = the same boundary F with a strict 2 px tolerance (`f_score(pred, gt, bound_th=2)`). The official F (~8 px) saturates near 1 for our small person, so we report F2 too. Calibration uses the official J and F.
- Evaluated frames: reference frames only, **never frame `00000`** and never the `start` frame of a re-init interval (those are the input).
- For `full`, `start` = 0.

## 6. Code and git
- Python 3, OpenCV, NumPy, Matplotlib, Pillow. Paths relative to the repo root (run scripts from the repo root).
- Each person only creates and edits **their own files** (listed in their task). Nobody edits the other's files or `.gitignore`, so there are no merge conflicts.
- Commit messages in English, no AI attribution lines.
- Parameters are locked after calibration; after that `code/config.json` is not changed.

## 7. When both tasks are done (together)
1. Run `code/calibrate.py` on DAVIS (it uses Alp's `evaluate.py`) → lock `code/config.json` → commit.
2. `code/run_tracking.py` with `copy`, `flow`, `flow_grabcut` on our 4 videos (full + reinit).
3. `code/evaluate.py` on the 3 classical methods. SAM 2 is already done at this point.
4. Tables and J curves (Phase 4).
