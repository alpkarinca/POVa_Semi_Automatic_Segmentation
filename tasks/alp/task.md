# Tasks: Alp

**Read [../shared_rules.md](../shared_rules.md) first.** All folder names, formats and function signatures come from there; follow them exactly. Giulia works on her own task at the same time, so no task here waits for or depends on her results.

- Task 1: SAM 2 and evaluation: ✅ Completed
- Task 2: tables, curves, error analysis (Phase 4): ✅ Completed
- Task 3: hypothesis results, README, report results / discussion / limitations (Phase 5): ✅ Completed

---

# Task 1: SAM 2 and evaluation ✅ Completed

## Your files (only you edit these)
- `code/evaluate.py`
- `code/run_sam2.py`
- `code/measurements.py`
- `code/install_sam2.sh`

## Steps

### 0. Install SAM 2 (in the background, first) ✅ Completed
`code/install_sam2.sh`:
- Clone `https://github.com/facebookresearch/sam2` **outside the repo** (e.g. `~/sam2`) and install it with `SAM2_BUILD_CUDA=0 pip install -e .`
- Download `sam2.1_hiera_base_plus.pt` to `checkpoints/` in the repo (git-ignored).
- Our system Python is 3.14 (torch 2.15, MPS works). If SAM 2 does not install on 3.14, make a venv with Python 3.12 and write that into the script.
- Check that MPS works: `torch.backends.mps.is_available()`.

### 1. `code/evaluate.py` ✅ Completed
Signatures and CSV format are in the shared rules.
- `j_score`: IoU; both empty → 1.0.
- `f_score`: the **DAVIS boundary F-measure** (reference [2] in the proposal). Boundary maps of pred and gt (one-pixel contour), match them with a tolerance of `bound_th = 0.008 × image diagonal` (≈ 8 px at 854×480) by dilating with a disk, then precision, recall and F. Follow the official DAVIS implementation (`davis2017-evaluation`, `f_boundary`); both empty → 1.0.
- `fp_fn`: pixel counts.
- CLI: `python code/evaluate.py results/<method>` → `results/<method>/scores.csv`. Evaluated frames: reference frames only, never `00000` and never the start frame of a re-init interval.
- Test: every mask of `C` against itself gives J = F = 1, FP = FN = 0; an empty mask against a mask gives J = 0.

### 2. `code/run_sam2.py` ✅ Completed
`python code/run_sam2.py [--videos C V1 V2 V3]`, device MPS:
- SAM 2 video predictor (`build_sam2_video_predictor`, config `configs/sam2.1/sam2.1_hiera_b+.yaml`), `init_state(video_path="frames/<video>")` (our JPG names already fit). If memory is a problem, use `offload_video_to_cpu=True`.
- **Full tracking:** `add_new_mask` with `masks/<video>/00000.png` at frame 0, `propagate_in_video`; save frames 1 … last.
- **Re-initialisation:** for each reference frame `start` except the last: `reset_state`, `add_new_mask` with that reference mask at `start`, `propagate_in_video(start_frame_idx=start, max_frame_num_to_track=next_ref - start)`; save frames `start+1 … next_ref`.
- Mask = logits > 0. Save single-channel 0/255 PNGs in the folders from the shared rules.
- Runtime: time only the propagation loop → `results/sam2/runtime.csv`. On MPS, call `torch.mps.synchronize()` before reading the timer.

### 3. Evaluate SAM 2 ✅ Completed
`python code/evaluate.py results/sam2` → `results/sam2/scores.csv`. This is a real result (the SAM 2 rows of our tables) and the first real test of `evaluate.py`. Look at a few overlays where J is lowest.

### 4. `code/measurements.py` (if time allows; for H8) ✅ Completed
For every reference frame of our 4 videos, using only the frame and our reference mask:
- mean brightness of the frame (grayscale, 0–255),
- person vs surroundings colour distance: mean Lab colour of the mask vs a 15-pixel ring around it (same definition as in [docs/hypotheses.md](../../docs/hypotheses.md)),
- person speed: movement of the mask centre since the previous reference frame, divided by the number of frames (px/frame).

Write `results/measurements.csv`: `video,frame,brightness,color_dist,speed`. (Flow magnitude per frame needs the calibrated flow, so it comes later.)

## Done when ✅ Completed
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

---

# Task 2: tables, curves, error analysis (Phase 4) ✅ Completed

