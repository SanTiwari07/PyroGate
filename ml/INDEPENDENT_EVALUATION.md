# Frozen E2 independent evaluation

[Documentation index](../docs/README.md) | [Current implementation checkpoint](../planning/PROTOTYPE_STATUS.md)


## Focused MVP qualification follow-up · 2026-11-28

The baseline is the complete seven-class Run 2 epoch 3 graph under the quarantine-or-hold upload restriction. Historical internal test measurements at confidence 0.55 and IoU 0.50 are reproduced here from the stored report. The fresh diagnostic run used validation and previously registered challenge photos. No historical holdout images were rerun or used for tuning.

| Class | Historical validation precision / recall | Historical internal test precision / recall |
| --- | ---: | ---: |
| `li_ion_cell` | 87.50% / 64.47% | 92.75% / 90.14% |
| `pouch_battery` | 96.57% / 96.57% | 99.58% / 96.76% |
| `metal_can` | 91.11% / 75.93% | 97.06% / 92.96% |

Class-aware aggregate supported hazard recall was 95.28% (303/318) on the historical internal test. Can-only quarantine was 4/71 (5.63%) internally versus 9/54 (16.67%) in validation. The internal test's manifest-session bootstrap interval for can quarantine reached 18.46%. Historical bag negatives produced 8/51 quarantines. Some groups in these cohorts are proxies for physical specimens or sessions. [Historical test](evidence/seven-class-holdout.json) · [Historical validation](EXPERIMENT_RESULTS.md)

