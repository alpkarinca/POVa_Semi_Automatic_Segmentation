# Hypotheses (written before running any experiment)

**Team:** Alp Karınca, Giulia Orrù · **Written:** 21 December 2026, before any tracker or SAM 2 run.

We are writing these down before we run anything, as planned in our proposal and in Phase 2 of our roadmap. When we have the results, we will check each hypothesis against them, and we will not change this file afterwards. The git commit that adds this file is our timestamp.

This is our first computer vision course, so we tried to base each hypothesis on what we learned about how the methods work, and not on guesses. For each hypothesis we say *why* we expect it and *how* we will decide if it was right, so that a result can actually prove us wrong.

---

## 0. What we already know about our data

We measured a few things before writing the hypotheses. We used only the extracted frames and our manual reference masks, not the output of any method. We think it would be unfair to ignore these numbers, because some of our videos did not turn out exactly as we planned.

| Video | Speed of the person (px/frame, median / max) | Person–surroundings colour distance (Lab) | Mean brightness (0–255) |
|---|---|---|---|
| C (control) | 4.0 / 4.6 | 98 | 131 |
| V1 (camouflage) | 4.0 / 4.7 | 89 | 130 |
| V2 (low light) | 5.0 / 6.2 | 24 | 31 |
| V3 (acceleration) | 3.5 / **9.3** | 100 | 128 |

*Speed* is how far the centre of the reference mask moves between annotated frames, at 854×480. *Colour distance* compares the mean Lab colour of the person with the mean colour of a 15-pixel ring around them.

What we take from this:
- **V1:** The camouflage is weaker than we wanted. The sweater is dark green and the grass is dry yellow-brown, and the trousers are black as in C. The colour distance only goes from 98 to 89.
- **V2:** This is clearly the hardest video for colour. The distance falls to 24, because the dark clothes blend into the dark ground. So V2 is not only a "low light" test for optical flow; it is also a low-contrast test for GrabCut. V2 was also recorded at 24 fps instead of 30, so the person moves more between two frames.
- **V3:** The acceleration is real but moderate. The person goes from about 3 px/frame to about 9 px/frame, roughly three times faster, from frame ~255 to the end.
- **All videos:** The camera is not perfectly fixed. The background drifts by about 10–30 px over a video, slowly.

---

## H1. Copy Previous Mask is a very low lower bound

**Hypothesis.** In full tracking, Copy Previous Mask reaches J < 0.5 at the **first or second reference frame** (frame 20 or 40) in every video. It stays near zero afterwards, except when the person happens to walk back through the starting position.

**Why.** Copying the mask is the same as assuming the person does not move. Our person moves about 4 px per frame, so after 20 frames they are about 80 px away, while the body (without the stride) is only about 40–60 px wide. The old mask will barely overlap the person.

**Check.** We look at the first reference frame with J < 0.5 for Copy, in all four videos.

---

## H2. In the control video, Flow Only drifts slowly, and GrabCut helps mostly on the boundary

**Hypothesis.**
- (a) In C, Flow Only does **not** lose the person completely: its J stays above 0.5 for most of the video. But J goes down slowly and steadily over time (gradual drift, not a sudden drop).
- (b) The main error of Flow Only is **false negatives**: the mask shrinks and loses thin parts like the feet, hands and the back leg.
- (c) In C, Flow + GrabCut has a higher J than Flow Only, and the gain is **bigger in F (boundary) than in J**.

**Why.**
- In C, all assumptions of optical flow hold quite well: good light, small motion (4 px/frame), textured clothes. So the flow should be mostly correct.
- Small errors still add up, because every output becomes the next input. Pixels near the boundary and on thin, fast-moving limbs are where the flow is least reliable: the aperture problem, and the legs move faster than the body. When we warp the mask, these pixels fall off, so we expect the mask to shrink rather than grow.
- GrabCut only changes the uncertain band of the trimap around the boundary, and in C the person (black) and the grass (yellow) have very different colours. So it should be able to put the boundary back on the real edge. That is exactly what F measures.

**Check.**
- J-over-time curves of Flow Only in C.
- FP and FN pixel counts of Flow Only.
- J and F of both methods in C (mean, and the difference between them).

---

## H3. Camouflage (V1): GrabCut is hurt more than flow, through false positives, but only a little

**Hypothesis.**
- (a) This is the hypothesis from our proposal: in V1, the **drop in J compared with C is larger for Flow + GrabCut than for Flow Only**, and the extra error of Flow + GrabCut is mostly **false positives**, meaning background pixels added to the person.
- (b) Because our camouflage turned out weak (colour distance 89 vs 98), we expect the effect to be **small**: the J of Flow + GrabCut in V1 will be at most about 0.05 lower than in C.
- (c) Flow Only should behave about the same in V1 as in C, because the flow does not care about the colour of the clothes as long as there is texture.

**Why.** GrabCut models the person and the background with two colour models (GMMs) and cuts where the colours change. When the colours are closer, the models overlap more, and the graph cut may take background pixels that "look like the person" into the mask. That would be FP. Optical flow uses brightness patterns, not the meaning of colours, so it should not change much.

