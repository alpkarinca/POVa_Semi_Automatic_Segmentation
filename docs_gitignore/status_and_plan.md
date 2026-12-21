# POVa: Status, remaining work and plan check

*As of the morning of Monday, 21 December 2026. References: [roadmap](../docs/roadmap.md) and [proposal](../docs/Project%20Proposal%20-%2018.11.26.pdf). Turkish version: [durum_ve_plan.md](durum_ve_plan.md).*

## In short
- **Done:** All four videos are recorded and split into frames. 78 reference masks are drawn and on GitHub (the data part of Phase 2).
- **Left over from Sunday's plan:** The hypotheses. The draft is in [docs/hypotheses.md](../docs/hypotheses.md); it must be reviewed and **committed before the experiments**.
- **Not started:** Phase 1 (tracker code and DAVIS calibration), Phases 3, 4 and 5. There is no tracker or evaluation code in the repo yet.
- **Plan:** Monday is very full. The plan holds if the experiments and the J/F tables are finished today. The order of work and what to cut if needed are below.

---

## 1. Done so far

### Videos (roadmap Phase 2 "Video Recording", proposal §3 "Dataset")
All four conditions are recorded. In every video the motion starts at second 3; the last 3 seconds were recorded as extra margin and are not used.

| Video | Condition | Original | fps | Range used | Frames |
|---|---|---|---|---|---|
| C | Control | 1920×1080, 17.5 s | 30 | 3.00–14.47 s | 344 |
| V1 | Camouflage | 1920×1080, 18.5 s | 30 | 3.00–15.47 s | 374 |
| V2 | Low light | 1920×1080, 17.4 s | **24** | 3.00–14.42 s | 274 |
| V3 | Sudden acceleration | 1920×1080, 16.6 s | 30 | 3.00–13.57 s | 317 |

### Frame extraction ([code/extract_frames.sh](../code/extract_frames.sh))
- **Resolution:** Frames are 854×480 JPGs, the same size as the 480p version of DAVIS. Names start at `00000.jpg`, which is also what SAM 2 expects.
- **End point:** Computed from each video's own duration (duration − 3 s).
- **fps:** Each video is extracted at its native frame rate, so no frames are duplicated. This matters for V2 (24 fps): a duplicated frame would show zero motion and corrupt the optical flow measurements.

### Reference masks (roadmap Phase 2 "Annotation Protocol")
- **Tool:** CVAT, polygons, AI tools off. Exported as "Segmentation mask 1.1"; the PNGs from `SegmentationClass` are in `masks/<video>/`.
- **Format:** Black pixels are background, coloured (192,96,96) pixels are the person. Read in code with `mask.any(axis=2)`.
- **Checks:** Every mask was checked for size, file name and being a single region, and all were overlaid on their frames and inspected visually.

| Video | Sampling | Masks |
|---|---|---|
| C | 0–340, every 20 frames | 18 |
| V1 | 0–360, every 20 frames | 19 |
| V2 | 0–272, every 16 frames (0.67 s at 24 fps) | 18 |
| V3 | Every 20 frames up to 240; in the fast part 245, 255, 260, 265, 270, 275, 280, 290, 300, 310 | 23 |
| **Total** | | **78** |

The fast part of V3 follows the adaptive sampling in the roadmap (every 5–10 frames during fast motion).

### Hypotheses (roadmap Phase 2 "Writing and Fixing the Hypotheses")
The draft is ready: [docs/hypotheses.md](../docs/hypotheses.md). It starts with values measured only from the frames and masks: speed, person–surroundings colour distance, brightness. Then come 8 hypotheses (H1–H8), each stating what is expected, why, and how it will be checked.

### Repo
- **GitHub:** `alpkarinca/POVa_Semi_Automatic_Segmentation` (public). It contains the videos, frames, masks and the script.
- **Commit messages:** Claude's co-author lines were removed from the history.

---

## 2. Status by phase

| Phase (roadmap) | Status | Missing |
|---|---|---|
| **1:** Tracker and DAVIS calibration | ❌ Not started | All the code, downloading DAVIS, locking the parameters |
| **2:** Data, reference masks, hypotheses | 🟡 Almost done | Review and commit the hypotheses |
| **3:** Experiments (4 methods) | ❌ | SAM 2 is not installed; the runs and the runtime measurements |
| **4:** Evaluation and analysis | ❌ | J, F, J&F; curves; re-initialisation; FP/FN; physical measurements |
| **5:** Report and poster | ❌ | Report, poster, figures, README, zip |

---

## 3. Remaining work

### Phase 2: hypotheses (first thing today)
- [ ] **Review:** Read the draft in [docs/hypotheses.md](../docs/hypotheses.md). If you disagree with an expectation or threshold (for example "the J drop in V1 is at most 0.05"), change it **now**; it cannot be changed after the experiments.
- [ ] **Commit:** Before the first experiment, with a clear message such as `hypotheses (written before experiments)`. The commit time is the proof that they were written beforehand.
- **What we saw in the data (already taken into account in the draft):**
  - **V1:** The camouflage is weak. The person–surroundings colour distance only falls from 98 to 89.
  - **V2:** Very low contrast (colour distance 24), so V2 also makes GrabCut harder. It is also 24 fps.
  - **V3:** The acceleration is moderate: from about 3 to 9 px/frame.

