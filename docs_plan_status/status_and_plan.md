# POVa: Our plan

*Updated Monday, 21 December 2026, evening (Phases 1--4 complete; Phase 5 in progress). Based on our [roadmap](../docs/roadmap.md) and [proposal](../docs/Project%20Proposal%20-%2018.11.26.pdf).*

| Phase (roadmap) | Status |
|---|---|
| 1: Tracker and DAVIS calibration | ✅ Done |
| 2: Data, reference masks, hypotheses | ✅ Done |
| 3: Experiments (4 methods) | ✅ Done |
| 4: Evaluation and analysis | ✅ Done |
| 5: Report and poster | 🟡 In progress |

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
- [x] Work split into independent tasks with shared rules: [tasks/shared_rules.md](../tasks/shared_rules.md), [tasks/alp/task.md](../tasks/alp/task.md), [tasks/giulia/task.md](../tasks/giulia/task.md). DAVIS is used only for calibration; all experiments use our 4 videos and 78 masks.
- [x] Predicted masks (PNG) and CSVs are committed to GitHub (~43 MB for all 4 methods); DAVIS, SAM 2 checkpoint and `__pycache__` are ignored.

### Phase 1: evaluation code, tracker, calibration ✅
- [x] **`code/evaluate.py`** (Alp): J, F (official DAVIS boundary measure, ~8 px tolerance), J&F, FP, FN, plus **F2** (same F with a strict 2 px tolerance). Self-test passes on all 78 masks.
- [x] **Checked against the official DAVIS code** (`davis2017-evaluation`, `metrics.py`): J, F and F2 are identical on all 592 scored frames of the 4 methods (max difference 0.000005, rounding only). All Phase 4 scripts were re-run with the same output (21 Dec, evening).
- [x] **DAVIS subset** (Giulia) downloaded to `data/DAVIS/` (git-ignored): `hike`, `lucia`, `parkour`, `dance-twirl`, `breakdance`.
- [x] **Tracker** (Giulia): `code/tracker.py` with Copy Previous Mask, Flow Only (backward Farnebäck flow + `remap` of the mask), Flow + GrabCut (trimap band, ROI, GrabCut in the band) and the failure cases (empty mask, ROI clipped to the image, GrabCut error → warped mask). Runner `code/run_tracking.py`, visual and failure-case check `code/check_tracker.py`.
- [x] **Calibration on DAVIS** (`code/calibrate.py`): 15 grid settings, 424 frames, in two stages (flow first, then GrabCut with the flow fixed). Full grid in `results/calibration.csv`.
  - Best Flow: winsize 9, levels 3 (DAVIS J 0.315, F 0.363).
  - Best Flow + GrabCut: band 15, iterations 3 (DAVIS J 0.548, F 0.528).
- [x] **Parameters locked** in `code/config.json` and committed (`52ac4af`). Not tuned on our videos.

### Phase 3: experiments ✅
- [x] **SAM 2** (Alp) installed (Python 3.14, MPS, no venv needed; `~/sam2`, checkpoint `sam2.1_hiera_base_plus.pt`; `code/install_sam2.sh`), run with `code/run_sam2.py`.
- [x] **Copy, Flow Only, Flow + GrabCut** (Giulia) run with `code/run_tracking.py` and the locked config.
- [x] **Full tracking + re-initialisation + runtime** for all 4 methods on all 4 videos; masks in `results/<method>/full|reinit/<video>/`, scores in `results/<method>/scores.csv`, runtime in `results/<method>/runtime.csv`.

  First look, full tracking (mean J over the reference frames / first reference frame with J < 0.5):

  | Method | C | V1 | V2 | V3 | ms/frame |
  |---|---|---|---|---|---|
  | Copy | 0.00 / 20 | 0.02 / 20 | 0.04 / 16 | 0.00 / 20 | 0.1 (CPU) |
  | Flow Only | 0.30 / 40 | 0.20 / 60 | 0.08 / 16 | 0.19 / 60 | 75–118 (CPU) |
  | Flow + GrabCut | 0.72 / 280 | 0.71 / 280 | 0.04 / 16 | 0.74 / 280 | 150–231 (CPU) |
  | SAM 2 | 0.96 / never | 0.95 / never | 0.88 / never | 0.95 / never | 854–887 (MPS) |

  - Flow Only's error is mostly **FP** (the mask grows into the background), not FN as H2(b) expected.
  - Flow + GrabCut also grows slowly (FP); in C, V1 and V3 it crosses J = 0.5 around frame 280.
  - In V2 both classical methods are lost at the first reference frame; GrabCut makes it worse.
  - SAM 2 never loses the person; full ≈ re-init (no drift).

