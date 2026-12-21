# Hypothesis results

**Team:** Alp Karınca, Giulia Orrù · **Written:** 22 December 2026, after all experiments (Phase 5).

This file judges the hypotheses in [hypotheses.md](hypotheses.md), which were committed before any experiment (`7b43dd2`) and are not changed. For each hypothesis we use exactly the **Check** written there. The report and the poster refer to this file and never give a different verdict.

**Verdicts:** confirmed · partly confirmed · rejected · could not be tested.

**Sources** (all final, nothing was re-run):
- `results/tables/summary.md` (mean J / F / F2, GrabCut gain, drop vs C), `track_loss.md`, `errors.md`, `runtime.md`, `cost.md`, `correlation.md`
- per-frame values from `results/<method>/scores.csv` (shown in `figures/curves_<video>.png`); values marked *(scores.csv)* are not in a table, so the report gives them by referring to this file
- `results/measurements.csv` (person speed per reference frame)
- `results/flow_magnitude.csv` and the plan's notes (flow vs real motion in V2)
- `figures/overlay_grid.png`

Unless written otherwise, "J" is the mean J over the reference frames in **full tracking**, and "local J" is J from re-initialisation.

---

## H1. Copy Previous Mask is a very low lower bound: **confirmed**

**Evidence.**
- Track loss (`track_loss.md`) is at the **first** reference frame in every video: C 20, V1 20, V2 16, V3 20 (all 0.67 s).
- Mean J (`summary.md`): C 0.00, V1 0.02, V2 0.04, V3 0.00. After frame 40 J is 0.000 at almost every reference frame *(scores.csv)*.
- The one exception is the one we predicted: V2 frame 272, J = 0.62, where the person walks back through the starting position *(scores.csv)*.

**Why.** As expected: the person moves ~4 px/frame, so after 20 frames the copied mask hardly overlaps them. One detail differs from our summary table ("lost at once, FN"): the errors are **FP and FN in equal parts** (FP share 52–54 %, `errors.md`), because the copied mask is a full person shape in the wrong place, which gives one FP and one FN region of about the same size.

---

## H2. Control video: Flow Only drifts slowly, GrabCut helps mostly on the boundary

### H2(a): **rejected**
Flow Only does not stay above J = 0.5 for most of C.

**Evidence.** Track loss at frame **40** (1.33 s), with 94 % of the reference frames lost (`track_loss.md`); mean J 0.29 (`summary.md`). The drift itself is **gradual**, as predicted: J 0.62 (frame 20) → 0.44 (40) → 0.36 (60) → … → 0.19 (220–240) *(scores.csv, `curves_C.png`)*, and the local J at the loss frame is still 0.57, so it is not a sudden local failure.

**Why.** The "slow" part was right, the speed was not: errors pile up much faster than we thought, because the mask grows into the background (H2(b)).

### H2(b): **rejected**
The main error of Flow Only is **false positives**, not false negatives.

**Evidence.** C, full tracking: FP 12 079 vs FN 2 876 px, FP share **81 %**; re-init also 81 % (`errors.md`, `fp_fn.png`). The same holds in every video (77–93 % in full tracking).

**Why.** The warped mask does not shrink, it grows: background pixels near the person (grass between the legs, the tree line behind them) get flow vectors that point into the mask, so the backward `remap` copies mask values onto them. The camera drift (9–32 px) makes background flow non-zero, which adds to this. Once background is in the mask it is never removed, because nothing in Flow Only looks at the image content. `overlay_grid.png` shows these FP regions.

### H2(c): **confirmed**
**Evidence.** GrabCut gain in C (`summary.md`, full tracking): ΔJ **+0.42**, ΔF **+0.46**, ΔF2 **+0.54**. Flow + GrabCut is higher in J, and the gain is bigger in F and even more in the strict F2.