**Check.**
- ΔJ = J(C) − J(V1) for both methods.
- FP and FN counts of Flow + GrabCut in V1 vs C.

If ΔJ is close to zero for both methods, we will say that our V1 was too easy to test this hypothesis. We will not say the hypothesis is confirmed or rejected.

---

## H4. Low light (V2): the hardest video for both classical methods

**Hypothesis.**
- (a) Both Flow Only and Flow + GrabCut have their **lowest mean J of all four videos** in V2.
- (b) Flow Only drifts **faster** in V2 than in C: its J-over-time curve is steeper, and its track-loss frame comes earlier.
- (c) In V2, adding GrabCut **does not help, or makes things worse**: J of Flow + GrabCut is ≤ J of Flow Only. The errors go in both directions: FP into dark ground and shadows, FN where dark clothes look like background.

**Why.**
- *Flow:* Farnebäck assumes brightness constancy and needs good image gradients. In the dark, the gradients are weak and the sensor noise is high, so the polynomial fit of the local neighbourhood becomes noisy. In addition, at 24 fps the person moves ~5 px/frame instead of ~4.
- *GrabCut:* The person–background colour distance is only 24. With so little contrast, we think it will not be able to separate the person from the ground.

**Check.**
- Mean J per video and method.
- Track-loss frame and J curves of Flow Only in V2 vs C.
- J, FP and FN of the two flow methods in V2.

---

## H5. Sudden acceleration (V3): a sudden loss, not a slow drift

**Hypothesis.**
- (a) Before the acceleration (frames 0–245), Flow Only and Flow + GrabCut behave like in C.
- (b) During the fast part (frames ~255–316), their J **drops suddenly**. In full tracking, the first reference frame with J < 0.5 will be **inside this interval** for Flow Only.
- (c) In the re-initialisation experiment, local J is clearly lower in the fast intervals (for example 270→275 or 290→300) than in the slow ones. This would show that the problem is the motion itself and not errors carried from earlier frames.
- (d) The errors in the fast part are **FN at the front** of the person (the mask lags behind) and **FP behind** them. The legs and arms are lost first.
- (e) Flow + GrabCut **cannot fix** this. GrabCut only refines a band around the warped mask, so if the warped mask is already in the wrong place, the real person is partly outside the band.

**Why.**
- Farnebäck assumes small displacements. The image pyramid helps (coarse-to-fine), so we do not expect total failure at 9 px/frame. But the legs move faster than the body centre, and the frames become blurry, so the flow will underestimate the motion.
- This is a different failure from V2: it should happen at a specific moment, when the speed changes.

**Check.**
- Track-loss frame of Flow Only in V3.
- Local J from re-init, fast intervals vs slow ones.
- FP/FN in the fast part.
- Correlation between flow magnitude and J drop per frame.

---

## H6. SAM 2 is the best in every video, and suffers the least from our conditions

**Hypothesis.**
- (a) SAM 2 (Hiera-B+) has the **highest mean J and F in all four videos**.
- (b) Its J drop from C to V1, V2 and V3 is **smaller** than for the two flow methods.
- (c) If SAM 2 has any problem, it will be in **V2**, because it learned mostly from well-lit images, and V2 is far from that.

**Why.**
- SAM 2 does not depend on any single assumption that our videos attack. It does not need brightness constancy or small motion, and it does not use only colour.
- It also keeps a memory of many past frames. So when one frame is hard, it can still find the person again, while a frame-pair method like ours loses them forever.

**Check.** Same tables as above, per video. We also look at the per-frame J of SAM 2 in V2.

---

## H7. Runtime: accuracy costs time

**Hypothesis.** The order of time per frame is: Copy < Flow Only < Flow + GrabCut < SAM 2.
- Copy is almost free.
- GrabCut adds clearly more time than the flow itself.
- SAM 2 is the slowest, even though it may run with GPU acceleration (MPS or CUDA), while the other methods run on the CPU.

**Why.**
- Farnebäck at 480p is a fixed amount of work per pixel.
- GrabCut fits colour models and solves a graph cut several times, although the ROI keeps the graph small.
- SAM 2 runs a large transformer network on every frame.

**Check.** Mean ms/frame per method. We will say in the report that the hardware is different (CPU vs MPS), so the comparison is not perfectly fair.

---

## H8. The per-frame measurements explain the J drops

**Hypothesis.** For the two flow methods, the frames where J goes down are linked to:
- **low brightness** in V2,
- **high flow magnitude** in V3,
- **high person–background colour similarity** in V1 and V2.

For SAM 2, these links are weaker.

**Check.** Correlation, or simple scatter plots, between the per-frame measurements and J for each method.

---

## Summary table of our predictions

| | C | V1 (camouflage) | V2 (low light) | V3 (acceleration) |
|---|---|---|---|---|
| **Copy** | lost at once (FN) | lost at once | lost at once | lost at once |
| **Flow Only** | slow drift, FN | ≈ like C | fastest drift, lowest J | sudden loss in fast part |
| **Flow + GrabCut** | best classical, better F | slightly worse than C, FP | no gain over Flow Only, FP + FN | cannot fix the lag |
| **SAM 2** | best | best, ~no drop | best, small drop | best, ~no drop |