### Phase 4: per-frame measurements ✅
- [x] **`code/measurements.py`** (Alp) → `results/measurements.csv`: brightness, colour distance, speed on every reference frame. Same values as in [docs/hypotheses.md](../docs/hypotheses.md).
- [x] **`code/flow_magnitude.py`** (Giulia) → `results/flow_magnitude.csv`: 74 annotated frames excluding frame 0, with mean backward-flow magnitude on the person and background, computed with the locked flow. V3 check passes: 2.713 px/frame before frame 255, 7.859 after.

### Phase 4: tables and curves (Alp) ✅
- [x] **`code/make_tables.py`** → `results/tables/` (CSV + Markdown):
  - **How much:** `summary` (mean J, F, F2, J&F per method × video, full and re-init; compact report table; GrabCut gain for H2(c); drop vs C for H3/H4/H6(b)).
  - **When:** `track_loss` (first reference frame with J < 0.5, time in s, and the local re-init J at that frame: high local J = gradual drift, low local J = sudden local loss).
  - **Why, errors:** `errors` (mean FP, FN, FP share).
  - **SAM 2 cost:** `runtime` (re-init ms/frame as main column) and `cost` (J gap vs time ratio).
- [x] **`code/plot_curves.py`** → `figures/`: `curves_<video>.png` (J and F2 per reference frame, full = line, re-init = hollow markers), `fp_fn.png`, `cost.png`.
- [x] **Method colours** changed to a colour-blind safe set (validated, worst pair ΔE 12.6): Flow Only `#257de0`, Flow + GrabCut `#f47230`, SAM 2 `#00b894`, Copy `#9e9e9e` ([shared rules](../tasks/shared_rules.md), section 8).
- Findings, first look (the hypotheses are judged in Phase 5):
  - Flow + GrabCut loses C, V1, V3 at frame 280 with local J still 0.69–0.74 → **gradual drift**; V2 is a **sudden** loss at frame 16 (local J = full J = 0.28).
  - Flow Only's error is mostly **FP** (77–93 % in full tracking), the opposite of H2(b); it is lost at frame 40 in C (H2(a) expected J > 0.5 most of the video).
  - GrabCut gain in C: ΔJ +0.42, ΔF2 +0.54 (bigger on the boundary, as H2(c) says).
  - J(C) − J(V1) for Flow + GrabCut is 0.004 → by our own rule H3 **could not be tested** (V1 too easy).
  - Flow Only is lost at frame 60 in V3, long before the fast part (H5(b) expected the loss inside it).
  - Runtime order Copy 0.1 < Flow Only 85 < Flow + GrabCut 212 < SAM 2 819 ms/frame (re-init means), as H7 says.

### Phase 4: correlation and overlays (Giulia) ✅
- [x] **`code/correlation.py`** (H8) → `results/tables/correlation.csv`/`.md` (80 rows): Spearman correlations of local J with brightness, colour distance, speed and flow magnitude, pooled and per video; scatter plot `figures/h8_scatter.png` (points coloured by video).
- [x] **`code/overlays.py`** → eight per-video comparisons `figures/overlay_<video>_<frame>.png` (track-loss frame of Flow + GrabCut plus the next reference frame) and the summary `figures/overlay_grid.png`; J labels checked against `scores.csv`, TP/FP/FN in their overlay colours, V2 brightened ×3 for display only.
- Findings, first look:
  - In V2 the flow sees only **37 %** of the real motion (1.63 vs 4.36 px/frame); in C, V1, V3 the ratio is 0.96–1.07 (see notes) → mechanism of H4.
  - In V3 the correlation of local J with flow magnitude is weak (Flow Only ρ = −0.06), but this is biased by the short fast-part intervals (see notes).
  - Pooled correlations mostly separate V2 from the rest; for H8 we use the per-video rows.

