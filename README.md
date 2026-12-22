# Semi-automatic video segmentation of a walking person: where do classical trackers break?

**POVa (Computer Vision), FIT BUT, 2026/27** · Alp Karınca, Giulia Orrù

We give a tracker the mask of a person in the first frame of a video and let it follow the person through the rest of the video. We compare three classical methods that we wrote ourselves (**Copy Previous Mask**, **Flow Only** with Farnebäck optical flow, **Flow + GrabCut**) with **SAM 2**, a large pretrained model. We recorded four videos of the same walk: a control video and three videos that each break one assumption of the classical methods: camouflage, low light and sudden acceleration. Before running anything we wrote down what we expected ([docs/hypotheses.md](docs/hypotheses.md)), and afterwards we checked every prediction against the results ([docs/hypothesis_results.md](docs/hypothesis_results.md)).

- Git repository: https://github.com/alpkarinca/POVa_Semi_Automatic_Segmentation
- Project proposal: [docs/Project Proposal - 18.11.26.pdf](docs/Project%20Proposal%20-%2018.11.26.pdf)
- Report: [docs/report/report.pdf](docs/report/report.pdf) · Poster: [poster_draft_3/poster.pdf](poster_draft_3/poster.pdf)

**A short note from us.** We are bachelor's students, and POVa is a master's course; this is our first computer vision course. So for every step we tried to understand *why* it works before we used it: why backward flow and `remap` instead of pushing pixels forward, what the trimap of GrabCut really changes, why the official boundary F was not strict enough for our small person (so we added F2). If a decision below looks careful or slow, that is the reason. Where our data turned out weaker than planned (for example the camouflage), we say so in the results instead of hiding it.

---

## Results in short

Mean J in full tracking over the reference frames (strict boundary F2 in brackets), from [results/tables/summary.md](results/tables/summary.md):

| Method | C (control) | V1 (camouflage) | V2 (low light) | V3 (acceleration) |
|---|---|---|---|---|
| Copy | 0.00 (0.01) | 0.02 (0.01) | 0.04 (0.03) | 0.00 (0.00) |
| Flow Only | 0.29 (0.18) | 0.20 (0.15) | 0.08 (0.08) | 0.19 (0.11) |
| Flow + GrabCut | 0.72 (0.72) | 0.71 (0.69) | 0.04 (0.02) | 0.74 (0.74) |
| SAM 2 | 0.96 (0.99) | 0.95 (0.98) | 0.88 (0.71) | 0.95 (0.97) |

In one sentence each: Copy loses the person at once; Flow Only drifts because its mask grows into the background; GrabCut stops most of that growth but fails completely in the dark; SAM 2 never loses the person but needs about 5× the time of Flow + GrabCut (on a GPU, while ours run on the CPU). All verdicts are in [docs/hypothesis_results.md](docs/hypothesis_results.md).

---

## Installation

We used macOS (Apple M5) with Python 3.14. Everything runs from the **repository root**.

1. **Python packages** for the classical methods, evaluation and figures:
   ```bash
   pip install opencv-python numpy matplotlib pillow
   ```