Answers the **how much**, **when** and the error part of **why** from the roadmap (Phase 4), and the SAM 2 cost. Giulia does the per-frame measurements, correlation (H8) and overlays at the same time; nothing here needs her output.

Read section 8 of the shared rules (output folders, names, colours, track loss, local J). Inputs: `results/<method>/scores.csv` and `runtime.csv` for `copy`, `flow`, `flow_grabcut`, `sam2`. Check the hypotheses that each output feeds: [docs/hypotheses.md](../../docs/hypotheses.md).

## Your files (only you edit these)
- `code/make_tables.py`
- `code/plot_curves.py`
- outputs: `results/tables/summary*`, `results/tables/track_loss*`, `results/tables/errors*`, `results/tables/runtime*`, `figures/curves_*.png`, `figures/fp_fn.png`, `figures/cost.png`

## Steps

### 1. `code/make_tables.py` ✅ Completed
Writes CSV + Markdown (`.md`) of each table to `results/tables/`:
- **`summary`**: for every method × video × mode (`full`, `reinit`): mean J, F, F2, J&F over the evaluated reference frames. Also a compact report version: rows = methods, columns = videos, cells = mean J (full) with F2 in brackets. (H2, H3, H4, H6)
- **`track_loss`**: method × video: track-loss frame in full tracking (frame number and time in seconds, using fps 30 / V2 24), "never" if not lost. (H1, H2(a), H4(b), H5(b))
- **`errors`**: method × video × mode: mean FP and FN pixels, and FP share = FP / (FP + FN). (H2(b), H3(a), H4(c), H5(d))
- **`runtime`**: method × video: ms/frame from **re-init** (main column; in full tracking the mask can shrink and GrabCut is skipped, see the notes in the plan) and from full (extra column), and per method the mean; plus the device (CPU / MPS). (H7)
- **`cost`**: per video: J(SAM 2) − J(Flow + GrabCut) and ms(SAM 2) / ms(Flow + GrabCut), with re-init ms/frame. (H6, H7)

### 2. `code/plot_curves.py` ✅ Completed
Before writing the plotting code, follow the dataviz skill if your AI has one.
- **`figures/curves_<video>.png`** (one per video): two panels stacked, J (top) and F2 (bottom) over frame number. Each method: full tracking as a line with markers at the reference frames, local J from re-init as unconnected markers of the same colour. A dashed line at J = 0.5. For V3, shade the fast part (frames ≥ 255).
- **`figures/fp_fn.png`**: per video, stacked bars of mean FP and FN (full tracking) for the 4 methods.
- **`figures/cost.png`**: mean J (full, over all videos) vs ms/frame (log x-axis), one point per method, labelled.

### 3. Check ✅ Completed
- The numbers in the tables match the quick summary in [docs_plan_status/status_and_plan.md](../../docs_plan_status/status_and_plan.md) (Phase 3 table).
- Look at every figure once: legend readable, colours as in the shared rules, nothing cut off.

## Done when ✅ Completed
- [x] `make_tables.py` writes all 5 tables (CSV + MD). Extra, from the roadmap: local J at the track-loss frame (drift vs sudden loss), GrabCut gain (H2c) and drop vs C (H3) in `summary.md`.
- [x] `plot_curves.py` writes the 4 curve figures, `fp_fn.png` and `cost.png`. Method colours changed to a colour-blind safe set (shared rules, section 8).
- [x] Both scripts run from the repo root without arguments.
- [x] Code, tables and figures are committed (only your files).

---

# Task 3: hypothesis results, README, report results / discussion / limitations (Phase 5) ✅ Completed

Read section 9 of the shared rules (guidelines, LaTeX files, numbers, names, what is final). Giulia writes `main.tex`, introduction, related work, method, data, the poster and the zip script at the same time; nothing here needs her text.

Sources: [docs/hypotheses.md](../../docs/hypotheses.md) (each hypothesis has a **Check** paragraph: use exactly that check), `results/tables/*.md`, `figures/`, the findings and notes in [docs_plan_status/status_and_plan.md](../../docs_plan_status/status_and_plan.md).

