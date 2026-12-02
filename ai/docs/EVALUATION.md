# Evaluation — measured results only

All numbers here come from `tools/run_all_evaluations.sh`. The raw JSON files are in [`results/`](results/), and the tables are generated from them by `tools/results_tables.py`, not typed by hand. Measurements we could **not** make are listed as such in § 8.

## 1. Data and protocol

- **Recordings.** Zenodo record [18628777](https://zenodo.org/records/18628777) (CC-BY-4.0), test split, full resolution resized to 960×540. Nine complete prints from fixed side cameras, one print per camera folder, about 50 minutes and one frame every ~1.4 s each, **20 141 frames, 7.6 h**: 3 normal prints, 3 prints that turn into spaghetti (the dataset's "extrusion error"), and 3 prints with a layer shift.
- **Ground truth.** The dataset labels only whole prints. We marked the frame where the defect first becomes visible (`onset`: first loose strand or step) and where it becomes unmistakable (`obvious`), using contact sheets: [`datasets/labels/sessions.json`](../datasets/labels/sessions.json).
- **Replay.** Each print is replayed through the production `Analyzer`: frame validation, the decision engine, and the same thresholds as the live service. One frame is analysed every *N* seconds of recording time. Network outputs are cached once per frame (`tools/score_sessions.py`, results identical to a live run; see the script header).
- **Normal printing time** = the normal prints plus every failure print before its onset = **5.38 h**.
- **False alarm** = a failure incident opened during normal printing time. **Detection** = an incident opens or escalates at or after the onset. **Latency** is measured from the *first visible strand*, the strict choice, and also from the *obvious* point.
- **No tuning on this data.** All decision parameters were fixed beforehand: Obico's published thresholds, our window lengths. § 4 shows how the results move when they change, for transparency, not to pick values.

## 2. Main result (default settings, one analysis every 3 s)

| | Result |
| :--- | :--- |
| Spaghetti prints detected | **3 / 3** |
| False alarms in 5.38 h of normal printing | **0** (0.0 per printing hour) |
| Session precision / recall / F1 | 1.0 / 1.0 / 1.0 (3 positive and 6 negative sessions, a very small sample) |
| Warning latency after the first visible strand | 64 s, 114 s, 179 s |
| Warning latency after the defect becomes obvious | −6 s (before), 21 s, 87 s |
| Critical level (= pause under `auto`) after the first strand | 96 s, 147 s, 216 s |
| Layer-shift prints alerted | 0 / 3: **not detected** |

### Per session (3 s interval)

| Session | Kind | Length, min | Onset, min | Frames analysed | False alarms | Detected | Latency, s | Critical, s | Max score before onset | Max score after onset |
| :--- | :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: |
| no_error_camera1 | normal | 48.9 | — | 979 | 0 | no | — | — | 0.23 | — |
| no_error_camera2 | normal | 48.8 | — | 977 | 0 | no | — | — | 0.00 | — |
| no_error_camera3 | normal | 49.0 | — | 981 | 0 | no | — | — | 0.00 | — |
| extrusion_error_camera1 | spaghetti | 54.9 | 29.61 | 1098 | 0 | yes | 63.8 | 95.8 | 0.03 | 4.50 |
| extrusion_error_camera2 | spaghetti | 55.0 | 28.56 | 1101 | 0 | yes | 114.3 | 147.1 | 0.00 | 4.99 |
| extrusion_error_camera3 | spaghetti | 55.0 | 28.92 | 1100 | 0 | yes | 179.2 | 216.2 | 0.00 | 2.74 |
| layershift_error_camera1 | layer_shift | 51.1 | 29.67 | 1023 | 0 | no | — | — | 0.08 | 0.30 |
| layershift_error_camera2 | layer_shift | 51.1 | 29.57 | 1023 | 0 | no | — | — | 0.00 | 0.00 |
| layershift_error_camera3 | layer_shift | 51.0 | 29.66 | 1020 | 0 | no | — | — | 0.00 | 0.00 |

The decision score of the closest normal print (camera 1, a busy background) peaked at 0.23, against a warning level of 0.38. Spaghetti drove it to 2.7–5.0. The margin on this data is large, but it comes from one printer and one filament (§ 8).

## 3. Is low-frequency inference enough? — inference interval sweep

The same prints analysed every 1.4 s (every recorded frame) up to every 24 s:

#### Our engine (time-normalised)

| Interval, s | Detected | Latency from first strand, s | from 'obvious', s | Critical (pause) latency, s | False alarms | FA / print hour |
| ---: | :---: | :--- | :--- | :--- | ---: | ---: |
| 1.4 | 3/3 | 68, 114, 184 | -1, 21, 91 | 97, 143, 219 | 0 | 0.0 |
| 3.0 | 3/3 | 64, 114, 179 | -6, 21, 87 | 96, 147, 216 | 0 | 0.0 |
| 6.0 | 3/3 | 60, 111, 174 | -10, 19, 81 | 96, 147, 209 | 0 | 0.0 |
| 12.0 | 3/3 | 60, 111, 174 | -10, 19, 81 | 96, 147, 209 | 0 | 0.0 |
| 24.0 | 3/3 | 72, 134, 209 | 3, 41, 117 | 96, 158, 209 | 0 | 0.0 |

#### Obico's original frame-count scheme (baseline, same detections)

| Interval, s | Detected | Latency from first strand, s | from 'obvious', s | Critical (pause) latency, s | False alarms | FA / print hour |
| ---: | :---: | :--- | :--- | :--- | ---: | ---: |
| 1.4 | 3/3 | 18, 89, 95 | -51, -4, 3 | 56, 97, 168 | 0 | 0.0 |
| 3.0 | 3/3 | 42, 93, 101 | -28, 0, 8 | 60, 111, 174 | 0 | 0.0 |
| 6.0 | 3/3 | 54, 99, 168 | -15, 6, 75 | 85, 128, 192 | 0 | 0.0 |
| 12.0 | 3/3 | 72, 123, 186 | 3, 30, 94 | 96, 158, 233 | 0 | 0.0 |
| 24.0 | 3/3 | 96, 158, 209 | 26, 66, 117 | 144, 207, 282 | 0 | 0.0 |

**Findings.**
1. **Yes, low-frequency inference is enough for these failures.** With our engine, analysing every 12 s detects exactly as fast as analysing every recorded frame (1.4 s), at about one ninth of the compute (§ 6). Only at 24 s does the latency grow, by 12–35 s. Spaghetti develops over minutes, so per-frame analysis of the moving head adds nothing.
2. **Time normalisation does what it was designed to do.** Our latency stays roughly constant across a 17× change in frame rate. Obico's frame-count smoothing gets 5× slower on the first print (18 s → 96 s) as the interval grows, because 12 frames is a different length of time at each rate.
3. **The cost: at short intervals our default is slower than Obico's.** At 3 s Obico warns 21–78 s earlier, because its 12-frame window lasts about 34 s at that rate, against our 60 s time constant. With τ = 30 s (§ 4) we come within 6–67 s of it, still with no false alarms here. We keep 60 s as the default because this dataset contains only one printer and cannot show whether the shorter window stays quiet on noisier scenes. That decision should be revisited with recordings from our own printer.
4. A single analysis takes 60–210 ms (§ 6). Even the 1.4 s interval leaves the CPU idle most of the time.

## 4. What the temporal engine buys — comparison and sensitivity

| Engine / setting | Interval, s | Detected | Latency, s | Critical, s | False alarms (FA/h) | Non-target alerts |
| :--- | ---: | :---: | :--- | :--- | :--- | :---: |
| **Hercules (ours), τ=60 s, gate 3** | 3.0 | 3/3 | 64, 114, 179 | 96, 147, 216 | **0 (0.0)** | 0/3 |
| Hercules (ours), τ=60 s, gate 3 | 12.0 | 3/3 | 60, 111, 174 | 96, 147, 209 | 0 (0.0) | 0/3 |
| Hercules (ours), τ=60 s, gate 3 | 24.0 | 3/3 | 72, 134, 209 | 96, 158, 209 | 0 (0.0) | 0/3 |
| Obico original (frame-count EWM) | 3.0 | 3/3 | 42, 93, 101 | 60, 111, 174 | 0 (0.0) | 0/3 |
| Obico original (frame-count EWM) | 12.0 | 3/3 | 72, 123, 186 | 96, 158, 233 | 0 (0.0) | 0/3 |
| Obico original (frame-count EWM) | 24.0 | 3/3 | 96, 158, 209 | 144, 207, 282 | 0 (0.0) | 0/3 |
| Naive: alert on any frame p ≥ 0.38 | 3.0 | 3/3 | 10, 74, 78 | 10, 74, 92 | **5 (0.93)** | 1/3 |
| Naive: alert on any frame p ≥ 0.38 | 12.0 | 3/3 | 24, 74, 78 | 49, 74, 162 | 6 (1.115) | 1/3 |
| Ours, τ=30 s | 3.0 | 3/3 | 54, 99, 168 | 82, 123, 192 | 0 (0.0) | 0/3 |
| Ours, τ=120 s | 3.0 | 3/3 | 90, 141, 206 | 129, 180, 255 | 0 (0.0) | 0/3 |
| Ours, evidence gate off | 3.0 | 3/3 | 64, 114, 179 | 96, 147, 216 | 0 (0.0) | 0/3 |
| Ours, evidence gate off | 24.0 | 3/3 | 49, 111, 162 | 96, 158, 209 | 0 (0.0) | 0/3 |
| Ours, warning 0.25 instead of 0.38 | 3.0 | 3/3 | 49, 101, 165 | 72, 123, 189 | 1 (0.186) | 1/3 |

- **Without temporal analysis** (naive), the same network raises about one false alarm per printing hour. Four of them came from one normal print with a busy background and one from the normal phase of a layer-shift print; it also alerted once after a layer shift, on unrelated texture. That rate would make automatic pausing unusable. Temporal confirmation removes all of them, at the cost of 40–100 s more latency.
- **The evidence gate** made no difference on this data. Here the scores either stay low or rise for minutes, so the gate never decided an outcome. Its purpose is to stop a single isolated spike from alerting at long intervals; a unit test shows this (`tests/test_temporal.py::test_single_spike_at_long_interval_is_gated`), but these recordings contain no such spike. We keep it because it costs nothing on this data.
- **Lowering the warning threshold to 0.25** gains about 15 s and adds a false alarm, so the published value 0.38 is kept.

## 5. Model-level (per frame) diagnostics

These are per-frame numbers for the network alone, given for completeness. Adjacent frames are nearly identical, so they overstate the effective sample size; § 2 is the result that counts.

Frames: 17 326 (3 306 after a spaghetti onset; frames after a layer shift are excluded).

| Frame score threshold | Precision | Recall | F1 | False-positive rate |
| ---: | ---: | ---: | ---: | ---: |
| p ≥ 0.2 | 0.8 | 0.953 | 0.87 | 0.0561 |
| p ≥ 0.38 | 0.968 | 0.946 | 0.957 | 0.0073 |
| p ≥ 0.5 | 0.997 | 0.943 | 0.97 | 0.0006 |
| p ≥ 0.78 | 1.0 | 0.926 | 0.961 | 0.0 |

At the warning level of 0.38, 0.73 % of normal frames score as failure. This is what the naive baseline turns into false alarms and what the temporal engine absorbs.

## 5b. Robustness to camera problems

Synthetic degradations applied to the **real** recorded frames, followed by a full new network run (`tools/evaluate.py --perturb`). The window covers 10 min before to 15 min after each onset, and the first 25 min of the normal prints (2.25 h of normal printing in total). The interval is 6 s.

| Condition (applied to every frame) | Detected | Latency, s | False alarms | Frames not sent to the network | Max score after onset (per print) |
| :--- | :---: | :--- | ---: | ---: | :--- |
| none (reference for this window) | 3/3 | 61, 108, 193 | 0 | 0 | 3.32, 2.38, 1.63 |
| **dark**: gamma 1.8, gain 0.45 (lights off) | 2/3 | 97, 171 | 0 | 1833 of 2250 | 2.65, 0.00, 2.03 |
| **noise**: Gaussian σ = 18 (cheap sensor, dim light) | 2/3 | 108, 200 | **3** | 0 | 3.72, 2.25, 1.55 |
| **motion blur**: 21 px horizontal | 3/3 | 146, 253, 331 | 0 | 0 | 1.40, 0.95, 0.48 |
| **partial occlusion**: left third covered | 3/3 | 56, 294, 193 | 0 | 0 | 3.31, 0.61, 1.66 |

- **Darkness** is handled by refusing to guess. Darkened frames below the brightness floor are not analysed (1833 of 2250). In the live service this raises a *"Image quality poor"* incident after 20 s; the offline replay does not simulate camera incidents. The one "missed" print is a print whose every frame was refused. Where frames stayed just above the floor, spaghetti was still detected. No false alarms.
- **Sensor noise is the weak point.** The network starts to see "failure" in grain on the busy camera-1 view: 3 false alarms, and one failure counted as missed because a false-alarm incident was already open and critical before the onset. Denoising before inference was tested and made scores on normal prints *higher* (mean p on 20 normal frames: clean 0.19, noisy 0.45, noisy + Gaussian/median 5×5 denoise 0.79/0.57; a one-off check, not a scripted result), so it was rejected. The response instead: the validator measures noise (Immerkær σ; clean frames ≤ 2.9, noisy ≥ 5.8 on these recordings: 0/340 clean frames flagged, 87/87 noisy flagged, `tools/noise_check.py`). A noisy camera raises an image-quality incident that tells the operator to fix the lighting. **Practical rule: light the bed (the planned 24 V LED strip) and do not rely on night vision.**
- **Motion blur on every frame** lowers the scores 2–4×, but all failures are still detected, 1–2.5 minutes later than normal. In real use only some frames are blurred, and those are skipped relative to the camera's own sharpness history (§ 3: 0.0–0.2 % skipped on the real recordings).
- **Covering a third of the view** delays detection only when the spaghetti grows in the covered part (camera 2: 294 s). Choose the camera position so the bed and nozzle area is fully visible; the ROI editor helps check this.


## 5c. Cheap / low-quality cameras (CSI modules with M12 lenses)

The team's camera is a cheap CSI module. Its real images could not be tested yet (no Pi available), so its weaknesses were **simulated on the real recordings**: low resolution with heavy JPEG compression, sensor noise, and both together. Each condition was run without and with a region of interest drawn around the bed per camera view ([`datasets/labels/rois.json`](../datasets/labels/rois.json)). The setup matches § 5b: 10 min before to 15 min after each onset, 2.25 h of normal printing, a 6 s interval, and a fresh network run for every frame.

| Camera condition | ROI | Detected | Latency, s | False alarms (FA/h) |
| :--- | :--- | :---: | :--- | :--- |
| clean camera | none (full frame) | 3/3 | 61, 108, 193 | 0 (0.0) |
| clean camera | bed ROI, **crop** | 3/3 | 56, 97, 98 | 0 (0.0) |
| strong sensor noise (σ 18) | none (full frame) | 2/3 | 108, 200 | 3 (1.334) |
| strong sensor noise (σ 18) | bed ROI, filter | 3/3 | 110, 108, 200 | 0 (0.0) |
| strong noise + average_frames 4 | none (full frame) | 3/3 | 61, 103, 188 | 2 (0.889) |
| strong noise + average_frames 4 | bed ROI, filter | 3/3 | 92, 103, 188 | 0 (0.0) |
| 320×180 + heavy JPEG | none (full frame) | 1/3 | 43 | 0 (0.0) |
| 320×180 + heavy JPEG | bed ROI, **crop** | 2/3 | 265, 309 | 0 (0.0) |
| cheap module: 640×360, σ 14, JPEG q40 | none (full frame) | 3/3 | 97, 114, 218 | 2 (0.889) |
| cheap module: 640×360, σ 14, JPEG q40 | bed ROI, filter | 3/3 | 128, 114, 218 | 0 (0.0) |
| cheap module + average_frames 4 | none (full frame) | 3/3 | 92, 127, 200 | 2 (0.889) |
| cheap module + average_frames 4 | bed ROI, filter | 3/3 | 110, 127, 200 | 0 (0.0) |
| cheap module + average_frames 4 | bed ROI, **crop** | 3/3 | 97, 151, 200 | 0 (0.0) |

*Correction (Nov 30):* the dataset's camera folder names do not map to the same physical camera across print types. The ROI file now assigns every print to its physical view (A, B, C). The ROIs of the **spaghetti** prints were drawn on those prints and are unchanged. In filter mode the ROI can only remove boxes, so the filter rows above cannot get worse for the normal prints. The **crop** rows were re-run with the corrected mapping and gave identical results.

**What this shows**
1. **The bed ROI matters most.** Every false alarm in every noisy or cheap condition came from the camera-1 view, where the network fires on the cluttered lab background (another printer, cables) once the image is grainy: all 58 boxes in a one-off 29-frame check sat in that background. With a rectangle around the bed, every condition here had **0 false alarms**.
2. **Resolution has a floor.** At 320×180 the distant views (cameras 2 and 3) fall from scores of 1.6–2.4 to 0.13–0.22, so only 1/3 failures is detected (2/3 with crop). At 640×360 all three are detected. **Run the camera at 1280×720 or at least 640×480**, and mount it so the bed fills most of the picture.
3. **Crop mode turns spare camera pixels into detection speed.** With a clean 960 px image, cropping to the bed nearly halves the latency on the distant view (193 → 98 s), because the print covers more of the network's 416×416 input. It cannot add detail a low-resolution camera never captured. Crop is therefore the default `roi_mode`; with the default full-frame ROI it is identical to the old behaviour.
4. **Averaging 4 frames** (`camera.average_frames = 4`) recovers detection under strong noise (2/3 → 3/3), but does not remove background false alarms by itself. Use it when the image is visibly grainy, together with the ROI.

**Limits of this test.** The degradations are synthetic and applied to another printer's footage. Averaging was simulated as 4 independent noise draws on one frame, i.e. a static scene. In a live stream the print head moves between those frames; the effect of that ghosting on scores is not measured. The camera-1 ROI was drawn after seeing where the noise boxes were. Lens distortion (wide M12 lenses), colour casts without an IR-cut filter and auto-exposure flicker were not simulated. **The real check is a recorded normal print from our own module** (RASPBERRY_PI.md).

**Setup rule for the CSI module:** light the bed, run the camera at 1280×720, draw the ROI around the bed in the dashboard (crop mode is the default), and enable `average_frames = 4` only if the picture is grainy.

## 6. Performance

Host: cloud VM, Intel(R) Xeon(R) Processor @ 2.10GHz, 4 logical cores, 16087 MB RAM, x86_64, ONNX Runtime 1.29.0, OpenCV 5.1.0

| Model | Backend | Threads | Median, ms | p95, ms | Load, s | Process RAM, MB |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| obico-failure-5a6b1be1fa.onnx | onnxruntime | 1 | 205.5 | 238.6 | 0.73 | 434 |
| obico-failure-5a6b1be1fa.onnx | onnxruntime | 2 | 111.2 | 147.8 | 0.8 | 418 |
| obico-failure-5a6b1be1fa.onnx | onnxruntime | 4 | 59.4 | 73.3 | 0.78 | 419 |
| obico-failure-int8-qdq.onnx | onnxruntime | 1 | 87.5 | 112.1 | 0.2 | 269 |
| obico-failure-int8-qdq.onnx | onnxruntime | 2 | 49.6 | 52.5 | 0.23 | 269 |
| obico-failure-int8-qdq.onnx | onnxruntime | 4 | 32.6 | 41.9 | 0.24 | 268 |
| obico-failure-int8-dynamic.onnx | onnxruntime | 1 | 247.8 | 253.7 | 0.11 | 275 |
| obico-failure-int8-dynamic.onnx | onnxruntime | 2 | 143.3 | 171.4 | 0.15 | 275 |
| obico-failure-int8-dynamic.onnx | onnxruntime | 4 | 93.5 | 120.1 | 0.16 | 275 |
| obico-failure-5a6b1be1fa.onnx | opencv | 4 | 119.4 | 151.4 | 0.41 | 343 |

| Camera frame | Full analysis step, ms | of which inference, ms | Validation + resize + decision, ms |
| :--- | ---: | ---: | ---: |
| 640x360 | 72.7 | 69.2 | 3.5 |
| 1280x720 | 65.5 | 62.2 | 3.3 |
| 1920x1080 | 71.4 | 67.3 | 4.1 |

| Interval, s | Analyses | Process CPU, % of one core | Process CPU, % of machine | System CPU, % | Peak RAM, MB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 60 | 42.1 | 10.5 | 10.8 | 447 |
| 3.0 | 20 | 13.3 | 3.3 | 3.7 | 447 |
| 10.0 | 6 | 4.4 | 1.1 | 1.3 | 447 |

*The INT8 rows above are an earlier build calibrated on one of the test prints; the current build (calibrated on another printer) is benchmarked in § 7 with nearly the same numbers.*

**Reading the tables.**
- One analysis costs **60 ms (4 threads) to 206 ms (1 thread)** with the FP32 model in ONNX Runtime on this CPU. OpenCV DNN is 2× slower than ONNX Runtime on the same model, so ONNX Runtime is the default.
- The camera resolution barely matters: frame validation, resizing and the decision engine take 3–4 ms whether the frame is 640×360 or 1920×1080. The network always sees 416×416. Capture at 1280×720: it is good for the live view and the evidence images, and costs nothing in analysis time.
- At the default 3 s interval the monitor uses **13 % of one core** (3.3 % of this 4-core machine) and about **450 MB RAM**. The process size is dominated by the 192 MB FP32 weights.
- The dynamic INT8 model is *slower* on this x86 CPU (ConvInteger kernels) and is not recommended. See § 7 for the static INT8 model.

### Hardware requirements

Derived from the measurements above. Requirements for hosts we could not measure are **estimates**, marked as such.

| Host | Status | Recommendation |
| :--- | :--- | :--- |
| **Raspberry Pi with 1 GB RAM, 64-bit Raspberry Pi OS, CSI camera** (the original target) | **Not measured yet**: no Pi was available. A Pi core is slower than the measured Xeon core, so expect several times the latencies above. | `config/hercules.rpi.toml`: INT8 model (268 MB vs 433 MB process RAM on x86), `interval_s = 12` (no latency loss per § 3 and § 7), 3 threads. Measure with `tools/benchmark.py` ([RASPBERRY_PI.md § 5](RASPBERRY_PI.md#5-measure-the-pi-this-has-not-been-done-yet)). |
| Raspberry Pi 4/5 with 2 GB+ | **Not measured.** | Same preset; FP32 (`model_path` = the fallback file) is also possible and warns 12–48 s earlier. |
| Any x86-64 PC from roughly the last 10 years, ≥ 2 cores, ≥ 2 GB RAM | Measured class: a 4-vCPU Xeon VM gives 60–206 ms per analysis | Works with default settings, e.g. a laptop with a USB camera. |
| Old dual-core laptop/PC (e.g. Core 2 / early i3) | Not measured. **Estimate**: 0.5–1.5 s per analysis | Usable: `threads = 2`, `interval_s = 6–12` (§ 3 shows no latency loss up to 12 s). |
| BTT Pi v1.2 (Allwinner H616, 4× Cortex-A53 1.5 GHz, 969 MB RAM), also the Klipper host — **where the monitor runs on the Hefest since 01.12.2026** | **Measured** (`results/benchmark_btt-pi.json`): one network pass 2.51 s (INT8) or 4.21 s (FP32) on 2 threads, 1.86 s or 2.47 s on 4; process 294 MB (INT8) or 389 MB (FP32). The configuration in use (INT8, 2 threads, TTA on) takes 4.86 s per analysis at 280 MB. Klipper's timing during a real print is **not measured**. | `config/hercules.btt-pi.toml` with the limits in `deploy/10-btt-pi-limits.conf`: INT8, `threads = 2`, `interval_s = 12`. Watch Klipper's log for `Timer too close` on the first prints; the fallback is `interval_s = 20` or `threads = 1`. Details: [README](../README.md#running-on-the-btt-pi-itself). |

## 7. INT8 model — the Raspberry Pi default

Static INT8 quantisation (`tools/build_int8.sh` → `tools/quantize_model.py --mode qdq`, per-tensor because the model is opset 11). Activation ranges are **calibrated on 64 healthy-print frames from a different printer** (Snapmaker U1, Hugging Face `Alex-Ultra/3d-cli-print-failure-frames`, CC-BY-4.0), so the evaluation recordings play no part in building the model. It was re-run on all 20 141 frames and evaluated exactly like FP32:

| Model | Interval, s | Detected | Warning latency, s | Critical (pause) latency, s | False alarms (5.38 h) |
| :--- | ---: | :---: | :--- | :--- | ---: |
| FP32 | 3 | 3/3 | 64, 114, 179 | 96, 147, 216 | 0 |
| FP32 | 12 | 3/3 | 60, 111, 174 | 96, 147, 209 | 0 |
| **INT8** | 3 | 3/3 | 99, 129, 209 | 144, 171, 260 | 0 |
| **INT8** | 6 | 3/3 | 108, 123, 203 | 150, 171, 276 | 0 |
| **INT8** | **12** (Pi preset) | 3/3 | 108, 123, 209 | 157, 171, 282 | 0 |

Per frame at p ≥ 0.38, INT8 has precision 0.998 and recall 0.936, against 0.968 / 0.946 for FP32.

| Model (x86 VM, same host as § 6) | 1 thread | 3 threads | Process RAM | Load |
| :--- | ---: | ---: | ---: | ---: |
| FP32 | 207 ms | 73 ms | 433 MB | 0.8 s |
| INT8 | 92 ms | 43 ms | 268 MB | 0.2 s |

Raw data: [`results/eval_int8.json`](results/eval_int8.json), [`results/benchmark_int8_vs_fp32.json`](results/benchmark_int8_vs_fp32.json).

**Reading.** INT8 compresses the scores: fewer false positives per frame, but it takes longer to cross the thresholds. At 12 s, warnings come **12–48 s later** and the pause **24–73 s later** than with FP32. In exchange it is **2.25× faster on one thread** and uses **165 MB less RAM**. On a 1 GB Raspberry Pi, that RAM margin and the lower CPU load matter more than half a minute of extra filament, so INT8 is the default in `config/hercules.rpi.toml`. FP32 stays the default on bigger machines and is the automatic fallback on the Pi if the INT8 file is missing.

**Building it.** The build needs about **1.2 GB RAM** (measured peak, independent of the number of calibration frames), so it is done on a PC and copied to the Pi ([RASPBERRY_PI.md § 3.1](RASPBERRY_PI.md)). Two builds on the same machine gave a bit-identical file. Builds with other library versions may differ slightly and are not covered by this evaluation, so re-run § 7 if the toolchain changes.

## 8. What we could not measure, and limitations

- **Our own printer.** No recording of the Hefest/Hercules printer exists yet (the camera is in hand and works, but is not mounted; § RESEARCH 4). Every detection number above comes from one other printer, a Prusa MK3-type with red PLA, a simple block, three side cameras and lab lighting. Different filament colours (especially black or transparent), a top-down view, or a cluttered enclosure can change the false-alarm rate. **First action once the camera is installed:** record 5–10 normal prints with `python -m hercules record` and re-run § 2 on them. Automatic pausing is the default; if false alarms appear on our printer, use `pause_policy = "confirm"` until they are resolved.
- **Sample size.** 3 failing and 6 non-failing sessions. 0 false alarms in 5.4 h does **not** prove a rate of 0. The 95 % upper bound for a Poisson count of 0 over 5.38 h is about **0.56 false alarms per printing hour**. Recall 3/3 has a 95 % lower bound of 0.29 (Clopper–Pearson).
- **Failure types.** Validated: spaghetti. Not detected: layer shift (0/3, maximum score after the shift 0.30). Not measured, no labelled data: part detachment without mess, warping, under-extrusion, first-layer defects, gradual deterioration.
- **Detection latency** is 1–4 minutes after the first strand. Some filament is wasted before a pause, but the print is stopped long before a large spaghetti nest forms around the nozzle.
- **BTT Pi:** inference speed and memory are measured (§ 6). Klipper's timing while the monitor analyses during a real print is not.
- **Camera:** the Creality Nebula works on the BTT Pi (RESEARCH § 4), but nothing has been recorded with it on the printer yet.
- **Live network faults** (Moonraker down, camera unplugged, stream stalls) are covered by automated tests with simulated faults, not by tests on the physical printer.
- **Long-term operation:** 40 minutes measured (§ 9), not days.

## 9. Extended operation (soak test)

`tools/soak.py` ran the complete live service (camera thread, analyser, mock Moonraker, dashboard API polled every minute) for **40 minutes** at an analysis interval of 1 s, three times the default load. It replayed a normal print in a loop at 4× speed, about 2.7 h of printing. Raw samples: [`results/soak_40min.json`](results/soak_40min.json).

| Metric | Start (after warm-up) | End |
| :--- | ---: | ---: |
| Analyses | — | 2 400 |
| Errors in the analysis loop | — | 0 |
| Process RAM (RSS) | 501.4 MB | 501.5 MB (+0.1 MB) |
| Threads | 19 | 19 |
| Open file descriptors | 7 | 7 |
| Camera reconnects | — | 0 |
| Slowest `/api/status` response | — | 41 ms |
| Incidents (false alarms) | — | 0 |

No memory, thread or file-descriptor growth was observed. A multi-day run on the real inference PC is still to be done (§ 8).

## 10. Start check: is the bed clear before printing?

**Method** (`hercules/startcheck.py`). At the start of every new print (Moonraker `printing`, while START_PRINT heats with the head parked), 5 frames over 12 s are combined into a per-pixel median, which removes anything that moves (a hand, the head while homing). Two tests run inside the ROI:

1. **Leftover spaghetti:** the failure network on that still image. **Blocks the print** (pause under the normal pause policy).
2. **Objects:** difference to the saved empty-bed reference(s), with phase-correlation alignment, a lighting match and a Lab colour difference, keeping regions larger than 0.4 % of the ROI. An object must differ from *every* reference: up to 5 are kept, and passing checks add theirs, which covers lighting changes. **Warns** by default (`objects_action = "warn"`); set it to `block` once a few clean starts on our printer have shown no false findings.

If Klipper is still heating inside START_PRINT, the pause takes effect when heating ends, before the first move.

**Data and results** ([`results/eval_startcheck.json`](results/eval_startcheck.json); the recordings contain 3 physical camera views × 3 prints):

| Test | Result |
| :--- | :--- |
| **Leftover spaghetti** (end of each spaghetti print, any reference) | **9/9 blocked**: network score 4.7–7.7 |
| Clear bed, spaghetti test | **0/18 falsely blocked**: clear beds scored ≤ 0.63 (red parts of the head), so the threshold is 1.5 |
| **Leftover finished part** (end of each normal / layer-shift print) | **18/18 warned** (objects found) |
| Unchanged clear scene + 10 % darker, 2 px camera shift, JPEG re-compression | **9/9 without false object findings** |
| Forgotten object pasted onto the unchanged scene, 1 / 2 / 5 % of the ROI (≥ ~2 cm on a 22 cm bed), grey / white / red / blue | **108/108 found** |
| … 0.2–0.5 % of the ROI | 2/90 found (below `min_object_frac`) |
| … **black** object on the black bed, 1 / 2 / 5 % | 0/9, 3/9, 4/9 found: low contrast is the limit |
| Clear bed, but from a *different* print start | 13/18 (1 reference) and 4/9 (2 references) **false object warnings** |

**Reading.** The spaghetti test is validated and blocks. The object test reliably finds anything ≥ ~2 cm that contrasts with the bed, and stays quiet when the scene is unchanged. The false warnings in the last row come from this dataset, not from the method: its recordings start mid-first-layer with the head moving, and the printer is a bed-slinger whose bed moves. The Hercules has a parked head and a bed fixed in XY at print start, but that has to be **confirmed on our printer**. Hence the default of "warn" for objects. After 3–5 clean starts without object warnings, set `objects_action = "block"`.

**Limits:**
- Dark objects on a dark bed, and objects smaller than ~2 cm, are missed.
- The reference must be saved with the head in the same parked position the START_PRINT macro uses (draw an ignore zone over the head if it varies).
- A changed camera position needs a new reference.

## 11. Nozzle clog / filament out: "the print stops growing"

**Method** (`hercules/growth.py`). A clogged nozzle or an empty spool has a clear visual signature: the head keeps moving, but nothing new appears.

1. Every ~5 s, keep a small greyscale copy of the ROI.
2. **Static scene** = per-pixel median of the last 2 min. The moving head disappears from it.
3. **Growth** = how much the static scene changed in the last 5 min (brightness-matched).
4. **Relative growth** = growth ÷ this print's own typical growth earlier (median, samples older than 5 min). This makes it independent of how big the print looks in the camera view. Samples that were themselves "stalled" never enter that baseline, so a clog cannot teach the detector that "no growth" is normal.
5. A 60 s rolling median of the relative value (traces of the head make single samples jumpy), then the threshold, then 3 min of persistence.
6. With Moonraker: the alarm also needs the printer to have advanced ≥ 2 layers (or 0.5 % progress) in the same 5 min. A pause, a slow single layer or the end of a print therefore cannot look like a clog. The evaluation below runs **without** this check, the harder case.

**Data.** No public recording of a real clog exists, so clogs were **simulated** on the 9 real prints. From time T (10, 20 and 28 min into each print), the recording continues by playing the 60 s before T back and forth: the head keeps moving exactly as it did, but the print stops growing. That gives 25 simulated clogs. Normal printing is the same 5.38 h as in § 2.

**Threshold by leave-one-view-out**: for each camera view, the threshold is 0.7 × the lowest relative growth seen during normal printing in the other two views.

| Variant | False alarms in 5.38 h | Clogs detected | Detection time after the clog |
| :--- | ---: | :---: | :--- |
| absolute growth (first attempt) | 0 | 5/25 | 8–10 min |
| relative growth | 0 | 17/25 | 7–9 min |
| relative, baseline frozen during stalls | 0 | 17/25 | 7–9 min |
| **relative + 60 s smoothing** (shipped) | **0** | **25/25** | **7.2–9.5 min, median 8.6** |

The shipped code was then run end to end with its deployed threshold, 0.44 = 0.7 × the lowest smoothed normal value over all views ([`results/eval_growth_deployed.json`](results/eval_growth_deployed.json)): **25/25 detected, 0 false alarms, median 8.6 min.** During normal printing relative growth never fell below 0.52 (raw) / 0.63 (smoothed). After a simulated clog it settles at 0.00–0.09.

**Reading.** About 8–9 minutes is slow compared with spaghetti, but a clogged nozzle wastes time, not filament, and the time is the price of not alarming on slow layers.

**Limits:**
- The clogs are simulated by looping real footage. A real clog may also leave a thin under-extruded layer or a dangling strand.
- **Partial clogs (under-extrusion) are not detected**: the print still grows.
- A clog in the first ~10 min of a print is not caught until the detector has learned that print's normal growth (`min_history_s` = 600 s).
- A camera view where the print is tiny gives little growth signal.

## 12. Nozzle clumping / blob around the nozzle

**Not validated.** No public dataset with labelled nozzle blobs was found. The closest, LayerWatch (Hugging Face `MLBenyamin/layerwatch-3d-print-defects`), has a "clogged nozzle" class but is gated and licensed CC-BY-NC. What covers blobs today:
- The failure network reacts to filament mess wherever it is visible, including at the nozzle. This is untested for blobs specifically.
- A blob that stops extrusion makes the print stop growing (§ 11).

To validate: request LayerWatch access, or record a blob on our printer (`python -m hercules record`) and add it to `datasets/labels/`.

## 13. Improving the detector: what was tried, what helped

Every idea below was measured on the 9 recorded prints. A change was adopted only if it helped without adding false alarms.

| Idea | Result | Adopted |
| :--- | :--- | :--- |
| **Crop to the bed ROI** (§ 5c) | latency on a distant view 193 → 98 s; removes background false alarms under noise | **yes, default** |
| **Relative-growth clog detector** (§ 11) | new failure class: 25/25 simulated clogs, 0 false alarms | **yes** |
| **Start check** (§ 10) | new: leftover spaghetti 9/9 blocked, 0 false blocks | **yes** |
| **Test-time augmentation**: average the scores of the frame and its mirror image | 70× fewer false-positive frames; 0–13 s earlier alerts with INT8 | **yes**, on in both deployment configs (`detector.tta_flip`) |
| **Decision tuning by leave-one-camera-view-out** (τ 15–90 s × warning 0.25–0.55 × gate 1–3) | settings chosen on two views raised **1 false alarm** on the held-out third view (view A), and were 10–35 s faster on the other two. Requiring a safety margin on the training views gave the same choice | **no**: defaults kept |
| INT8 model (§ 7) | 2.25× faster, 165 MB less RAM, same detections, 12–48 s later warnings | **Pi only** |
| Fine-tuning the network | not attempted. The recordings have no bounding-box labels, only 3 failing prints from one printer and one filament, and an independent study found no gain worth shipping (RESEARCH § 2) | no |

**Test-time augmentation (FP32)** — [`results/eval_tta.json`](results/eval_tta.json):

| Per frame (17 326 frames, 3 306 after an onset) | Baseline | Mirror-averaged |
| :--- | :---: | :---: |
| False-positive rate at p ≥ 0.38 | 0.73 % | **0.01 %** |
| Recall at p ≥ 0.38 | 0.946 | 0.948 |
| AUROC | 0.972 | 0.978 |
| Recall at 0.1 % false-positive rate | 0.944 | 0.954 |

| Per print | Interval 3 s | Interval 12 s |
| :--- | :--- | :--- |
| Baseline | 3/3, 0 FA, 64 / 114 / 179 s | 3/3, 0 FA, 60 / 111 / 174 s |
| Mirror-averaged | 3/3, 0 FA, 57 / 114 / 174 s | identical to baseline |

On these recordings the temporal engine already absorbed the stray frames, so detection per print barely changes. The value of TTA is the **70× lower rate of false-positive frames**: a large safety margin for a new camera or a busier scene. Its cost is a second network run per analysis.

**Test-time augmentation with the INT8 model (the Pi setup)** — [`results/eval_int8_tta.json`](results/eval_int8_tta.json):

| INT8 | Warning, 12 s interval | Pause, 12 s interval | False alarms | FP frames at p ≥ 0.38 | Recall at 0.1 % FPR | AUROC |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| single image | 108, 123, 209 s | 157, 171, 282 s | 0 | 0.04 % | 0.939 | 0.972 |
| **mirror-averaged** | **96, 123, 198 s** | **144, 171, 270 s** | 0 | **0.00 %** | **0.955** | 0.977 |

With INT8, TTA also gives earlier alerts and pauses (0–13 s), recovering part of INT8's delay against FP32. **It is switched on in both deployment configs** (`tta_flip = true` in `config/hercules.toml` and `hercules.rpi.toml`). It doubles the network time per analysis. On x86 that is +60–90 ms; on the Pi it is not measured. Switch it off if one analysis does not finish within `interval_s` (RASPBERRY_PI.md § 5).

**Why defaults were not re-tuned.** The camera views differ too much: a quiet view lets almost any setting pass without a false alarm, and a busy one does not. Settings chosen on two views failed on the third. The original settings (Obico's published thresholds, our 60 s window and evidence gate) are the only ones that had no false alarm on every view. Re-tune only with recordings from *our* camera, using `tools/tune_decision.py`.