### Phase 1: tracker and calibration
- [ ] **Common interface:** `step(frame_t, mask_t, frame_t1) -> mask_t1` (proposal §1).
- [ ] **Methods:** Copy Previous Mask; Flow Only (Farnebäck + backward warping); Flow + GrabCut (trimap, ROI, GrabCut only in the uncertain band).
- [ ] **Failure cases:** If the mask becomes empty, keep the previous mask; clip the ROI to the image border; if GrabCut fails, use the warped mask.
- [ ] **DAVIS 2017 trainval 480p (~800 MB):** Start the download in the background right away. Pick a few single-person sequences, for example `hike`, `lucia`, `parkour`, `dance-twirl` and `breakdance`. For multi-person sequences, use one person's mask.
- [ ] **Calibration:** Try a **small** grid (~20–30 combinations) over the Farnebäck window and pyramid levels, the trimap band width and the number of GrabCut iterations.
- [ ] **Lock the parameters:** Write them to a config file and commit it. Do not change them on your own videos afterwards (roadmap Phase 1).

### Phase 3: experiments
- [ ] **Install SAM 2:** On the Mac (Apple M5, 16 GB), PyTorch 2.15 is installed and MPS works; there is no CUDA. To do: clone the official repo and run `pip install -e .`; download the `sam2.1_hiera_base_plus.pt` checkpoint; start the video predictor on MPS. Start the installation in the morning, so that any problem is found early.
- [ ] **Full tracking:** 4 methods × 4 videos, from the `00000` mask to the end of the video.
- [ ] **Re-initialisation:** Restart from every reference mask and run until the next reference frame. The total cost is about one full tracking run.
- [ ] **Runtime:** ms/frame for each method. State in the report that SAM 2 runs on MPS and the others on the CPU.
- [ ] **Storage:** Save the predicted masks as PNGs under `results/<method>/<video>/`. All analysis and figures are produced from these.

### Phase 4: evaluation and analysis
- [ ] **Metrics:** J (IoU), F (boundary accuracy) and J&F. The official `davis2017-evaluation` code can be used for F; it is faster than writing it yourselves.
- [ ] **"How much":** Method × video table and per-frame J curves.
- [ ] **"When":** In full tracking, the first reference frame with J < 0.5 is the moment of track loss. Compare it with the re-initialisation results to decide whether the loss is gradual or sudden.
- [ ] **"Why":** Compare Flow Only and Flow + GrabCut through FP and FN. Measure colour similarity, mean brightness and flow magnitude for each frame and relate them to the J drops.
- [ ] **SAM 2 cost:** Report the accuracy gap together with the ms/frame gap.

### Phase 5: deliverables
- [ ] Evaluation of the hypotheses (H1–H8 one by one: confirmed / rejected / could not be tested); side-by-side overlay figures of failed frames; performance curves.
- [ ] Report, poster, README (installation, order of running, folder structure) and zip.

### Deviations to mention in the report
- **V1 and V3:** The conditions are weaker than planned (see the notes above).
- **Camera:** Not perfectly fixed. At 480p the background drifts vertically: C ~9 px, V1 ~32 px, V2 ~14 px, V3 ~20 px.
- **Durations:** The trimmed C (11.5 s) and V3 (10.6 s) are shorter than the 12–15 s in the proposal.
- **V2:** 24 fps, and the person wears a dark hood.
- **V2 masks:** Coarser than the others because of the darkness; the gap between the legs is included in a few frames.
- **Inter-annotator check:** This roadmap step was not done. Each frame was annotated by one person; mention it as a limitation in the report.

---

## 4. Day-by-day plan check

| Day | Plan | Status |
|---|---|---|
| Sunday, 20 Dec | Annotations and hypotheses | 🟡 Annotations ✅ (78 masks). Hypothesis draft ready, waiting for commit |
| Monday, 21 Dec | Code, calibration, SAM 2, experiments, plots | ⚠️ The riskiest day |
| Tuesday, 22 Dec | Analysis write-up, report, poster, README, zip | Feasible if the experiments and tables are finished today |

**Assessment:**
1. If the hypotheses are not committed **before the first experiment**, the commitment in the proposal is broken. So this should be Monday's first task.
2. Monday holds almost all of the technical work in the proposal. Since you do everything together, write code during the waiting times, while the long jobs (DAVIS download, SAM 2 installation and runs, the calibration grid) run in the background.
3. Write the evaluation code (J, F) before or right after the tracker. The calibration also needs J and F.

### Suggested order for Monday
| Step | Task | In the background |
|---|---|---|
| 1 | Review the hypotheses → commit | DAVIS download, SAM 2 installation |
| 2 | Evaluation code: J, F, J&F, FP/FN; test it on the C masks | |
| 3 | Copy, Flow Only, Flow + GrabCut and the failure cases | |
| 4 | DAVIS calibration → lock the parameters → commit | Calibration grid |
| 5 | Full tracking + re-initialisation (4 videos × 3 classical methods), ms/frame | SAM 2 runs |
| 6 | Tables, J curves, physical measurements | |
| Evening | Checkpoint: are all tables and curves ready? | |

### What to cut if you fall behind (least important first)
1. Reduce DAVIS to 2–3 sequences and a small grid.
2. Move the physical measurements and the correlation (H8) to Tuesday morning.
3. Run re-initialisation only for Flow Only and Flow + GrabCut.
4. Do not cut: the hypotheses, full tracking with all 4 methods, the J/F table, the per-frame J curve. These are the core of the proposal.

### Notes for Tuesday
- Produce the figures for the report and poster (overlays, curves) with a script on Monday evening, so that only the writing is left for Tuesday.
- **Zip:** Check the submission size limit. The videos are 133 MB and the frames ~250 MB; since the frames can be regenerated with the script, it may make sense to leave them out of the zip.
- **README:** Installation (pip packages, SAM 2 checkpoint), order of running (frame extraction → tracker → SAM 2 → evaluation → figures), folder structure.