2. **ffmpeg** (only to extract frames from the videos): `brew install ffmpeg`.
3. **SAM 2** (only to re-run SAM 2): first install [PyTorch](https://pytorch.org/get-started/locally/), then
   ```bash
   bash code/install_sam2.sh
   ```
   This clones SAM 2 to `~/sam2` (outside this repository; change it with `SAM2_DIR=...`), installs it without CUDA, downloads the `sam2.1_hiera_base_plus.pt` checkpoint and checks that Apple MPS works (on a machine without MPS this last check fails, but SAM 2 is installed). `run_sam2.py` uses MPS when it is available and the CPU otherwise, which is much slower.

---

## Example data

To keep the submitted zip small, it contains only an example of our data. **All data is in the [Git repository](https://github.com/alpkarinca/POVa_Semi_Automatic_Segmentation).**

| Folder | In the zip | In the repository |
|---|---|---|
| `masks/<video>/` | ✅ all | Our 78 reference masks, drawn by hand in CVAT (every 20 frames; V2 every 16 because it is 24 fps; V3 more often in the fast part). Black = background, any colour = person |
| `frames/V2/` | ✅ example video | The 274 frames of V2 (low light), ready to use without ffmpeg |
| `results/tables/`, `results/*.csv` | ✅ | Result tables and per-frame measurements, so our numbers can be checked without re-running anything |
| `frames/C`, `V1`, `V3` | ❌ | Frames of the other three videos |
| `videos/` | ❌ | The four original recordings `C.MOV`, `V1.MOV`, `V2.MOV`, `V3.MOV` |
| `results/<method>/` | ❌ | All predicted masks, scores and runtimes |
| `figures/` | ❌ | All figures (they are also in the report and poster PDFs) |

**Quick example with the zip** (V2 only, under a minute on a CPU):
```bash
python code/evaluate.py --self-test                      # metric tests on our 78 masks
python code/run_tracking.py flow_grabcut --videos V2     # -> results/flow_grabcut/
python code/evaluate.py results/flow_grabcut             # J, F, F2 for V2 (compare with results/tables/)
```

With the repository, the frames of every video can be made again from the videos:
```bash
bash code/extract_frames.sh        # all four videos; or e.g. "bash code/extract_frames.sh V2"
```
This cuts away the first 3 s (before the walk starts) and the last 3 s of each video and writes 854×480 JPGs to `frames/<video>/00000.jpg …` (C 344, V1 374, V2 274, V3 317 frames).

---

## How to run everything, in order

Every script is started from the repository root. Steps 2–5 only read what the step before them wrote.

```bash
# 1. Frames
bash code/extract_frames.sh

# 2. Tracking: full tracking + re-initialisation at every reference frame, with timing
python code/run_tracking.py copy
python code/run_tracking.py flow
python code/run_tracking.py flow_grabcut
python code/run_sam2.py                       # needs SAM 2; about 40 min on Apple MPS

# 3. Evaluation (J, F, F2, FP, FN on the reference frames) -> results/<method>/scores.csv
python code/evaluate.py results/copy
python code/evaluate.py results/flow
python code/evaluate.py results/flow_grabcut
python code/evaluate.py results/sam2

# 4. Per-frame measurements -> results/measurements.csv, results/flow_magnitude.csv
python code/measurements.py
python code/flow_magnitude.py

# 5. Tables and figures -> results/tables/, figures/
python code/make_tables.py
python code/plot_curves.py
python code/correlation.py
python code/overlays.py
```

**Calibration (optional, already done).** The parameters of the classical tracker were chosen once on five DAVIS 2017 sequences and then **locked** in [code/config.json](code/config.json) (Farnebäck `winsize` 9, `levels` 3; GrabCut band 15 px, 3 iterations). We never tuned them on our own videos, because then the test would not be fair. To repeat the calibration:
```bash
bash code/download_davis.sh                   # downloads DAVIS 2017 480p to data/DAVIS/ (not in git)
python code/calibrate.py                      # -> results/calibration.csv
```

**Checks.** `python code/evaluate.py --self-test` tests the metrics on our masks (each mask against itself gives J = F = 1). `python code/check_tracker.py` writes a few visual checks of the tracker to `results/check_tracker/`.

---

## Folder structure

```
code/               all scripts (see the table below) and config.json (locked tracker parameters)
videos/             the four original recordings
frames/             extracted frames (made by extract_frames.sh)
masks/              our 78 hand-drawn reference masks
results/<method>/   predicted masks (full/, reinit/), scores.csv, runtime.csv
results/tables/     result tables (CSV + Markdown)
figures/            all figures of the report and poster
docs/               proposal, hypotheses, hypothesis results, report/ (LaTeX)
poster_draft_3/     poster (poster.pdf) and its source (poster.html, make_assets.py, assets/)
data/               DAVIS, only for calibration (downloaded, not in git)
```

| Script | What it does | Written by |
|---|---|---|
| `tracker.py` | The three classical methods: one step from frame t to t+1 | Giulia |
| `run_tracking.py` | Runs a classical method on our videos (full + re-init, timing) | Giulia |
| `calibrate.py`, `download_davis.sh` | Parameter search on DAVIS | Giulia |
| `run_sam2.py`, `install_sam2.sh` | SAM 2 install and runs | Alp |
| `evaluate.py` | J, F (official DAVIS boundary measure), F2, FP, FN | Alp |
| `measurements.py` | Brightness, person–background colour distance, person speed | Alp |
| `flow_magnitude.py` | Optical-flow magnitude on the person and the background | Giulia |
| `make_tables.py`, `plot_curves.py` | Result tables, J / F2 curves, FP–FN and cost figures | Alp |
| `correlation.py`, `overlays.py` | Spearman correlations (H8), overlay figures | Giulia |
| `extract_frames.sh` | Frames from the videos | Alp |
| `make_zip.sh` | Submission zip from the last commit (see Example data) | Alp |

---

## Words we use

- **Full tracking:** start from the reference mask of frame 0 and follow the person to the end of the video, each output being the next input.
- **Re-initialisation (local J):** restart from the reference mask at every annotated frame and track only to the next one. This shows how hard each part of the video is by itself, without the errors carried from earlier.
- **Track loss:** the first reference frame in full tracking with J < 0.5.
- **F2:** the DAVIS boundary F with a strict 2 px tolerance instead of ~8 px; our person is only ~50 px wide, so the official F is almost 1 for every good mask.
