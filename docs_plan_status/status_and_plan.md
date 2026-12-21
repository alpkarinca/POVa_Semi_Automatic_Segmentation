# POVa: Our plan

*Updated Monday, 21 December 2026, 11:30. Based on our [roadmap](../docs/roadmap.md) and [proposal](../docs/Project%20Proposal%20-%2018.11.26.pdf).*

| Phase (roadmap) | Status |
|---|---|
| 1: Tracker and DAVIS calibration | ❌ Not started |
| 2: Data, reference masks, hypotheses | ✅ Done |
| 3: Experiments (4 methods) | ❌ Not started |
| 4: Evaluation and analysis | ❌ Not started |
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

---

## 2. To do (in this order)

### Phase 1: tracker and calibration
- [ ] **Download DAVIS 2017 trainval 480p** (~800 MB) into `data/` and add `data/` to `.gitignore`. Start it first so it downloads while we write code.
- [ ] **Evaluation code** (`code/evaluate.py`): J (IoU), F (boundary accuracy), J&F, FP and FN. We need it already for the calibration. Test it on our C masks: a mask compared with itself must give J = F = 1.
- [ ] **Tracker** (`code/tracker.py`), with one interface `step(frame_t, mask_t, frame_t1) -> mask_t1`:
  - [ ] Copy Previous Mask
  - [ ] Flow Only: Farnebäck optical flow + warping the mask
  - [ ] Flow + GrabCut: trimap around the warped mask, ROI, GrabCut only in the uncertain band
  - [ ] Failure cases: empty mask → keep the previous one; ROI clipped to the image; GrabCut error → use the warped mask
- [ ] **Calibration on DAVIS:** a few single-person sequences (e.g. `hike`, `lucia`, `parkour`, `dance-twirl`, `breakdance`) and a small grid: Farnebäck window and pyramid levels, trimap band width, GrabCut iterations.
- [ ] **Lock the parameters:** write them to a config file and commit. We do not change them on our own videos afterwards.

### Phase 3: experiments
- [ ] **Install SAM 2** with the Hiera-B+ checkpoint (`sam2.1_hiera_base_plus.pt`). On our Mac it runs on MPS (Apple GPU); there is no CUDA, so install with `SAM2_BUILD_CUDA=0`. Start this early, in the background.
- [ ] **Full tracking:** 4 methods × 4 videos, from the `00000` mask to the end of the video.
- [ ] **Re-initialisation:** restart each method from every reference mask and run to the next reference frame.
- [ ] **Runtime:** ms/frame for each method (SAM 2 on MPS, the others on the CPU).
- [ ] **Save** all predicted masks as PNGs in `results/<method>/<video>/`.

### Phase 4: evaluation and analysis
- [ ] **How much:** table of mean J, F and J&F for each method and video; per-frame J curves.
- [ ] **When:** the first reference frame with J < 0.5 in full tracking = moment of track loss. Compare with re-initialisation to see if the loss is gradual or sudden.
- [ ] **Why:** FP vs FN for Flow Only and Flow + GrabCut. Per-frame colour similarity, brightness and flow magnitude, compared with the J drops.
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
| Monday, 21 Dec | Code, calibration, SAM 2, experiments, plots | ⏳ Today: Phases 1, 3 and most of 4 |
| Tuesday, 22 Dec | Analysis write-up, report, poster, README, zip | Phase 5 |

### Today (Monday)
| Step | Task | Running in the background |
|---|---|---|
| 1 | Evaluation code, tested on the C masks | DAVIS download, SAM 2 installation |
| 2 | Copy, Flow Only, Flow + GrabCut, failure cases | |
| 3 | DAVIS calibration → lock the parameters → commit | Calibration grid |
| 4 | Full tracking + re-initialisation for the 3 classical methods, ms/frame | SAM 2 runs |
| 5 | Tables, J curves, physical measurements | |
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