At the same thresholds, the frozen graph matched 49/67 RecyBat24 validation cylinder boxes and 0/9 Commons boxes. The Commons cylinder stratum contained four images. It also matched 0/42 previously registered CERBEA terminal boxes. Historical internal test cylinders were 64 RecyBat24 and seven Commons boxes, and the archived 64/71 matched count has no source-level breakdown. Source and view sensitivity limit the historical result. These observations do not explain the full split gap or isolate pose, reflections or specimen effects. The earlier two-class E2 graph had the opposite validation-to-test gap and also missed all 42 terminal views. [Focused evidence](evidence/focused-baseline.json) · [E2 error analysis](#cylindrical-validation-error-analysis)

The challenge run verified registered manifest and image hashes, loaded the frozen graph through FastAPI and used the normal image upload endpoint with the blur gate and safety policy. Vape and powerbank rows come from their 14 validation images each. The two reviewed RealWaste candidate rows come from the frozen V2 intake manifest. Other rows use the previously registered E2 cohorts. A can prediction in the last column is a returned score of at least 0.70 on an image, without a box match requirement.

| Challenge | Images | Quarantine | Hold | Recycle | Can predictions ≥0.70 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vape validation | 14 | 7 | 7 | 0 | 0 |
| Powerbank validation | 14 | 7 | 7 | 0 | 0 |
| Prismatic batteries | 21 | 21 | 0 | 0 | 0 |
| Closed device exteriors | 21 | 9 | 12 | 0 | 2 |
| Cylindrical terminal views | 42 | 31 | 11 | 0 | 2 |
| Unlabeled conveyor clutter | 20 | 1 | 19 | 0 | 0 |
| Reserved RealWaste packaging | 20 | 11 | 9 | 0 | 1 |
| Screened RealWaste can candidates | 81 | 34 | 47 | 0 | 28 |
| Other screened RealWaste packaging | 114 | 53 | 61 | 0 | 22 |

All four high-confidence can predictions on closed devices and terminal views held. The 34/81 can-candidate quarantines (41.98%) are a diagnostic nuisance rate on visually screened candidate views with unresolved grouping and no can boxes. Nineteen clutter frames held on blur. The unlabeled clutter gives no ground-truth result for mixed battery-and-can detection or partial occlusion. The closed-device, prismatic and clutter cohorts give route counts only. [Challenge counts and input hashes](evidence/focused-baseline.json)

CPU timing measured the deployed two-thread ONNX adapter on an Intel Core i7-13650HX. Forty evenly spaced frames from the stored validation roster were run three times after five warmups. Preprocessing, inference and postprocessing took 22.09 ms P50 and 25.64 ms P95, with file decode outside the clock. The 3,732,379-byte ONNX graph passed its full checker, and the parity export reproduced the frozen SHA-256 byte for byte.

**Qualification remains open.** The frozen graph can support the experimental demonstration. The independent cylinder evidence, nuisance quarantine, can confusion on battery-containing objects, missing genuine mixed and occluded ground truth, and unresolved redistribution rights preclude a qualified model release. The dedicated model has no training or evaluation results. [Focused dataset profile](FOCUSED_DATA_PROFILE.md)

## Protocol fixed before inference

- Frozen artifact: pyrogate-battery-alpha-e8-bf988d7f, random-initialized YOLOX-nano, eight epochs, ONNX opset 17, classes in order li_ion_cell and pouch_battery. The [freeze record](evidence/e2-frozen.json) identifies the selected checkpoint, graph, metadata, logs and original data manifest by SHA-256. Verify hashes before and after running. Keep result files separate from the model and E0/E2 evidence.
- Historical benchmark: battery-v1 test split, RecyBat24 v3 CC BY 4.0 originals. These specimens were excluded from E2 training and selection and were benchmarked with E0. Use the stored splits once for comparison and report them as historical. Validation is available solely for cylindrical error analysis.
- External evidence: use source-specific versions and hashes, creator/license/collection records, image-level class verification, and physical specimen and capture-session IDs. Assign cohort, boxes, group and labeled coverage before examining any model output. Screen against all battery-v1 development images for exact and near duplicates and compare documented specimen provenance. An unresolved match or unknown ID limits the cohort; a hash screen is evidence about images, not proof of physical independence. Score real supported hazards, real negatives, known unsupported categories, and inert props separately. Neither X-ray annotations nor a battery hidden inside a device establish a visible RGB battery box.
- Primary detection point: score ≥0.55, IoU ≥0.50, one-to-one greedy matching in descending score order. Report class-agnostic localization and class-aware results separately. Use existing class-wise NMS at IoU 0.45, objectness × best class probability, decode floor 0.25, and cap 100. COCO AP uses the existing 0.001 candidate floor and IoU 0.50:0.95. Freeze these settings. Keep API blur gating and uncertainty routing as separate measurements from inference-only detection.
- Inputs use EXIF-oriented RGB decoded to the API image layout, then BGR float32 0–255 with top-left aspect-preserving 640 × 640 letterboxing and 114 padding. Use Windows Intel Core i7-13650HX and ONNX Runtime CPU, two intra-op and one inter-op thread, with five warm-ups. Time preprocessing, graph execution, and operating-point NMS; report CPU P50 and P95 and graph bytes.
- Report boxes, images, specimen groups, environments and class composition. Stratify by specimen, COCO-relative image area using relative thresholds (small <2%, medium <10%, large ≥10%), documented occlusion and mixed scenes where these labels exist. Provide a 95% percentile bootstrap for hazard recall by resampling whole specimen groups (2,000 iterations, seed 42). Omit intervals with fewer than two known independent groups; repeated views do not increase the specimen count.
- Release review retains the aggregate ≥80% recall and ≤150 ms CPU P95 targets, and checks the existing engineering target of ≤15% metal-can false-positive routing where representative data exist. For this experimental prerelease review, assess ≥80% recall separately for each supported class as a proposed supplemental gate (ADR-013). Require credible external evidence across both classes, multiple specimens and representative hard negatives. Treat a small or narrow cohort as a stress probe. Verify model-unavailable, model-corrupt, empty, unsupported and invalid-input behavior and confirm that real inference cannot authorize recycling. Prerelease also requires verified redistribution rights. Test results do not authorize industrial use.

### Cohorts registered before prediction

| Cohort | Source and capture | Labeled coverage |
| --- | --- | --- |
| CERBEA terminal | CC BY 4.0. Publisher archive and identity table matched their MD5 values. Seed 42 selects three terminal-A photos per recorded brand, one per cell, 42 cell IDs across 14 brand entries. | 42 cylindrical boxes, one image per cell in one bench setup. Largest foreground contour under the fixed black-background rule was reviewed in the annotated montage. No pouch or side-on coverage. |
| XBAT+ closed devices | CC BY 4.0. Publisher RGB test ZIP and metadata matched MD5. 21 visibly enclosed appliance/device views were fixed after visual review and filtering. | Out-of-scope device exteriors. No supported battery boxes. |
| RecyBat24 prismatic | CC BY 4.0. Asset SHA matches the previously acquired original archive. One view per 21 excluded prismatic specimen IDs. Omitted the prior demo specimen. | Unsupported battery challenge from the historical source. No supported battery boxes. |
| FORTH RECLAIM mixed waste | CC BY 4.0. Inspected 5,000 archive entries via byte range. Downloaded and CRC-verified every 250th frame starting at 125 (20 frames), and reviewed the contact sheet before inference. | Real clutter including cans and packaging. Source has no box annotations or confirmed battery-negative frames. One unresolved capture block, so report trigger counts only. |

The four manifests are pinned [by SHA-256](evidence/e2-cohorts.lock.json). The preparation screened exact hashes and conservative dHash plus grayscale similarity against all 2,167 battery-v1 images; no listed cohort had matches under that rule. This screen does not certify broad distribution coverage. The photographs reflect original capture programs according to their publishers. [CERBEA](https://zenodo.org/records/14878726) · [XBAT+](https://zenodo.org/records/18022530) · [RecyBat24](https://zenodo.org/records/15232653) · [FORTH RECLAIM](https://zenodo.org/records/10972941)

The later RealWaste packaging control was fixed before any predictions on that cohort. The public UCI ZIP advertised in the CC BY 4.0 record returned the first 29.9 MB before a request timeout. From 228 fully available cardboard image entries, every 11th entry starting at index 5 was sampled (20 files). Payloads matched their ZIP CRC values. The contact sheet showed packaging with no visible battery, and materials were not reclassified as exact canonical kinds. The publisher did not establish independent specimen IDs, so the control uses one unresolved capture block. These photos supplement the clutter probe and cannot measure the metal-can target. [RealWaste original source, Single, Iranmanesh and Raad](https://doi.org/10.24432/C5SS4G)

## Frozen E2 results and decision

| Cohort | Images / labeled targets | Localization recall | Localization precision | FN / unmatched predictions | CPU P50 / P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Historical RecyBat24 | 329 / 344 | 89.24% | 87.22% | 37 / 45 | 20.63 / 23.45 ms |
| Fresh CERBEA cylinders | 42 / 42 | 0% | 0% | 42 / 173 | 20.24 / 23.57 ms |
| RealWaste packaging negative control | 20 / 0 | — | — | — / 75 | 21.97 / 27.10 ms |
| XBAT+ device exteriors, unsupported | 21 / 0 | — | — | — / 190 | 21.67 / 30.13 ms |
| RecyBat24 prismatic, unsupported | 21 / 0 | — | — | — / 19 | 20.18 / 20.84 ms |
| FORTH mixed scene probe | 20 / unverified | — | — | — | 23.51 / 26.86 ms |

Historical mAP50 / mAP50–95 were **76.50% / 41.60%**. The specimen bootstrap gave aggregate recall **76.45–97.48%** across the 13 specimens. Class-aware cylindrical recall was **50.67%** (38/75, 100% precision; group bootstrap 13.33–93.33%) and pouch recall was **95.91%** (258/269, 82.17% precision; group bootstrap 91.00–100%). Eleven cylindrical boxes matched a pouch prediction in the class-agnostic matrix. Localization by relative size was 10/15 small, 186/209 medium and 111/120 large. Occlusion and mixed positive coverage lack documented strata. [Historical metrics and per-specimen counts](evidence/independent/historical.json)

External terminal-view precision and recall were both **0%**, and both AP metrics were **0%**, including the fixed low AP score floor. A specimen bootstrap of all misses is degenerate; it cannot establish zero population recall outside this narrow capture setup. The source offers an external estimate for visible cylindrical terminals only. Fresh external pouch performance remains unmeasured. E2 quarantined all 42 terminal frames on unmatched predictions. [CERBEA metrics](evidence/independent/cerbea_terminal.json)

All **20/20** packaging controls quarantined and had at least one result at score 0.55. The clutter probe emitted a score-0.55 detection on all 20 images. One quarantined and 19 hit the blur hold, so this unlabeled cohort shows trigger behavior only. Neither cohort establishes a metal-can-specific rate. Real FastAPI runs quarantined all 21 XBAT+ exteriors, quarantined 20 of the 21 prismatic specimens and held one, and quarantined all 20 packaging probes. Real uploads had zero recycle authorizations throughout. [Packaging metrics](evidence/independent/realwaste_packaging.json) · [Clutter probe](evidence/independent/mixed_waste_unlabeled.json) · [XBAT+ metrics](evidence/independent/xbat_closed_devices.json) · [Prismatic metrics](evidence/independent/recybat_prismatic.json)

### Cylindrical validation error analysis

All 11 previously missed validation cylinders had a same-class candidate at IoU ≥0.50 and score 0.223–0.545. Best IoUs were 0.534–0.896. Six misses came from specimen cyl-29. Median missed-box area was 3.00% of frame versus 2.75% for matched cylinders. The reviewed misses include horizontal, diagonal and vertical side profiles, reflective wrappers, and similar tray backgrounds. The evidence establishes lower confidence on these validation cases and localization failure on the external terminal views. It does not isolate class imbalance, occlusion, reflections, or camera pose independently, and the labeled validation set cannot establish can similarity as the cause. [Error cases](evidence/independent/cylindrical-misses.json)

![Validation misses with ground truth in green and best aligned candidates in orange](evidence/independent/cylindrical-misses.jpg)

The error montage uses RecyBat24 v3 by Acaro Chacón, Lo Scudo, Cappuccino, and Dodaro, CC BY 4.0. Images were resized and annotated. [Source](https://zenodo.org/records/15232653)

### Release and next milestone

**Experimental prerelease ineligible.** Historical aggregate recall and CPU latency met their point targets. Cylindrical historical recall missed the proposed class gate, terminal-view external recall was zero, negative controls had excessive nuisance quarantine, and no fresh pouch benchmark was available. Distribution approval remains open. Preserve the frozen model and evidence; keep the deterministic policy and thresholds. Before training a successor, reserve these evaluation cohorts, collect separate verified cylindrical side and end views and pouch images across capture environments, and annotate standalone can negatives. Test the value of broader cylindrical views as one training variable while keeping a new evaluation holdout intact. [Five-class acquisition checklist](DATA_ACQUISITION.md)

### Regression evidence

The unchanged application passed 37 backend tests, five baseline browser tests, two live E2 browser tests, a production build, five metric tests and six intake tests. The live browser verified normalized boxes, score display, measured inference time, quarantine and hold, and SQLite records with the E2 version. A deliberately truncated copy of the model failed checksum loading, left readiness at HTTP 503, and held a real image at 90°. All frozen artifact hashes still match.
## Seven-class model · frozen internal holdout

Run 2 epoch 3 was frozen using validation at confidence 0.55 and IoU 0.50. The ONNX graph and test manifest were checked before the single test inference run. The holdout contains 796 real photographs, 862 boxes, 51 negative photos, 411 manifest specimen IDs and 246 manifest session IDs. Some IDs are filename or visual proxies. RecyBat24 contributed 302 photos, Commons 39, Drinking Waste 241, Bangladesh paper 107, bottle 56, and bag negatives 51. Physical specimen independence, representative operating conditions and PET material identity remain unresolved. [Frozen registration](evidence/seven-class-test-registration.json) · [Provenance audit](SEVEN_CLASS_DATA_READINESS.md#4-release-provenance-audit)

| Class | Recall | Precision | Matched / false positive / missed boxes |
| --- | ---: | ---: | ---: |
| Lithium-ion cell | 90.14% | 92.75% | 64 / 5 / 7 |
| Pouch battery | 96.76% | 99.58% | 239 / 1 / 8 |
| Vape device | 15.79% | 42.86% | 3 / 4 / 16 |
| Powerbank | 20.00% | 75.00% | 3 / 1 / 12 |
| Bottle labeled PET | 65.85% | 91.67% | 187 / 17 / 97 |
| Metal can | 92.96% | 97.06% | 66 / 2 / 5 |
| Paper/cardboard | 38.71% | 89.55% | 60 / 7 / 95 |

- One-to-one hazard localization and class-aware recall both reached 87.78% (309/352). The conditional 95% bootstrap interval across recorded session groups was 76.47–93.15%. Vape was the lowest-recall hazard. Both vape and powerbank fell far below the proposed per-hazard 80% target.
- mAP50 was 68.86% and mAP50–95 was 48.18%. The class-agnostic matching counted 21 unmatched predictions and 224 unmatched ground-truth boxes. The linked report includes the full matrix and per-class counts.
- The actual policy quarantined 4/71 can-only photos (5.63%, recorded-session interval 0–18.46%) and 8/51 negative photos (15.69%, interval 6–26%). The hazard-prediction-only can rate at 0.55 was 0/71, which omits uncertainty quarantines.
- The policy quarantined 315/341 hazard-containing photos and held 26. The holdout contains zero labeled hazard-plus-recyclable scenes. Genuine mixed-scene generalization remains unmeasured.
- A 3,732,379-byte graph ran on the Intel Core i7-13650HX with two ONNX Runtime CPU threads and five warm-up calls. P50 was 20.86 ms and P95 was 22.80 ms for preprocessing, graph execution and NMS. File decoding and the image-quality check were outside this model timing.
- ONNX and PyTorch agreed on 14 validation photos and 16 retained detections. Maximum raw tensor difference was 0.00162, retained confidence difference was 0.00000102, and retained box difference was 0.00037 px. The graph takes `[1, 3, 640, 640]` and returns `[1, 8400, 12]`.

The recorded-session intervals describe this internal grouped holdout and inherit its uncertain grouping. Keep the seven-class model restricted to local quarantine-or-hold experiments. A new external cohort requires independently logged physical specimens and sessions, material-confirmed bottles, mixed scenes, diverse vape and powerbank examples, rights-verified annotations and hard negatives. [Full holdout metrics](evidence/seven-class-holdout.json)

## Fresh external cohort · release protocol

The 796-image holdout has already been scored and is reserved as historical regression evidence. Run 2 epoch 3 remains the experimental baseline. A fresh cohort and genuine mixed-scene results are pending. No successor predictions have been inspected.

1. Reserve a new rights-verified photo collection before selecting a successor. Record image and annotation SHA-256, original source and rights, physical ID for each boxed item, capture session and environment, per-class counts, material evidence for PET and source limitations. Report genuinely independent specimen counts by class and retain unknown IDs as unknown. Aim for at least 50 independent vape specimens and 50 powerbanks where practical. Include representative cylindrical and pouch cells, PET, cans, paper/cardboard, hard negatives, unknowns and clutter.
2. Record scene type and keep genuine photographs, inert props and synthetic composites in separate strata. Collect genuine battery-plus-can, PET and cardboard scenes, vapes beside packaging, powerbanks beside recyclables, and scenes with multiple hazards. Cover partial occlusion, clutter and varied sizes. Review every in-scope object and distinguish empty negatives from scenes with unlabeled targets. Report mixed-scene hazard localization and class-aware recall, routes and unsafe recycle count. Check that detected hazards take precedence over recyclable detections and count missed hazards that hold separately from quarantines.
3. Resolve cross-cohort overlap by physical item, session and source provenance. Review exact hashes and perceptual matches, including re-encodes and crops, against training, validation and every historical reservation. Freeze the cohort manifest and annotations before predictions. Select by training and validation evidence alone, then freeze the checkpoint and graph SHA-256, crop and decoding protocol, operating confidence (currently 0.55), matching IoU (0.50) and reporting method.
4. Run the existing seven-class evaluator once on the registered external cohort and preserve the result, including per-class precision and recall, aggregate and localization hazard recall, both mAP measures, misses, false detections, confusion matrix, mixed-scene outcomes, negative and can-only quarantine, CPU P50/P95 and graph size. Estimate uncertainty by resampling independent specimen and session groups and disclose sparse strata and dependence. Report both box and independent specimen counts. If the result informs another round of development, archive it as historical evidence and freeze a new final cohort.

Canonical acceptance uses at least 80% aggregate hazard recall, CPU P95 at most 150 ms and metal-can false-positive routing at most 15%. Assess the supplemental 80% recall objective separately for each of the four hazard classes. Severe per-class misses, unresolved provenance or missing representative evidence keep live uploads limited to quarantine or hold. [Canonical metrics](../planning/AI_ML.md)

Grounding DINO and OWLv2 were scored only on the existing validation partition. Those results inform model choice and carry the same provenance limitations. They supply no independent release evidence. [Pretrained comparison](PRETRAINED_BENCHMARK.md)
