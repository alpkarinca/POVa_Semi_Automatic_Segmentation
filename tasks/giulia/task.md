# Tasks: Giulia

**Read [../shared_rules.md](../shared_rules.md) first.** All folder names, formats and function signatures come from there; follow them exactly. Alp works on his own task at the same time, so no task here waits for or depends on his results.

- Task 1: classical tracker and calibration code: ✅ Completed
- Task 2: flow magnitude, correlation (H8), overlays (Phase 4): ✅ Completed
- **Task 3: report skeleton / introduction / related work / method / data, poster, zip (Phase 5): current task → [jump](#task-3-report-skeleton--introduction--related-work--method--data-poster-zip-phase-5)**

---

# Task 1: classical tracker and calibration code ✅ Completed

Background: [docs/roadmap.md](../../docs/roadmap.md) (Phase 1) and [docs/Project Proposal - 18.11.26.pdf](../../docs/Project%20Proposal%20-%2018.11.26.pdf) (section 2, "Approach").

## Your files (only you edit these)
- `code/tracker.py`
- `code/config.json`
- `code/run_tracking.py`
- `code/calibrate.py`
- `code/download_davis.sh`
- `code/check_tracker.py` (visual test)

## Steps

### 0. Start the DAVIS download (in the background, first) ✅ Completed
`code/download_davis.sh`: download and unzip DAVIS 2017 trainval 480p
(`https://data.vision.ee.ethz.ch/csergi/share/davis/DAVIS-2017-trainval-480p.zip`, ~800 MB) into `data/DAVIS/`. `data/` is already git-ignored. Do not commit the data.

### 1. `code/tracker.py` ✅ Completed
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

### 2. `code/config.json` ✅ Completed
Reasonable default values (example in the shared rules). They are replaced by the calibrated values later.

### 3. `code/run_tracking.py` ✅ Completed
`python code/run_tracking.py <method> [--videos C V1 V2 V3]`:
- Reads `code/config.json`.
- **Full tracking** from `masks/<video>/00000.png` to the last frame, and **re-initialisation** from each reference mask to the next reference frame (exact definition and folders in the shared rules).
- Writes PNGs to `results/<method>/full|reinit/...` and `results/<method>/runtime.csv` (time only the `step` calls, with `time.perf_counter`).

### 4. `code/check_tracker.py` (test without `evaluate.py`) ✅ Completed
Run `flow` and `flow_grabcut` with the default config on the first ~60 frames of `C`, and save a few overlays (mask in colour over the frame) to a scratch folder. Look at them: the mask must follow the person, and GrabCut must not explode into the background. Also test the failure cases: empty input mask, and a mask touching the image border.

### 5. `code/calibrate.py` (write it; run it later together with Alp) ✅ Completed
Calibration of the classical tracker on DAVIS, **not** on our videos.
- Sequences: single-person ones, e.g. `hike`, `lucia`, `parkour`, `dance-twirl`, `breakdance`. Open each `Annotations/480p/<seq>/00000.png` and check which object id is the person (and that the sequence really has one person); write the ids in the script.
- For each parameter setting: full tracking from frame 0 of each sequence, then mean J&F over all frames (use `j_score` and `f_score` from `evaluate.py`; `from evaluate import j_score, f_score`).
- **Two stages**, so `flow` and `flow_grabcut` share the same flow:
  1. Flow grid with method `flow`: `winsize` ∈ {9, 15, 21} × `levels` ∈ {3, 5}. Pick the best.
  2. With that flow fixed, GrabCut grid with method `flow_grabcut`: `band` ∈ {5, 10, 15} × `iterations` ∈ {1, 3, 5}. Pick the best.
- Write all grid results to `results/calibration.csv` and the winner to `code/config.json`.
- You cannot run this until Alp's `evaluate.py` exists. Check that it at least starts and loads the DAVIS sequences (you can test with a temporary dummy `j_score`, but do not commit an `evaluate.py`).

## Done when ✅ Completed
- [x] DAVIS is in `data/DAVIS/` (subset: `hike`, `lucia`, `parkour`, `dance-twirl`, `breakdance`).
- [x] `tracker.py` works for all 3 methods and the failure cases; overlays look right (background trails / FP on later frames are reported, not tuned away).
- [x] `run_tracking.py` has run `copy`, `flow`, `flow_grabcut` on all 4 videos (full + reinit) with the locked config, and the folder structure matches the shared rules.
- [x] `calibrate.py` ran on DAVIS: flow winsize 9, levels 3; GrabCut band 15, iterations 3 → locked in `code/config.json`.
- [x] Your files are committed, with the predicted PNGs and CSVs in `results/` (commit `52ac4af`).

---

# Task 2: flow magnitude, correlation (H8), overlays (Phase 4) ✅ Completed

Answers the measurement part of **why** from the roadmap (Phase 4) and makes the failure figures for Phase 5. Alp makes the tables, J/F2 curves and FP/FN analysis at the same time; nothing here needs his output.

Read section 8 of the shared rules (output folders, names, colours, local J). Inputs: `results/<method>/scores.csv`, the predicted masks in `results/<method>/`, `results/measurements.csv` (brightness, colour distance, speed per reference frame), `code/config.json` (locked, do not change). Hypotheses: [docs/hypotheses.md](../../docs/hypotheses.md) (H5, H8).

## Your files (only you edit these)
- `code/flow_magnitude.py`
- `code/correlation.py`
- `code/overlays.py`
- outputs: `results/flow_magnitude.csv`, `results/tables/correlation*`, `figures/h8_*.png`, `figures/overlay_*.png`

## Steps

### 1. `code/flow_magnitude.py` ✅ Completed
For every reference frame `f` except 0, of our 4 videos: Farnebäck flow between frame `f-1` and `f` with the **locked** flow parameters from `code/config.json` (same direction as the tracker: backward, from `f` to `f-1`), and its mean magnitude (px/frame) **inside the reference mask of `f`**. Also the mean magnitude in the background (outside the mask dilated by 15 px), to show camera drift.
Write `results/flow_magnitude.csv`: `video,frame,flow_mag_person,flow_mag_background`.

### 2. `code/correlation.py` (H8) ✅ Completed
- Join per reference frame: local J (re-init, at the interval's end frame) of each method + `brightness`, `color_dist`, `speed` from `results/measurements.csv` + `flow_mag_person` from step 1.
- Spearman rank correlation between J and each measurement, per method, over all videos together (and per video where it makes sense, e.g. flow magnitude within V3). Write `results/tables/correlation.csv` and `.md` with the number of frames `n` next to every value; with ~75 points, say in the table which ones are weak (|ρ| < 0.3).
- `figures/h8_scatter.png`: a grid, one row per measurement, one column per method; points coloured by video.
- No SciPy needed: Spearman = Pearson correlation of the ranks (`np.argsort(np.argsort(x))`, ties are rare here).

### 3. `code/overlays.py` ✅ Completed
- For each video, pick the frames automatically: the track-loss frame of Flow + GrabCut in full tracking (first reference frame with J < 0.5; for V2 that is frame 16), and one later reference frame.
- `figures/overlay_<video>_<frame>.png`: 4 panels side by side (Copy, Flow Only, Flow + GrabCut, SAM 2), full-tracking masks on the frame with the overlay colours from the shared rules (TP green, FP red, FN blue), cropped around the person with some margin, the J of each panel in its title.
- V2 is very dark: brighten only the displayed frame (e.g. `cv2.convertScaleAbs(img, alpha=3)`), and say so in the figure title.
- Also one summary figure `figures/overlay_grid.png`: rows = videos, columns = methods, at each video's track-loss frame. This is the main failure figure for the poster.

### 4. Check ✅ Completed
- `flow_mag_person` in V3 must be clearly higher after frame 255 than before (the acceleration). If not, something is wrong.
- Look at every overlay: the colours match TP/FP/FN, and the J in the titles matches `scores.csv`.

## Done when ✅ Completed
- [x] `results/flow_magnitude.csv` exists for all 74 reference frames (except 0) of the 4 videos.
- [x] `results/tables/correlation.csv`/`.md` and `figures/h8_scatter.png` exist.
- [x] Eight per-video overlay figures and `figures/overlay_grid.png` exist; the J labels match `scores.csv`.
- [x] All three scripts run from the repo root without arguments.
- [x] Figure method labels use the updated colour-blind-safe palette; TP/FP/FN overlay colours remain unchanged.
- [x] Code, tables and figures are committed (only your files), commit `c2a99a7`.

---

# Task 3: report skeleton / introduction / related work / method / data, poster, zip (Phase 5)

Read section 9 of the shared rules (guidelines, LaTeX files, numbers, names, what is final). Alp writes the hypothesis results, README, and the results / discussion / limitations sections at the same time; nothing here needs his text.

Sources: [docs/project_guidelines.md](../../docs/project_guidelines.md), [docs/Project Proposal - 18.11.26.pdf](../../docs/Project%20Proposal%20-%2018.11.26.pdf), [docs/roadmap.md](../../docs/roadmap.md), [docs/hypotheses.md](../../docs/hypotheses.md) (section 0: data measurements), `code/` (what was really implemented), `code/config.json`, `results/calibration.csv`, `results/tables/*.md`, `figures/`, [docs_plan_status/status_and_plan.md](../../docs_plan_status/status_and_plan.md).

## Your files (only you edit these)
- `docs/report/main.tex`, `docs/report/refs_giulia.bib`
- `docs/report/sections/introduction.tex`, `related_work.tex`, `method.tex`, `data.tex`
- `docs/poster/` (all poster files)
- `code/make_zip.sh`
- `docs/code_notes_giulia.md` (your notes on Alp's code, step 7)

## Steps

### 1. `main.tex`
Article class, A4, title, both names, `\graphicspath{{../../figures/}}`, `\input` of the sections in this order: abstract, introduction, related_work, method, data, results, discussion, limitations, conclusion, roles, ai_use; `\bibliography{refs_giulia,refs_alp}`. Create **empty placeholder files** for all sections that are not yours (one comment line each), so it compiles from the start. Compile with tectonic (shared rules section 9): `cd docs/report && tectonic main.tex`.

### 2. `sections/introduction.tex` (task definition)
The task (frame-pair tracker: frame t, mask t, frame t+1 → mask t+1, applied recursively from one manual mask), our question (where and why does it fail, how much better is SAM 2), the three conditions and the assumption each one attacks, and that the hypotheses were committed before the experiments (`7b43dd2`).

### 3. `sections/related_work.tex` (required: "short review of existing solutions")
One short paragraph each, with citations in `refs_giulia.bib`: dense optical flow (Farnebäck 2003), GrabCut (Rother et al. 2004), semi-supervised video object segmentation and mask propagation (e.g. OSVOS, STM/XMem as memory-based methods), SAM 2 (Ravi et al. 2024), DAVIS benchmark and metrics (Pont-Tuset et al. 2017). Keep it short; the guidelines say not to explain existing methods in detail.

### 4. `sections/method.tex`
What the code really does (read `tracker.py`, `run_tracking.py`, `run_sam2.py`, `evaluate.py`):
- The 4 methods; Flow Only: backward Farnebäck flow + `remap` of the mask, threshold 0.5; Flow + GrabCut: trimap (erode / dilate by `band`), ROI with margin, GrabCut with `GC_INIT_WITH_MASK` only in the uncertain band; failure cases.
- Calibration on DAVIS (5 sequences, two-stage grid, chosen values from `config.json`, small table from `calibration.csv`); DAVIS is used only for this.
- SAM 2 Hiera-B+, started from the same first mask, no tuning, MPS.
- Experiments: full tracking and re-initialisation; runtime measurement (only the step / propagation).
- Metrics: J, F (DAVIS, ~8 px), F2 (2 px) and why we added it, FP/FN, track loss, local J; checked against the official DAVIS code.
- A small diagram of the Flow + GrabCut step is welcome (it can be reused on the poster).

### 5. `sections/data.tex`
The four videos (table: condition, fps, range used, frames), frame extraction, annotation protocol (CVAT polygons, AI tools off, adaptive sampling in V3, 78 masks), and the measured data properties (table from `hypotheses.md` section 0).

### 6. Poster (`docs/poster/`), **A3 portrait**
- Tool of your choice; keep the source file and the exported `poster.pdf` in `docs/poster/`.
- Content (guidelines): task, how we solved it, how well it works, main challenges, roles. Do not explain Farnebäck / GrabCut / SAM 2 themselves.
- Suggested blocks: question + 4 conditions; the Flow + GrabCut step as a diagram; main results (compact table from `results/tables/summary.md`, `figures/overlay_grid.png`, one curve figure, `figures/cost.png`); 4–5 take-aways from the findings in the plan; roles; repo link / QR code.
- A3 is small: few words, big figures. Use the colours from shared rules section 8. The take-aways are checked against `docs/hypothesis_results.md` together at the end.

### 7. Read Alp's code (for the poster session)
Read `code/evaluate.py`, `run_sam2.py`, `measurements.py`, `make_tables.py`, `plot_curves.py` until you can explain every line. Write short notes in `docs/code_notes_giulia.md`: how J, F and F2 are computed (boundary map, tolerance disk), how SAM 2 is started and timed, how full and re-init runs differ, how track loss and local J are derived. Questions you cannot answer go to Alp.

### 8. `code/make_zip.sh`
Builds the submission zip from the repo root: `README.md`, `code/`, `docs/` (with `report/report.pdf` and `poster/poster.pdf`), `masks/`, `results/` (without `results/check_tracker/`), `figures/`, `videos/` (example data). Excludes `frames/`, `data/`, `checkpoints/`, `.vscode/`, `__pycache__/`, `.git/`, `.DS_Store`. Prints the final size. No size limit is given; if IS BUT refuses the file, add an option to leave `videos/` out (the guidelines say to contact them).

## Done when
- [x] `main.tex` compiles with placeholder sections.
- [x] `introduction.tex`, `related_work.tex`, `method.tex`, `data.tex` written; method matches the code.
- [ ] A3 portrait poster draft (source + PDF) in `docs/poster/`.
- [ ] `docs/code_notes_giulia.md`: you can explain all of Alp's code.
- [ ] `code/make_zip.sh` builds the zip and prints its size.
- [ ] Committed (only your files).
