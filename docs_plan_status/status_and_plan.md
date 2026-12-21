# POVa: Our plan

*Updated Monday, 21 December 2026, afternoon. Based on our [roadmap](../docs/roadmap.md) and [proposal](../docs/Project%20Proposal%20-%2018.11.26.pdf).*

| Phase (roadmap) | Status |
|---|---|
| 1: Tracker and DAVIS calibration | ✅ Done |
| 2: Data, reference masks, hypotheses | ✅ Done |
| 3: Experiments (4 methods) | ✅ Full tracking and re-initialisation run locally for all 4 methods |
| 4: Evaluation and analysis | ⏳ Per-method scores generated; combined analysis and plots remain |
| 5: Report and poster | ❌ Not started |

---

## 1. Done

### Phase 2: data, reference masks, hypotheses ✅
- [x] **Videos recorded:** all four conditions. In each video the motion starts at second 3; the last 3 seconds are extra margin and are not used.

  | Video | Condition | fps | Range used | Frames |
  |---|---|---|---|---|
  | C | Control | 30 | 3.00–14.47 s | 344 |
  | V1 | Camouflage | 30 | 3.00–15.47 s | 374 |
  | V2 | Low light | **24** | 3.00–14.42 s | 274 |
  | V3 | Sudden acceleration | 30 | 3.00–13.57 s | 317 |

- [x] **Frames extracted** with [code/extract_frames.sh](../code/extract_frames.sh): 854×480 JPGs (same size as DAVIS 480p), named from `00000.jpg`. Each video is extracted at its own frame rate, so no frames are duplicated.
- [x] **Reference masks drawn** in CVAT (polygons, AI tools off) and saved in `masks/<video>/`. In the PNGs, black is background and coloured pixels are the person. All masks were checked for size, file name and being one region, and inspected on top of their frames.

  | Video | Annotated frames | Masks |
  |---|---|---|
  | C | 0–340, every 20 | 18 |
  | V1 | 0–360, every 20 | 19 |
  | V2 | 0–272, every 16 (= 0.67 s at 24 fps) | 18 |
  | V3 | every 20 up to 240, then 245, 255, 260, 265, 270, 275, 280, 290, 300, 310 | 23 |
  | **Total** | | **78** |

- [x] **Hypotheses committed** before any experiment: [docs/hypotheses.md](../docs/hypotheses.md) (`7b43dd2`, 21 Dec 11:30). They contain the data measurements (speed, colour contrast, brightness) and the 8 hypotheses H1–H8.
- [x] **Everything is on GitHub:** `alpkarinca/POVa_Semi_Automatic_Segmentation`.

### Parallel work split (21 Dec) ✅
- [x] Work split into two independent tasks with shared rules: [tasks/shared_rules.md](../tasks/shared_rules.md), [tasks/alp/task.md](../tasks/alp/task.md) (SAM 2 + evaluation), [tasks/giulia/task.md](../tasks/giulia/task.md) (classical tracker + calibration code). DAVIS is used only for calibration; all experiments use our 4 videos and 78 masks.
- [x] Shared rules require committing predicted masks (PNG) and CSVs; DAVIS, SAM 2 checkpoint and `__pycache__` are ignored.

### Phase 1: evaluation code ✅
- [x] **`code/evaluate.py`:** J, F (official DAVIS boundary measure, ~8 px tolerance), J&F, FP, FN, plus **F2** (same F with a strict 2 px tolerance). Self-test passes on all 78 masks.

### Phase 3: SAM 2 ✅
- [x] **Installed** (Python 3.14, MPS, no venv needed; `~/sam2`, checkpoint `sam2.1_hiera_base_plus.pt`). Script: `code/install_sam2.sh`.
- [x] **Full tracking + re-initialisation** on all 4 videos with `code/run_sam2.py`; masks in `results/sam2/`, scores in `results/sam2/scores.csv`, runtime in `results/sam2/runtime.csv`.

  | Video | J (full) | F | F2 | J (re-init) | ms/frame (MPS) |
  |---|---|---|---|---|---|
  | C | 0.962 | 1.000 | 0.992 | 0.960 | 854 |
  | V1 | 0.952 | 0.998 | 0.980 | 0.954 | 867 |
  | V2 | 0.881 | 0.967 | 0.713 | 0.888 | 863 |
  | V3 | 0.951 | 0.998 | 0.972 | 0.951 | 887 |

  SAM 2 never loses the person; full tracking ≈ re-init (no drift). Only V2 drops, mostly visible in F2.

### Phase 4: per-frame measurements ✅
- [x] **`code/measurements.py`** → `results/measurements.csv`: brightness, colour distance, speed on every reference frame. Same values as in [docs/hypotheses.md](../docs/hypotheses.md). Flow magnitude still to do (needs the calibrated flow).

---

## 2. To do (in this order)

