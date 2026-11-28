# PyroGate battery detector recovery

[Documentation index](../docs/README.md) | [Current implementation checkpoint](../planning/PROTOTYPE_STATUS.md)


## Focused MVP comparison · 2026-11-28

| Approach | Actual training and disposition |
| --- | --- |
| A · Frozen seven-class YOLOX-Nano with restricted demonstration capability | Run 1 completed 45 epochs. Run 2 stopped after eight epochs and selected epoch 3 on validation. The graph and full output head are preserved. Local uploads are restricted to quarantine or hold and continue to report experimental detections. The same checkpoint reproduced the 3,732,379-byte ONNX graph with identical SHA-256. Native/ONNX parity matched 16 retained detections on 14 validation images, with maximum box difference 0.000367 px and maximum confidence difference 0.00000102. |
| B · Dedicated three-class YOLOX-Nano | Zero training runs, checkpoints or exports. The focused inventory lacks eligible grouped can boxes, genuine mixed scenes and fresh independent specimens. If the data gate clears, use random initialization while the earlier lineage is unresolved and select one bounded run via validation with persisted logs and resumable optimizer checkpoints. |

The lightweight runtime remains YOLOX-Nano. Grounding DINO and OWLv2 remain benchmark-only. No thresholds changed during the focused comparison. [Focused dataset profile](FOCUSED_DATA_PROFILE.md) · [Qualification follow-up](INDEPENDENT_EVALUATION.md#focused-mvp-qualification-follow-up--2026-11-28)

## Historical battery experiments

Measurements at confidence 0.55 and IoU 0.50 unless stated. Recall, precision, misses and false positives in the table count class-agnostic battery localizations. Per-class metrics use class-aware matching. E0 and E2 use specimen-disjoint validation for checkpoint comparison. E1 fits and scores the same small diagnostic sample.

| Experiment | Architecture and initialization | Data / duration | SGD strategy | mAP50 | mAP50–95 | Hazard recall | Precision | FN | FP | CPU P95 | ONNX size | Status |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| E0 validation rerun | YOLOX-nano, random | Battery v1, 8 epochs | Constant 0.00125, clip 10 | 3.12% | 0.54% | 0.30% | 3.70% | 328 | 26 | — | — | Historical comparison on the same validation split |
| E0 historical held-out | YOLOX-nano, random | Battery v1, 8 epochs | Constant 0.00125, clip 10 | 3.57% | 0.63% | 0% | 0% | 344 | 34 | 32.86 ms | 3.73 MB | Preserved historical result, 13 held-out specimens |
| E1 clipped | YOLOX-nano, random | 24 training images, 160 updates | Constant 0.00125, clip 10 | 0% | 0% | 0% | Undefined | 25 | 0 | — | — | Control for the clipping comparison |
| E1 unclipped | YOLOX-nano, random | Same 24 training images, 480 updates including resume | Constant 0.00125, unclipped | 99.66% | 47.71% | 96% | 96% | 1 | 1 | — | — | Demonstrates learning on the training sample |
| E2 ONNX validation | YOLOX-nano, random | Battery v1, 8 epochs | Constant 0.00125, unclipped | 99.85% | 61.52% | 96.66% | 99.69% | 11 | 1 | 22.83 ms | 3.73 MB | Selected for local experimental use by validation mAP50–95 |
| E3 | YOLOX-nano, pretrained | — | — | — | — | — | — | — | — | — | — | Weight licensing unresolved |
| E4 | — | — | — | — | — | — | — | — | — | — | — | Deferred pending independent evidence on cylindrical misses |

A dash indicates an unmeasured or inapplicable result. The E0 validation rerun uses CPU native evaluation. Its COCO figures differ slightly from the original GPU validation (3.12% and 0.52%). The historical held-out report is preserved in [battery-v1-evaluation.json](battery-v1-evaluation.json).

## Training-sample evidence

At the shared 160-update checkpoint, E1's unclipped arm reached 19.48% AP50 while the clipped arm stayed at 0%. At E1 step 480 the per-class precision/recall were 100%/100% for cylindrical cells and 91.67%/91.67% for pouch cells. Loss traces, validation snapshots and checkpoints are under .tools/battery-e1-pair. The resumed checkpoint begins at update 161.

Green shows ground truth and orange shows model predictions. The montage resizes and annotates the original images for review. Source photographs are from RecyBat24 v3 by Ximena Carolina Acaro Chacón, Fabrizio Lo Scudo, Gregorio Cappuccino, and Carmine Dodaro, under CC BY 4.0. [RecyBat24 originals and license](https://zenodo.org/records/15232653)

![Train and validation ground truth](evidence/recovery-ground-truth.jpg)

![E1 training sample examples](evidence/e1-training-predictions.jpg)

## E2 validation and ONNX

The eight-epoch run completed 1,504 optimizer updates. Epoch 8 had the best validation mAP50–95. Removing clipping alone raised native validation mAP50 from the historical 3.12% to 99.85%. At the same 0.55 operating point, the exported candidate matched 318 of 329 validation boxes across 13 specimens. The results use the validation split used for checkpoint selection. The original held-out split was left untouched.

| Class | Boxes | Recall | Precision | Misses | False positives |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cylindrical lithium-ion cell | 59 | 81.36% | 100% | 11 | 0 |
| Pouch battery | 270 | 100% | 99.63% | 0 | 1 |

At 0.40 the validation model recovered nine additional boxes and produced four additional false positives. At 0.05 it recovered all 329 boxes, with 26 false positives. Keep the deployed threshold and safety rules unchanged. The validation set has no representative unsupported-object or mixed-stream negatives, so it cannot establish the cost of lowering the threshold in operation.

The selected model is pyrogate-battery-alpha-e8-bf988d7f. ONNX opset 17 passed graph checking and matched 13 native retained detections across 12 validation images. The maximum box delta was 0.000092 px and the maximum confidence delta was 0.00000060. CPU P95 includes warmed preprocessing, the two-thread ONNX session and NMS. FastAPI test-client requests with separate real examples of both classes reached model-ready quarantine and returned valid normalized boxes. The 37 backend tests and five evaluation tests passed. [Validation metrics](evidence/e2-validation.json) · [Calibration and localization results](evidence/e2-calibration.json) · [Export metadata and parity](evidence/e2-export.json)

![E2 validation localization successes and misses](evidence/e2-validation-predictions.jpg)

![E2 precision-recall, confidence and localization distributions](evidence/e2-validation-curves.png)

The candidate remains an unpublished two-class experiment. The next release evidence is a fresh rights-verified holdout with independent cylindrical and pouch specimens, varied capture sessions, mixed objects and hard negatives. Avoid choosing further settings on that holdout. Final seven-class coverage still lacks licensed, verified vape, powerbank, PET bottle, metal can and paper/cardboard samples.

## E4 Dataset V2 readiness

**Training gated.** E2 remains the frozen baseline. On its historical RecyBat24 test E2 measured 89.24% localization recall, 87.22% localization precision, 50.67% cylindrical recall, 95.91% pouch recall and 23.45 ms CPU P95. It missed all 42 external cylindrical terminal boxes and routed all 20 packaging controls to quarantine. Fresh external pouch performance is unmeasured. [Independent evaluation](INDEPENDENT_EVALUATION.md)

V2 added 89 screened cylindrical terminal views from 45 identified cells and 195 screened negative views from one unresolved RealWaste capture block. There are zero new pouch or mixed hazard images, and no new negative set with independent specimen or session documentation. Training, smoke testing, checkpoint recovery, model export and successor evaluation have no E4 results because the training gate is unmet. Nine intake tests, five evaluation tests and 37 backend tests passed. All eight locked E2 artifact hashes matched. [V2 composition](evidence/v2-composition.json)

After representative intake supports a frozen grouped split, start E4 with the verified YOLOX-Nano setup, unchanged preprocessing and validation-selected unclipped training. For the untouched final holdout, measure aggregate and class-aware recall against 80%, CPU P95 against 150 ms, and representative metal-can false quarantine against 15%. Report precision, mAP50, mAP50–95, false positives per negative image, mixed-scene localization and fail-closed behavior. Report localization and routing separately and calculate specimen-level uncertainty intervals where cohorts support them.

## Seven-class Run 1

Run 1 finished epoch 45 on the RTX 5060 Laptop GPU. The final log line and atomically written checkpoint agree. The original process was already gone when this audit began and its exit code was unavailable. The two checkpoints each contain model and optimizer state. The 45 saved epoch records contain 293 steps each. Epoch 1 omitted full validation. [Run 1 hashes and epoch history](evidence/seven-class-run1.json)

| Checkpoint | mAP50 | mAP50–95 | Any hazard overlap recall | Exact hazard overlap recall | Can-only scenes with a hazard prediction ≥ 0.55 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Epoch 40, highest validation mAP50–95 | 62.97% | 42.32% | 82.85% | 81.40% | 2/54 |
| Epoch 44 | 61.07% | 41.52% | 84.01% | 81.98% | 4/54 |
| Epoch 45, latest | 60.15% | 40.59% | 84.59% | 83.43% | 2/54 |

Run 1's overlap summaries may count a detection against multiple boxes and differ from one-to-one class-aware recall and actual policy routing. Its generic localization fields cover all seven classes. Epoch 45 retained epoch 40's pouch recall (227/233) and can hazard-prediction count while improving cylindrical recall from 47/76 to 51/76 and vape recall from 0/20 to 1/20. Powerbank recall stayed at 3/15. Epoch 40 vape precision was 0/4. The split inspected here was validation.

The epoch-45 validation sweep found 11 vape boxes with a matching same-class prediction below 0.55 and eight with insufficient overlap. Powerbank had ten low-confidence matches and two localization failures. Cylindrical cell errors included 13 localization failures and five wrong-class overlaps. Paper/cardboard had 30 low-confidence matches, 31 localization failures, ten wrong-class overlaps and eight boxes without a nearby prediction. These categories use box overlap and can differ from one-to-one counts. The local diagnostics directory contains annotated examples and curves. At 0.35, vape recall was 10%, powerbank recall was 26.67% and the can-only hazard prediction rate was 16.67%. The deployed 0.55 threshold stays unchanged.

### Balanced fine-tuning selection protocol

Initialize from epoch 45 for its stronger minority hazard and aggregate validation recall at the same can hazard-prediction rate. Use a fresh SGD optimizer, base LR 0.000875, one warm-up epoch, a ten-epoch bound and patience of five. Sample with replacement for one training-set length per epoch. Use the highest class bonus in a mixed real scene and reduce the bonus by the recorded session size. Keep synthetic and negative scenes in the training pool. The plan records expected exposures and the parent checkpoint hash.

At confidence 0.55, rank balanced checkpoints by whether they meet both the baseline aggregate hazard and can false-prediction limits, then their lowest hazard-class recall, macro hazard recall, can false-prediction rate and mAP50–95. Compare the selected balanced checkpoint with both saved Run 1 checkpoints. Inspect class precision and actual quarantine rates, and retain the experimental restriction if any critical gate fails. Continue to use the canonical deterministic gate. Register one checkpoint and graph before any test inference.

Run 2 exited with code 0 after eight epochs and early stopping. Epoch 3 was selected. Its real-image sampler increased minority exposure without excluding negative or common-class scenes. Expected exposure per 100 samples was 9.51 vape, 7.95 powerbank, 13.90 cylindrical, 21.26 paper/cardboard, 25.62 pouch, 14.76 metal can and 32.99 bottle boxes. The mean need not total 100 because images can contain several objects. [Run 2 plan, epochs and hashes](evidence/seven-class-run2.json)

| Candidate | One-to-one hazard localization | Vape recall | Powerbank recall | Policy can-only quarantine | Policy negative quarantine | mAP50 / mAP50–95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Run 1 epoch 40 | 82.27% | 0/20 | 3/15 | 7/54 | 12/51 | 62.97% / 42.32% |
| Run 1 epoch 45 | 83.72% | 1/20 | 3/15 | 10/54 | 10/51 | 60.15% / 40.60% |
| Run 2 epoch 3 | 81.69% | 1/20 | 4/15 | 9/54 | 9/51 | 63.49% / 41.92% |
| Run 2 epoch 8 | 84.01% | 1/20 | 3/15 | 11/54 | 9/51 | 61.16% / 41.92% |

The selected checkpoint increased powerbank recall from 20.00% to 26.67% with 50.00% precision and detected one vape with 33.33% precision. Pouch recall was 96.57%, cylindrical 64.47%, paper/cardboard 38.71%, metal can 75.93% and bottle 71.79%. Compared with Run 1 epoch 45, it traded some cylindrical, pouch and paper recall for the powerbank improvement. Its 16.67% validation can quarantine rate exceeded the 15% target. Validation error panels showed oversized vape boxes over hands and background, overlapping low-confidence boxes around powerbank cables, a reflective cylindrical item labeled pouch, and small paper details missed in a larger scene. These are illustrative observations from validation. Synthetic training mixes and source-specific backgrounds constrain conclusions about real mixed scenes.

## Release follow-up · 2026-11-28

Run 1's 48 registered files and Run 2's registered checkpoints, plan and training log matched their SHA-256 records. The selected Run 2 epoch 3 checkpoint, ONNX graph, training manifest and holdout annotations matched the frozen registration. A full ONNX graph check passed. No holdout inference was rerun. [Run 1](evidence/seven-class-run1.json) · [Run 2](evidence/seven-class-run2.json) · [Freeze](evidence/seven-class-test-registration.json)

Run 3 was deferred. The bounded source review admitted zero new photos and established zero new independent specimens. Training again on the existing pool would repeat the minority-coverage limitations in Run 2. A successor experiment needs reviewed acquisition and a reserved independent final cohort. Use validation for checkpoint selection at the recorded operating threshold. [Acquisition handoff](DATA_ACQUISITION.md#release-intake-handoff--2026-11-28)

The subsequent pretrained comparison used all 794 validation images. OWLv2 improved vape and powerbank recall at several measured score bands. Grounding DINO and OWLv2 both exceeded the CPU deployment budget before any hybrid arbitration. The pretrained models remain benchmark-only and neither experimental checkpoint was changed. [Pretrained comparison](PRETRAINED_BENCHMARK.md)