**Note.** In re-init the official F gain is smaller than the J gain (ΔJ +0.13, ΔF +0.08), but F2 still gains more (+0.19); the official F saturates near 1 on our small person (see the plan's notes). Also, most of GrabCut's gain is not "only boundary": it stops the FP growth of Flow Only (FP 12 079 → 3 718 px in C, `errors.md`).

---

## H3. Camouflage (V1)

### H3(a): **could not be tested**
**Evidence.** Drop of J from C to V1 (`summary.md`): Flow + GrabCut **0.004**, Flow Only 0.092. In re-init the drops are 0.054 (Flow + GrabCut) and 0.026 (Flow Only), and the extra error of Flow + GrabCut in V1 is FN (646 → 1 184 px), not FP (1 511 → 1 252 px) (`errors.md`).

**Why.** Our V1 was too easy: the colour distance only falls from 98 to 89 (`hypotheses.md`, section 0), and Flow + GrabCut's J does not change (0.72 vs 0.71). Following the rule written in `hypotheses.md`, we do not call this confirmed or rejected. Note: the rule says "close to zero for **both** methods"; Flow Only's full-tracking drop (0.09) is not zero, but it cannot be a colour effect (Flow Only does not use colour, H3(c)), and in re-init it is only 0.03. The direction in full tracking (GrabCut drops less) and in re-init (GrabCut drops more) disagree, so the data give no answer.

### H3(b): **confirmed**
**Evidence.** J of Flow + GrabCut: C 0.718, V1 0.714, drop **0.004 ≤ 0.05** (`summary.md`). Same track loss frame (280) in both (`track_loss.md`).

### H3(c): **partly confirmed**
**Evidence.** Local J is about the same: C 0.672, V1 0.646 (re-init, `summary.md`), and V1 is lost even a bit later (frame 60 vs 40, `track_loss.md`). But in full tracking J drops from 0.29 to 0.20, with FP 27 505 vs 12 079 px (`errors.md`).

**Why.** Per interval, the flow works as well in V1 as in C, as predicted. Over the whole video V1 collects more FP; a likely reason is the larger camera drift in V1 (~32 px vs ~9 px in C), which moves the background and pulls more of it into the mask. We did not measure this directly.

---

## H4. Low light (V2): the hardest video for both classical methods

### H4(a): **confirmed**
**Evidence.** Mean J, lowest of the four videos for both methods (`summary.md`): Flow Only **0.08** (others 0.19–0.29), Flow + GrabCut **0.04** (others 0.71–0.74). Drop vs C: 0.22 and 0.68.

### H4(b): **confirmed**
**Evidence.** Flow Only track loss: V2 frame **16** (0.67 s), C frame 40 (1.33 s) (`track_loss.md`). The V2 curve is steeper: 0.25 at frame 16, 0.15 at 32, 0.03 at 80 (`curves_V2.png`, scores.csv). Local J in V2 is 0.25 vs 0.67 in C (re-init, `summary.md`), so even a fresh start fails within one interval.

**Why (mechanism).** In V2 the mean flow on the person is **1.63 px/frame**, while the mask centre really moves **4.36 px/frame**: the flow sees only **37 %** of the motion (`flow_magnitude.csv`; in C, V1, V3 the ratio is 0.96–1.07). In the dark, brightness constancy and image gradients break down, the flow underestimates the motion, and the mask stays behind the person.

### H4(c): **confirmed**
**Evidence.** Full tracking: J of Flow + GrabCut **0.04 ≤** Flow Only 0.08 (GrabCut gain ΔJ −0.04, ΔF −0.16, `summary.md`). Errors go both ways: Flow + GrabCut FP 3 917, FN 8 656 px (FP share 31 %); re-init FP 4 230, FN 4 821 (47 %) (`errors.md`).

**Notes.** In re-init GrabCut still adds a little J (+0.08) but lowers F (−0.10) and F2 (−0.04). In full tracking the second half of V2 is in fact Flow Only: from frame 103 the eroded mask is empty and the tracker skips GrabCut (171 of 273 steps, plan notes). That is a consequence of the loss at frame 16, not its cause.

---

## H5. Sudden acceleration (V3)

### H5(a): **confirmed**
**Evidence.** Before frame 255, the methods behave like in C. Flow Only: lost at frame 60 (C: 40), J falls gradually 0.70 → 0.08 by frame 240 (C: 0.62 → 0.19) (`curves_V3.png`, `curves_C.png`). Flow + GrabCut: J 0.69–0.95 at frames 20–245 (C: 0.62–0.95) *(scores.csv)*. Local J of the 20-frame slow intervals: Flow Only 0.62–0.82, Flow + GrabCut 0.69–0.95 *(scores.csv)*, close to C's means (0.67, 0.81).

### H5(b): **rejected**
**Evidence.** Flow Only is lost at frame **60** (2.00 s), long before the fast part (frame ≥ 255) (`track_loss.md`). Inside the fast part its full-tracking J is already 0.08–0.22.

**Note: the loss at frame 280 is not caused by the acceleration.** Flow + GrabCut does drop inside the fast part of V3 (J 0.95 at frame 240 → 0.41 at frame 290), but this is a problem of **that moment of the video**, not of the speed:
- C, V1 and V3 are all lost at frame **280** (`track_loss.md`), with the same error: a FP band growing behind the person along the tree line (`overlay_grid.png`; full tracking FP 8 400–10 500 px, FN 200–300 px *(scores.csv)*). In all three the drop starts between frames 240 and 260.
- The local J at frame 280 is still 0.69–0.74 in all three (`track_loss.md`), so the FP piled up over several intervals; it is not a sudden local failure.
- Frame 280 is the 15th reference frame in C and V1, and the 20th in V3 (V3 has extra reference frames in the fast part), but in all three it is the same time, **9.33 s**. In V2 the 15th reference frame is frame **224**, also 9.33 s (every 16 frames at 24 fps = every 20 frames at 30 fps). V2 cannot show this effect: Flow + GrabCut is lost there since frame 16 (J 0.00 at frame 224), and its local J at frame 224 (0.33) is the same as its V2 mean (0.33) *(scores.csv)*.
- SAM 2 has no drop at 9.33 s in any video (J 0.87–0.96 *(scores.csv)*).

### H5(c): **partly confirmed**
**Evidence.** Read as written (local J per interval), it is **not** observed: mean local J of the fast intervals is not lower than that of the slow 20-frame intervals (Flow Only 0.79 vs 0.72, Flow + GrabCut 0.80 vs 0.85) *(scores.csv)*. But the fast intervals are only 5–10 frames long, so they collect less drift (plan notes). Comparing intervals of the **same length**, the fast ones lose clearly more *(scores.csv)*:

| Interval length | Method | 1 − local J, slow part | 1 − local J, fast part (mean) |
|---|---|---|---|
| 5 frames | Flow Only | 0.06 (240→245) | 0.19 (5 intervals) |
| 5 frames | Flow + GrabCut | 0.06 | 0.17 |
| 10 frames | Flow Only | 0.16 (245→255) | 0.26 (3 intervals) |
| 10 frames | Flow + GrabCut | 0.09 | 0.24 |

**Why "partly".** The fair (equal-length) comparison agrees, but it has only one slow interval per length.

### H5(d): **could not be tested**
**Evidence.** We only have pixel counts, not where the errors are. Fast part, re-init: Flow Only FP 1 681 > FN 807, Flow + GrabCut FN 1 287 > FP 787 *(scores.csv)*. So both error types appear, but our data cannot say whether FN is at the front and FP behind. The V3 overlay at frame 280 shows FP behind the person, but C and V1 show the same at that frame (see H5(b)).

### H5(e): **confirmed**
**Evidence.** In the re-init experiment, GrabCut's gain over Flow Only almost disappears in the fast part: mean ΔJ **+0.13** in the slow 20-frame intervals vs **+0.02** in the fast intervals; in 3 of 8 fast intervals GrabCut is worse *(scores.csv)*. Over the whole video V3 has a GrabCut gain of +0.08 local J (`summary.md`).

**Why.** As predicted: GrabCut only re-decides a 15 px band around the warped mask, so when the warped mask is already in the wrong place, the band does not contain the right boundary.

---

## H6. SAM 2 is the best in every video and suffers the least

### H6(a): **confirmed**
**Evidence.** Highest mean J and F in all four videos (`summary.md`): J 0.96 / 0.95 / 0.88 / 0.95, F 1.00 / 1.00 / 0.97 / 1.00 (C / V1 / V2 / V3). Never lost (`track_loss.md`).

### H6(b): **partly confirmed**
**Evidence.** Drop of J vs C (`summary.md`):

| Method | C − V1 | C − V2 | C − V3 |
|---|---|---|---|
| Flow Only | 0.092 | 0.219 | 0.107 |
| Flow + GrabCut | 0.004 | 0.681 | −0.021 |
| SAM 2 | 0.010 | 0.081 | 0.011 |

SAM 2's drop is smaller than Flow Only's everywhere and much smaller than Flow + GrabCut's in V2, but in V1 and V3 Flow + GrabCut does not drop at all, so SAM 2 is not smaller there (all these drops are ≤ 0.02, i.e. no real difference).

### H6(c): **confirmed**
**Evidence.** V2 is SAM 2's worst video: J 0.88 vs 0.95–0.96, and especially F2 **0.71** vs 0.97–0.99 (`summary.md`); errors FP 714, FN 494 px vs ≤ 312 / 157 elsewhere (`errors.md`). Per frame, J in V2 stays between 0.84 and 0.92 and never falls below 0.5 (`curves_V2.png`). So the problem is the **boundary** in the dark, not losing the person. (V2 masks are also coarser because of the darkness, plan notes, which lowers F2 too.)

---

## H7. Runtime: accuracy costs time: **confirmed**

**Evidence.** Mean ms/frame, re-init (`runtime.md`): Copy **0.1** < Flow Only **85** < Flow + GrabCut **212** < SAM 2 **819**. GrabCut adds 126 ms/frame on average, more than the flow itself (85). SAM 2 is the slowest although it runs on the GPU (MPS, Apple M5) and the others on the CPU. SAM 2 costs 4.9–5.0× the time of Flow + GrabCut in C, V1, V3 for +0.21–0.24 J (`cost.md`, `cost.png`).

**Notes.** Hardware differs (CPU vs MPS), so the comparison is not perfectly fair. In C alone GrabCut adds less than the flow (170 − 107 = 63 ms vs 107 ms). We use re-init times, because in full tracking the mask size changes the time (V2: 150 ms full vs 346 ms re-init, plan notes).

---

## H8. Per-frame measurements explain the J drops: **partly confirmed**

We use the **per-video** Spearman rows of `correlation.md` (local J vs the measurement, n = 17–22 per video). The pooled rows mostly separate V2 from the other videos (brightness ≈ 30 vs ≈ 130), so they are not used. "Weak" means |ρ| < 0.3.

| Predicted link | Flow Only | Flow + GrabCut | SAM 2 | Result |
|---|---|---|---|---|
| low brightness → low J, in V2 | ρ 0.15 (weak) | ρ **0.45** | ρ 0.43 | only Flow + GrabCut |
| high flow magnitude → low J, in V3 | ρ −0.06 (weak) | ρ −0.33 | ρ −0.19 (weak) | cannot be judged (see below) |
| low colour distance → low J, in V1 | ρ 0.12 (weak) | ρ −0.06 (weak) | ρ 0.37 | not observed |
| low colour distance → low J, in V2 | ρ −0.07 (weak) | ρ **0.54** | ρ 0.28 (weak) | only Flow + GrabCut |
| links weaker for SAM 2 | | | | **not observed** |
| *not predicted:* high person speed → low J (C · V1 · V2 · V3) | ρ **−0.75 · −0.85 · −0.82** · −0.21 | ρ **−0.80 · −0.50** · −0.01 · −0.35 | ρ −0.17 · −0.25 · −0.37 · −0.19 | strongest link for our two methods |

**Evidence and why.**
- The only clear support is **Flow + GrabCut in V2**: frames that are darker and have less person–background contrast give lower local J. This fits GrabCut being a colour method (H4).
- **V3, flow magnitude:** the fast frames (flow 8–10 px/frame) have short re-init intervals (5 frames) and so artificially high local J. The weak correlation therefore does not show that speed has no effect; our measurement cannot answer this (plan notes, and H5(c)).
- **V1, colour:** the colour distance changes very little within V1, so there is little to correlate.
- **SAM 2:** its correlations are not weaker (e.g. V1 colour 0.37, V2 brightness 0.43). But SAM 2's local J only varies between ~0.83 and 0.97, and a rank correlation ignores how small these changes are; in absolute terms the measurements hardly affect SAM 2 (H6).
- **Not predicted, person speed:** for our two methods (Flow Only, Flow + GrabCut) the strongest per-video link is with the person speed (last row): within a video, faster motion gives lower local J. This must be read with care, because we annotated every 20 (V2: 16) frames, so neighbouring intervals have almost the same motion. The speed values fall into two groups: walking (about 3–6 px/frame) and **standing almost still** (below 2 px/frame, 3–5 intervals per video, around 5–8 s, `measurements.csv`). Local J is higher in the standing intervals in 7 of 8 method × video cases (e.g. Flow Only in C: 0.83 standing vs 0.62 walking *(scores.csv)*). So the strong ρ mostly says "when the person stands, there is little to track and little drift", and the 17–22 points per video are not independent samples. In V3 this link is weaker, because of the short fast-part intervals (see above).

---

## Summary: predicted vs observed

| | C | V1 (camouflage) | V2 (low light) | V3 (acceleration) |
|---|---|---|---|---|
| **Copy** | predicted: lost at once (FN) · **observed: lost at once, FP ≈ FN** | lost at once · **lost at once** | lost at once · **lost at once** (J 0.62 when the person walks back, frame 272) | lost at once · **lost at once** |
| **Flow Only** | slow drift, FN · **gradual drift but lost at frame 40, FP (81 %)** | ≈ like C · **same local J, more FP over the video** | fastest drift, lowest J · **lost at frame 16, lowest J (0.08); flow sees 37 % of the motion** | sudden loss in fast part · **lost at frame 60, before the fast part** |
| **Flow + GrabCut** | best classical, better F · **best classical (0.72), gain bigger in F / F2** | slightly worse than C, FP · **no change (0.71), V1 too easy** | no gain over Flow Only, FP + FN · **no gain (0.04), FP + FN, lost at frame 16** | cannot fix the lag · **GrabCut gain gone in fast part; drop at frame 280 as in C** |
| **SAM 2** | best · **best (0.96)** | best, ~no drop · **best (0.95)** | best, small drop · **best (0.88), F2 only 0.71** | best, ~no drop · **best (0.95)** |

| Hypothesis | Verdict |
|---|---|
| H1 Copy lost at the first or second reference frame | confirmed |
| H2(a) Flow Only above J 0.5 most of C, gradual drift | rejected (drift is gradual, but lost at frame 40) |
| H2(b) Flow Only errors mostly FN | rejected (mostly FP) |
| H2(c) GrabCut gain in C, bigger in F than J | confirmed |
| H3(a) camouflage hurts GrabCut more, through FP | could not be tested (V1 too easy) |
| H3(b) Flow + GrabCut drop C → V1 ≤ 0.05 | confirmed |
| H3(c) Flow Only in V1 ≈ C | partly confirmed (local J yes, full tracking more FP) |
| H4(a) lowest J in V2 for both classical methods | confirmed |
| H4(b) Flow Only drifts faster in V2 | confirmed |
| H4(c) GrabCut does not help in V2, FP + FN | confirmed |
| H5(a) before the acceleration like C | confirmed |
| H5(b) Flow Only lost inside the fast part | rejected (lost at frame 60) |
| H5(c) lower local J in fast intervals | partly confirmed (only with equal-length intervals) |
| H5(d) FN at the front, FP behind | could not be tested |
| H5(e) GrabCut cannot fix the lag | confirmed |
| H6(a) SAM 2 best J and F everywhere | confirmed |
| H6(b) SAM 2 drops least | partly confirmed |
| H6(c) SAM 2's problem is V2 | confirmed |
| H7 runtime Copy < Flow < Flow + GrabCut < SAM 2 | confirmed |
| H8 measurements explain the J drops | partly confirmed (only Flow + GrabCut in V2) |