## Your files (only you edit these)
- `docs/hypothesis_results.md`
- `README.md` (repo root)
- `docs/report/sections/results.tex`, `docs/report/sections/discussion.tex`, `docs/report/sections/limitations.tex`, `docs/report/refs_alp.bib`
- `docs/code_notes_alp.md` (your notes on Giulia's code, step 6)

## Steps

### 1. `docs/hypothesis_results.md` ✅ Completed
For H1–H8 (and their parts a, b, c ...), one block each:
- **Verdict:** confirmed / partly confirmed / rejected / could not be tested.
- **Evidence:** the numbers from the check in `hypotheses.md`, with the table or figure they come from.
- **Why** (one or two sentences), especially when the result is unexpected.
End with a summary table like the one at the end of `hypotheses.md`: predicted vs observed.

Known points to handle honestly (all in the plan's notes):
- H2(a), H2(b), H5(b) look rejected (Flow Only lost at frame 40 in C; its error is FP, not FN; lost long before the fast part of V3).
- H3: J(C) − J(V1) of Flow + GrabCut is 0.004 → by the rule written in `hypotheses.md`, "could not be tested".
- H4: support it with the V2 flow finding (flow sees 37 % of the motion).
- H5(c), H8 in V3: biased by the short fast-part intervals → say what can and cannot be concluded.
- H8: use the per-video correlation rows, not the pooled ones.
- H7: re-init runtimes; different hardware for SAM 2.

### 2. `README.md` (also the "instructions how to use your code" the guidelines ask for) ✅ Completed
- One paragraph: what the project is (link to the proposal and the report PDF).
- Installation: Python 3, `pip install opencv-python numpy matplotlib pillow`, PyTorch, SAM 2 via `code/install_sam2.sh`.
- Order of running, one command per line: `extract_frames.sh` → `run_tracking.py <method>` (×3) and `run_sam2.py` → `evaluate.py results/<method>` (×4) → `measurements.py`, `flow_magnitude.py` → `make_tables.py`, `plot_curves.py`, `correlation.py`, `overlays.py`. Mention `calibrate.py` (needs DAVIS via `download_davis.sh`; parameters already locked in `config.json`).
- Example data: what is in the zip (`videos/`, `masks/`, `results/`) and how to get the frames back (`extract_frames.sh`).
- Folder structure (one line per folder), and a 4-line results summary (mean J per method) pointing to `results/tables/summary.md`.

### 3. `sections/results.tex` ✅ Completed
How much (compact table from `summary.md` + one or two `curves_<video>.png`), when (`track_loss.md`: drift vs sudden loss), why: errors (`errors.md`, `fp_fn.png`), measurements (`correlation.md`, the V2 flow finding), SAM 2 cost (`cost.md`, `cost.png`), `overlay_grid.png`. Facts only; interpretation goes to the discussion. The guidelines' minimum is 2 pages for the whole report, so choose the strongest figures; do not include all of them.

### 4. `sections/discussion.tex` ✅ Completed
Per condition: which assumption broke and how we see it; why Flow Only drifts by FP; what GrabCut adds and when it hurts (V2); SAM 2 vs classical (accuracy vs ~4× time). Refer to the verdicts in `hypothesis_results.md` (e.g. "H4 confirmed").

### 5. `sections/limitations.tex` ✅ Completed
Short paragraphs from the plan's "Notes for the report", grouped: data (weak camouflage, camera drift, durations, one annotator, coarse V2 masks), evaluation (F saturation → F2, V3 interval lengths and weighting, pooled correlations), method/calibration (grid edges, levels, frame 0, GrabCut fallback in V2), runtime (hardware, mask size).

### 6. Read Giulia's code (for the poster session) ✅ Completed (decided on 21 Dec: no notes file; explained out loud, checklist step 10 in the plan)
Read `code/tracker.py`, `run_tracking.py`, `calibrate.py`, `flow_magnitude.py`, `correlation.py`, `overlays.py` until you can explain every line. Write short notes in `docs/code_notes_alp.md`: what each function does, why backward flow + `remap`, how the trimap is built, the GrabCut fallbacks, how calibration picks the parameters, how Spearman is computed. Questions you cannot answer go to Giulia.

## Done when ✅ Completed
- [x] `docs/hypothesis_results.md` covers H1–H8 with verdict, evidence and the summary table.
- [x] `README.md` lets someone install and re-run everything in order, with the example data explained.
- [x] `results.tex`, `discussion.tex`, `limitations.tex` written, numbers copied from `results/tables/`. Also, as agreed with Giulia: her four sections rewritten in the same voice, abstract, conclusion, roles and AI use written, 10pt / 2 cm layout (about 7 pages).
- [x] ~~`docs/code_notes_alp.md`~~ no notes file (decided together); explaining Giulia's code out loud before the poster session.
- [x] Committed (`a9a3bd2`, `ca165a0`).
