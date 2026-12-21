# Task: Giulia: classical tracker and calibration code

**Read [../shared_rules.md](../shared_rules.md) first.** All folder names, formats and function signatures come from there; follow them exactly. Alp works on SAM 2 and `evaluate.py` at the same time, so this task must not wait for or depend on his results.

Background: [docs/roadmap.md](../../docs/roadmap.md) (Phase 1) and [docs/Project Proposal - 18.11.26.pdf](../../docs/Project%20Proposal%20-%2018.11.26.pdf) (section 2, "Approach").

## Your files (only you edit these)
- `code/tracker.py`
- `code/config.json`
- `code/run_tracking.py`
- `code/calibrate.py`
- `code/download_davis.sh`
- `code/check_tracker.py` (visual test)

## Steps

### 0. Start the DAVIS download (in the background, first)
`code/download_davis.sh`: download and unzip DAVIS 2017 trainval 480p
(`https://data.vision.ee.ethz.ch/csergi/share/davis/DAVIS-2017-trainval-480p.zip`, ~800 MB) into `data/DAVIS/`. `data/` is already git-ignored. Do not commit the data.

### 1. `code/tracker.py`
One function, `step(method, frame_t, mask_t, frame_t1, params) -> mask_t1` (signature in the shared rules):
- **`copy`:** return `mask_t` unchanged.
- **`flow`:** Farnebäck dense optical flow (`cv2.calcOpticalFlowFarneback`, on grayscale) and warp `mask_t` to frame t+1. Tip: compute the flow **backwards** (from t+1 to t) and use `cv2.remap` on the mask, so every pixel of t+1 gets a value (no holes). Threshold at 0.5.
- **`flow_grabcut`:** the `flow` result, then:
  - trimap: eroded warped mask = sure foreground, dilated warped mask minus warped mask region = probable, outside the dilated mask = sure background (band width = `params["grabcut"]["band"]`);
  - ROI: bounding box of the dilated mask + `roi_margin`, clipped to the image; run `cv2.grabCut` with `GC_INIT_WITH_MASK` only inside the ROI;
  - the result outside the ROI is background.
- **Failure cases** (from the proposal):
  - `mask_t` empty → return the empty mask (nothing to track); do not crash.
  - warped mask empty → return `mask_t`.
  - ROI must be clipped to the image.
  - GrabCut raises an error, or returns an empty mask → return the warped mask.

### 2. `code/config.json`
Reasonable default values (example in the shared rules). They are replaced by the calibrated values later.

### 3. `code/run_tracking.py`
`python code/run_tracking.py <method> [--videos C V1 V2 V3]`:
- Reads `code/config.json`.
- **Full tracking** from `masks/<video>/00000.png` to the last frame, and **re-initialisation** from each reference mask to the next reference frame (exact definition and folders in the shared rules).
- Writes PNGs to `results/<method>/full|reinit/...` and `results/<method>/runtime.csv` (time only the `step` calls, with `time.perf_counter`).

### 4. `code/check_tracker.py` (test without `evaluate.py`)
Run `flow` and `flow_grabcut` with the default config on the first ~60 frames of `C`, and save a few overlays (mask in colour over the frame) to a scratch folder. Look at them: the mask must follow the person, and GrabCut must not explode into the background. Also test the failure cases: empty input mask, and a mask touching the image border.

### 5. `code/calibrate.py` (write it; run it later together with Alp)
Calibration of the classical tracker on DAVIS, **not** on our videos.
- Sequences: single-person ones, e.g. `hike`, `lucia`, `parkour`, `dance-twirl`, `breakdance`. Open each `Annotations/480p/<seq>/00000.png` and check which object id is the person (and that the sequence really has one person); write the ids in the script.
- For each parameter setting: full tracking from frame 0 of each sequence, then mean J&F over all frames (use `j_score` and `f_score` from `evaluate.py`; `from evaluate import j_score, f_score`).
- **Two stages**, so `flow` and `flow_grabcut` share the same flow:
  1. Flow grid with method `flow`: `winsize` ∈ {9, 15, 21} × `levels` ∈ {3, 5}. Pick the best.
  2. With that flow fixed, GrabCut grid with method `flow_grabcut`: `band` ∈ {5, 10, 15} × `iterations` ∈ {1, 3, 5}. Pick the best.
- Write all grid results to `results/calibration.csv` and the winner to `code/config.json`.
- You cannot run this until Alp's `evaluate.py` exists. Check that it at least starts and loads the DAVIS sequences (you can test with a temporary dummy `j_score`, but do not commit an `evaluate.py`).

## Done when
- [ ] DAVIS is in `data/DAVIS/`.
- [ ] `tracker.py` works for all 3 methods and the failure cases; overlays look right.
- [ ] `run_tracking.py copy` has run on all 4 videos and the folder structure matches the shared rules exactly.
- [ ] `calibrate.py` is written and loads DAVIS.
- [ ] Your files are committed, with the predicted PNGs and CSVs in `results/` (not the DAVIS data).