---

## 2. To do (in this order)

### Phase 5: deliverables (split: [Alp](../tasks/alp/task.md) · [Giulia](../tasks/giulia/task.md), task 3; rules in [shared rules](../tasks/shared_rules.md), section 9; requirements in [project guidelines](../docs/project_guidelines.md))
Points: solution 10 (done), **report 8, poster + presentation 12**.
- [x] **Hypotheses** (Alp): `docs/hypothesis_results.md`, H1–H8: confirmed / partly / rejected / could not be tested, with evidence.
- [x] **README** (Alp): installation, order of running, example data, folder structure.
- [ ] **Report, LaTeX** (≥ 2 A4 pages): `main.tex`, introduction, related work, method, data (Giulia); results, discussion, limitations (Alp).
  - **Compile with Tectonic** (`brew install tectonic`, then `cd docs/report && tectonic main.tex` on Alp's Mac). Tectonic compiles `.tex` to PDF; it does not convert Markdown to LaTeX. Giulia's Windows installation is also available.
- [ ] **Poster, A3 portrait** (Giulia): task, solution, how well it works, main challenges, roles; `docs/poster/` (source + PDF).
- [ ] **Read the other's code** (both): notes in `docs/code_notes_<name>.md`; each of us must explain every part at the poster session (AI rule).
- [ ] **Zip script** (Giulia): `code/make_zip.sh`; source, report PDF, poster PDF, example data, README.
- [ ] **Together at the end:** abstract, conclusion, **team roles**, **AI-use paragraph** (both required by the guidelines); compile the report; poster check against the hypothesis results; rehearse explaining each other's code; decide about the old `Co-Authored-By` lines; build the zip and submit in IS BUT.
- [ ] **Poster session (January):** both must attend.

### Phase 5 progress
- [x] Created the LaTeX report entry point, section placeholders, and Giulia's bibliography file.
- [x] Prepared a visual-first A3 portrait poster brief for the external AI, including instructions to upload the FIT logo and the original overlay/curve/cost figures as attachments; removed the exploratory local poster files at Giulia's request.
- [x] Installed Tectonic 0.17.0 on Giulia's Windows machine and compiled `docs/report/report.pdf`; BibTeX still reports that Alp's `refs_alp.bib` is missing.
- [x] Drafted Giulia's introduction, related-work, method, and data sections with citations and values checked against the code and results.
- [ ] Integrate Alp's report sections and bibliography, complete the shared sections, and recompile the full report without missing-reference warnings.
- [ ] Generate the final A3 portrait poster (editable source + PDF), verify its takeaways against `docs/hypothesis_results.md`, write code notes, and test the ZIP script.

---

## 3. Schedule

| Day | Plan | Status |
|---|---|---|
| Sunday, 20 Dec | Annotations and hypotheses | ✅ Annotations on Sunday; hypotheses committed Monday 11:30, before any experiment |
| Monday, 21 Dec | Code, calibration, SAM 2, experiments, plots | ✅ Code, calibration, all experiments, tables, curves and overlays |
| Tuesday, 22 Dec | Analysis write-up, report (LaTeX), A3 poster, README, zip | Phase 5 |
| January | Poster session (both must attend) | |

### Today (Monday)
| Step | Task | Status |
|---|---|---|
| 1 | Evaluation code (Alp) · tracker (Giulia) | ✅ |
| 2 | SAM 2 runs, measurements (Alp) · Copy, Flow Only, Flow + GrabCut (Giulia) | ✅ |
| 3 | DAVIS calibration → lock the parameters → commit | ✅ |
| 4 | Full tracking + re-initialisation for all methods, ms/frame | ✅ |
| 5 | Tables, curves, FP/FN (Alp) · flow magnitude, correlation, overlays (Giulia) | ✅ |
| Evening | **Checkpoint:** all tables and curves ready? Figures are made by scripts, so Tuesday is only writing | ✅ |

### If we fall behind (cut in this order)
1. Poster details (keep the layout simple; reuse the existing figures).
2. Extra overlay figures in the report (keep `overlay_grid.png` only).
3. **Never cut:** the hypothesis evaluation, the J/F table, the per-frame J curves, the README.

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
- **Calibration grid:** `levels` 3 and 5 give identical results, because OpenCV's Farnebäck stops adding pyramid levels when the image gets smaller than ~32 px (at 480p with `pyr_scale` 0.5 that is after 3 levels). So the levels dimension of the grid had in effect only one value. Also, both chosen values are at the edge of the grid (winsize 9 = smallest tried, band 15 = largest tried), so the true optimum may lie outside it. We keep the locked values and do not extend the grid.
- **Calibration vs our videos:** the calibrated tracker is much better on our videos than on DAVIS (Flow + GrabCut J 0.72 on C vs 0.55 on DAVIS), because DAVIS has faster, more complex motion.
- **V2, Flow + GrabCut falls back to Flow Only:** after the track is lost (frame 16) the mask shrinks; from frame 103 on, the eroded mask (31 px kernel, band 15) is empty, so the tracker skips GrabCut and returns the warped mask (failure case "no sure foreground"). This happens in 171 of 273 steps in V2, and never in C, V1, V3. So in the second half of V2, "Flow + GrabCut" results are in fact Flow Only results. It is a consequence of the loss, not its cause.
- **Runtime depends on mask size:** Flow + GrabCut in V2 takes 150 ms/frame in full tracking but 345 ms/frame in re-init, because in full tracking the mask is tiny (and GrabCut is skipped). For the runtime comparison (H7) we use the **re-init** times, where the mask always has a realistic size.
- **V3 re-init intervals have different lengths:** in the fast part the intervals are 5–10 frames, in the slow part 20 frames. A short interval accumulates less drift, so the local J of the fast part is artificially high. H5(c) compares exactly these, so read as is it would mislead: compare the J loss per frame instead of per interval, or report this as a limitation.
- **V3 mean J gives extra weight to the fast part:** 10 of its 22 reference frames are in the fast part (frame ≥ 255). So comparing the mean J of C and V3 (the drop table for H3/H5) is not fully fair; say so in the report.
- **Calibration scores include frame 0:** `calibrate.py` also averages frame 0 (the input mask compared with itself, always 1.0). This adds the same amount to every grid setting, so it does not change the chosen parameters, but the DAVIS J/F values in `results/calibration.csv` are slightly too high.
- **V2, optical flow sees only 37 % of the motion:** the mean flow magnitude on the person is 1.63 px/frame in V2, while the mask centre really moves 4.36 px/frame (ratio 0.37). In C, V1 and V3 the ratio is 0.96–1.07, so there the flow measures the motion correctly. This is the mechanism of H4: in the dark, brightness constancy breaks, the flow underestimates the motion, the mask lags behind the person, and the track is lost at frame 16. In V3 the ratio is 1.07, so this acceleration did not break the small-displacement assumption of the flow.
- **V3 correlations are biased by the interval length:** the fast-part points of V3 (flow 8–10 px/frame) have high local J (0.7–0.9) because their re-init intervals are only 5 frames long. So the weak correlation of J with flow magnitude in V3 (Flow Only ρ = −0.06) does not mean that speed has no effect; our measurement cannot answer this question for H5/H8.
- **Pooled ("all") correlations mostly separate V2 from the rest:** brightness falls into two groups (V2 ≈ 30, the others ≈ 130), so e.g. SAM 2's pooled brightness ρ = 0.75 comes from this split, not from frame-to-frame changes. For H8 we rely on the per-video rows.
