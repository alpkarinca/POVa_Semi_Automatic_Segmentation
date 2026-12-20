# POVa Roadmap

## Phase 1: Core Algorithm Setup and Calibration (DAVIS)

To avoid overfitting to your own test videos and to make a fair comparison, you will fix and lock the parameters on an external dataset.

- **Environment and Dependency Setup:** Completing the installation of OpenCV, NumPy, Matplotlib and PyTorch (for the SAM 2 Hiera-B+ model) in a Python environment.
- **Frame-Pair Tracker Architecture (Alp):**
  - **Optical Flow Warping:** Computing the dense motion vectors between frames $t$ and $t+1$ with the Farnebäck algorithm and carrying the mask in frame $t$ over to $t+1$.
  - **Trimap Construction:** Creating a three-region band around the warped mask with morphological operations (erosion and dilation): sure person (sure foreground), uncertain boundary band (uncertain) and sure background.
  - **GrabCut and ROI:** Defining a Region of Interest (ROI) around the person to reduce the computational load, with GrabCut performing boundary refinement only on the uncertain band of the trimap.
  - **Failure Handling (Edge Cases):** Writing crash-preventing checks for situations such as the mask disappearing completely during tracking (an empty mask being returned) or extending beyond the ROI boundaries.
- **Parameter Calibration:** Running the prepared tracker on a few sample videos from the DAVIS dataset to determine the Farnebäck window/pyramid settings, the trimap band thickness and the number of GrabCut iterations. After this stage the parameters will be locked and will strictly not be changed on your own videos.

## Phase 2: Data Collection, Ground Truth and Fixing the Hypotheses

A controlled dataset will be created so that the assumptions broken by the algorithm can be tested in isolation, and the scientific expectations will be recorded before the experiments begin.

- **Video Recording (Giulia):**
  - **Fixed Conditions:** The same person, the same place, a fixed camera angle/tripod and a duration of 12–15 seconds will be kept in all recordings.
  - **4 Test Scenarios:**
    1. **C (Control):** Daylight, clothing that contrasts with the background, walking at a constant speed.
    2. **V1 (Camouflage):** Clothing in the same colour/tone as the background (breaks GrabCut's colour separation assumption).
    3. **V2 (Low Light):** Low lighting and high sensor noise (breaks optical flow's brightness constancy assumption).
    4. **V3 (Sudden Acceleration):** Sudden running/acceleration after a slow start (breaks optical flow's small displacement assumption and adds motion blur).
- **Frame Extraction and Annotation Protocol (Giulia & Alp):**
  - Splitting the videos into frames and uploading them to the CVAT platform.
  - **AI Tools Off:** All reference masks will be created by manual polygon drawing in CVAT with the AI-assisted tools switched off.
  - **Adaptive Sampling:** One in every 15–20 frames will be annotated during normal motion, and one in every 5–10 frames during the sudden acceleration moments in the V3 video, in order to capture the loss of motion precisely.
  - **Inter-Annotator Check:** To verify annotation consistency, selected common frames will be annotated by both Alp and Giulia, and the IoU agreement between them will be checked.
- **Writing and Fixing the Hypotheses:** Before the experiments are run (before moving on to Phase 3), hypotheses on how the methods will behave under each test condition and which error types will dominate will be written down and locked (e.g. "In the camouflage condition, Flow + GrabCut gets a lower $\mathcal{J}$ score than Flow Only because it produces False Positives").

## Phase 3: Running the Experiments

All methods will be started from the same manual reference mask in the first frame of the videos and run recursively until the end of the video.

| Method | Role and Purpose |
|---|---|
| 1. Copy Previous Mask | Lower bound. Measures how well copying the previous mask performs without motion tracking. |
| 2. Flow Only | Measures the standalone performance of carrying the mask (warping) with Farnebäck optical flow only. |
| 3. Flow + GrabCut (Our Method) | Tests whether the GrabCut edge correction added on top of flow improves performance (or where it breaks it). |
| 4. SAM 2 (Hiera-B+) | Strong learned reference. Shows the reference performance, under the same conditions, of a modern deep learning model that uses multi-frame memory. |

- **Runtime Measurement (Alp):** Recording the average processing time per frame (ms/frame) for each method.

## Phase 4: Evaluation and In-Depth Analysis

The resulting prediction masks will be compared with the ground truth frames to answer three main questions:

- **Metric Computation (Giulia):**
  - $\mathcal{J}$ (IoU): Overall body overlap success.
  - $\mathcal{F}$ (Boundary Accuracy): Measures the sharpness of the outer boundary line and the boundary quality. The real effect of the GrabCut step on boundary quality is evaluated through the difference in $\mathcal{F}$ and $\mathcal{J}$ scores between Flow Only and Flow + GrabCut.
  - $\mathcal{J}$&$\mathcal{F}$: Balanced average of overall region and boundary quality.
- **1. How Much?** Producing the tables of mean $\mathcal{J}$, $\mathcal{F}$ and $\mathcal{J}$&$\mathcal{F}$ for each method and each video condition (C, V1, V2, V3), and plotting the per-frame $\mathcal{J}$ curves over time.
- **2. When Does It Break? (When - Comparison of Full Tracking and Re-initialisation):**
  - To distinguish whether the tracking drifts slowly over time (gradual drift) or breaks suddenly at a particular moment (sudden loss), two experiment outputs are compared:
    1. **Full Tracking from Start to End:** Starting the methods only from the first frame and running them without interruption; marking the first reference frame at which the score falls below the $\mathcal{J} < 0.5$ threshold during full tracking as the "moment of track loss".
    2. **Re-initialisation Experiment:** Observing local tracking success by restarting the methods from scratch at each reference (ground truth) frame.
- **3. Why Does It Fail? (Why - Error, Correlation and Reference Comparison):**
  - **Error Decomposition:** Comparing Flow Only with Flow + GrabCut to examine whether the errors come from spilling into the background (False Positives - e.g. GrabCut swallowing the background under camouflage) or from losing the person (False Negatives - e.g. limbs being left out during sudden acceleration).
  - **Relation to Physical Measurements:** Matching the colour similarity, mean brightness and optical flow magnitude values measured per frame with the drops in the $\mathcal{J}$ score.
  - **SAM 2 Comparison and Cost Trade-off:** Examining how much SAM 2, the modern learned reference, is affected by the same conditions in which frame-pair methods struggle because of their pixel-based assumptions, and comparing the resulting accuracy difference with the runtime cost per frame.

## Phase 5: Reporting and Presentation Deliverables

- **Hypothesis Evaluation:** Discussing whether the hypotheses written and fixed before the experiments at the end of Phase 2 are confirmed by the experimental findings obtained in Phase 4.
- **Visualisation and Outputs (Alp & Giulia):** Side-by-side visual analyses of failed frames (overlay masks), performance curves, the final report and the poster design.