### Phase 1: tracker and calibration
- [x] **DAVIS subset** downloaded and extracted to `data/DAVIS/` (git-ignored): `hike`, `lucia`, `parkour`, `dance-twirl`, `breakdance`.
- [x] **Tracker** (`code/tracker.py`, `code/run_tracking.py`, `code/calibrate.py`): Copy Previous Mask, Farnebäck flow, Flow + GrabCut, and the specified failure cases.
- [x] **Calibration on DAVIS:** all 15 grid settings were scored over 424 frames. Best Flow: winsize 9, levels 3 (mean J=0.315, F=0.363, J&F=0.339). Best Flow + GrabCut: band 15, iterations 3 (mean J=0.548, F=0.528, J&F=0.538). Full grid: `results/calibration.csv`.
- [x] **Lock parameters locally** in `code/config.json`: flow winsize=9, levels=3; GrabCut band=15, iterations=3. Do not tune these on our videos.
- [x] **Visual/failure-case check** (`code/check_tracker.py`): empty masks and border ROI pass. Calibrated overlays on C follow the person, but show background trails/false positives on later frames; keep the DAVIS-calibrated parameters locked and report/analyse this behaviour rather than tuning on our videos.

### Phase 3: experiments
- [x] **Full tracking + re-initialisation + runtime** for `copy`, `flow`, `flow_grabcut` with the locked config (`code/run_tracking.py`); `code/evaluate.py` was run on each. SAM 2 was already completed.
- [x] **Predicted masks and scores generated locally** under `results/<method>/`; each classical method has `runtime.csv` and `scores.csv`. Only calibrated flow results are retained for the full experiments.
- [x] **Commit** Giulia's code, locked config, calibration CSV, predicted PNGs, runtime CSVs and score CSVs.

### Phase 4: evaluation and analysis
- [ ] **How much:** combine the per-method score CSVs into a method × video table of mean J, F, F2 and J&F; make per-frame J curves.
- [ ] **When:** the first reference frame with J < 0.5 in full tracking = moment of track loss. Compare with re-initialisation to see if the loss is gradual or sudden.
- [ ] **Why:** FP vs FN for Flow Only and Flow + GrabCut. Per-frame colour similarity, brightness (done) and flow magnitude (after calibration), compared with the J drops.
- [ ] **SAM 2 cost:** accuracy gap vs ms/frame gap.

### Phase 5: deliverables
- [ ] **Hypotheses:** go through H1–H8 one by one: confirmed / rejected / could not be tested.
- [ ] **Figures:** overlays of failed frames side by side, J curves.
- [ ] **Report, poster, README** (installation, order of running, folder structure) and **zip**. Check the size limit: videos are 133 MB and frames ~250 MB; the frames can be regenerated with the script.

---

## 3. Schedule

| Day | Plan | Status |
|---|---|---|
| Sunday, 20 Dec | Annotations and hypotheses | ✅ Annotations on Sunday; hypotheses committed Monday 11:30, before any experiment |
| Monday, 21 Dec | Code, calibration, SAM 2, experiments, plots | ⏳ Calibration and tracking runs done locally; analysis, plots and commits remain |
| Tuesday, 22 Dec | Analysis write-up, report, poster, README, zip | Phase 5 |

### Today (Monday)
| Step | Task | Running in the background |
|---|---|---|
| 1 | ✅ Evaluation code (Alp) · ✅ tracker (Giulia) | ✅ DAVIS subset, ✅ SAM 2 |
| 2 | ✅ Copy, Flow Only, Flow + GrabCut · ✅ SAM 2 runs and measurements | |
| 3 | ✅ DAVIS calibration → parameters locked locally | Calibration grid |
| 4 | ✅ Full tracking + re-initialisation for the 3 classical methods, ms/frame | ✅ SAM 2 runs |
| 5 | Tables, J curves, flow-magnitude analysis | |
| Evening | **Checkpoint:** all tables and curves ready? Make the figures with a script, so Tuesday is only writing | |

### If we fall behind (cut in this order)
1. Fewer DAVIS sequences (2–3) and a smaller grid.
2. Physical measurements and correlation (H8) → Tuesday morning.
3. Re-initialisation only for Flow Only and Flow + GrabCut.
4. **Never cut:** full tracking with all 4 methods, the J/F table, the per-frame J curves.

---

## 4. Notes for the report

Things that differ from the proposal or roadmap; we mention them as limitations:
- **V1:** The camouflage is weak. The person–surroundings colour distance only falls from 98 (C) to 89.
- **V2:** It is also a low-contrast video (colour distance 24), so it challenges GrabCut too, not only optical flow. It was recorded at 24 fps, and the person wears a dark hood. Its masks are coarser because of the darkness.
- **V3:** The acceleration is moderate, from about 3 to 9 px/frame.
- **Camera:** Not perfectly fixed. The background drifts vertically by ~9 px (C), ~32 px (V1), ~14 px (V2), ~20 px (V3) at 480p.
- **Durations:** The trimmed C (11.5 s) and V3 (10.6 s) are shorter than the 12–15 s in the proposal.
- **Inter-annotator check:** Not done. Each frame was annotated by one person.
- **F saturates:** the official DAVIS F tolerance (~8 px at 480p) is large for our person (~50 px wide), so F is ≈ 1 for good masks. We also report **F2** (2 px tolerance), which separates boundary quality better (SAM 2: F 0.97 vs F2 0.71 in V2).
- **SAM 2 runtime:** measured on Apple MPS (M5), the classical methods on CPU, so the runtime comparison is not on equal hardware.
