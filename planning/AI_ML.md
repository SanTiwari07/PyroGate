# AI / ML Engineering Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. AI Problem Definition & Justification

**Task:** Multi-class, multi-object 2D bounding-box detection on single-frame RGB chute images (`640x480` native camera → `640x640` letterboxed input).  
**Why AI Is Required:** Dry lithium-ion cells, LiPo pouches, disposable vapes, and powerbanks have zero moisture signal and overlap in weight/size with aluminum cans and plastic bottles. Classical threshold/color heuristics fail under varying lighting, labels, and partial clutter.  
**Strict AI Boundary:** The detector predicts `[x1, y1, x2, y2, class_id, confidence]` only. All actuation decisions are governed by the deterministic safety policy ([SAFETY_AND_SECURITY.md](./SAFETY_AND_SECURITY.md)).

---

## 2. Model Selection & Licensing Trade-Off

| Candidate | Params / Size | CPU Latency Profile | License | Decision |
| :--- | :--- | :--- | :--- | :--- |
| **YOLOv8n (Ultralytics)** | ~3.2M params / ~6–12 MB ONNX | Fast anchor-free head; target `<= 150 ms` on 2-vCPU | **AGPL-3.0** (carries to ONNX network deployment per `SRC-015`) | **Conditional Baseline** (requires AGPL-3.0 public repo disclosure — valid for open Devpost repo!) |
| **YOLOX-nano / RT-DETR-R18** | ~0.91M (`YOLOX-nano`) | Very fast CPU inference | **Apache-2.0** | **Permissive Alternative** if strict MIT/Apache commercial repo licensing is chosen (`ADR-007`) |
| **EfficientNetB0 (`MINC_best.keras`)** | ~5.3M params | Whole-image texture classifier only | Rejected (`EcoLoop` legacy) | **REJECTED** — cannot localize small hazards inside cluttered scenes |

**V0.2 selection.** ADR-007 selects Apache-2.0 YOLOX-nano with random initialization. Verify the exported graph, preprocessing, YOLOX-specific decoding, and NMS against PyTorch on the same real images. The detector adapter returns the canonical boxes, labels, and scores described below.

---

## 3. Canonical 7-Class Object Taxonomy (`ADR-003`)

| Class ID | Canonical Name | Safety Group | Target Routing |
| :--- | :--- | :--- | :--- |
| `0` | `li_ion_cell` | `HAZARD_CLASSES` | `DIVERT_QUARANTINE` (`0°`) |
| `1` | `pouch_battery` | `HAZARD_CLASSES` | `DIVERT_QUARANTINE` (`0°`) |
| `2` | `vape_device` | `HAZARD_CLASSES` | `DIVERT_QUARANTINE` (`0°`) |
| `3` | `powerbank` | `HAZARD_CLASSES` | `DIVERT_QUARANTINE` (`0°`) |
| `4` | `pet_bottle` | `RECYCLABLE_CLASSES` | `ALLOW_RECYCLE` (`180°`, if conf >= 0.70 & no hazard) |
| `5` | `metal_can` | `RECYCLABLE_CLASSES` | `ALLOW_RECYCLE` (`180°`, if conf >= 0.70 & no hazard) |
| `6` | `paper_cardboard` | `RECYCLABLE_CLASSES` | `ALLOW_RECYCLE` (`180°`, if conf >= 0.70 & no hazard) |

---

## 4. Training, Preprocessing & Augmentation Strategy

- **Preprocessing:** Letterbox resize preserving aspect ratio to `640x640` with `#727272` padding, RGB channel order, `float32` scaled `[0.0, 1.0]`.
- **Augmentation:**
  - Mosaic (`0.5` prob disabled in final 10 epochs for clean fine-tuning).
  - Rotation (`±25°`), horizontal/vertical flip (`0.5`), scale jitter (`0.5–1.5`) for small disposable vapes vs. larger powerbanks.
  - HSV brightness/saturation/specularity jitter to simulate metallic aluminum can reflections vs. foil pouch glare.
- **Training Hyperparameters (Target Baseline):** `epochs=60–80`, `batch=16`, `imgsz=640`, AdamW/SGD cosine LR schedule, early stopping (`patience=15`) on validation `mAP50` + hazard class recall.

---

## 5. ONNX Export & CPU Inference Optimization

- **Export:** Static `1x3x640x640` ONNX opset `17` with embedded class metadata sidecar (`models/metadata.json`).
- **Quantization Option:** Benchmark FP32 ONNX vs. dynamic/static `INT8` ONNX quantization (`onnxruntime.quantization`) on Day 5. Adopt `INT8` only if hazard recall drop on holdout validation is `<= 1.5%` and P95 latency improves meaningfully.
- **Runtime Optimization:** Load `ort.InferenceSession` once at FastAPI startup with `GraphOptimizationLevel.ORT_ENABLE_ALL`, `intra_op_num_threads=2` (configurable via env), and zero PyTorch dependency in production Docker image.

---

## 6. Confidence Thresholds, Temporal Voting & OOD Handling

- **Raw Detector Floor:** Keep NMS `conf_thres=0.25`, `iou_thres=0.45` so borderline objects (`[0.35, 0.65)`) are passed up to the Safety Gate instead of being silently dropped!
- **Safety Gate Thresholds (Canonical):**
  - `HAZARD_CLASSES` `conf >= 0.55` → `DIVERT_QUARANTINE`
  - Any detection `0.35 <= conf < 0.65` → `DIVERT_QUARANTINE` (`UNCERTAIN_FAIL_SAFE`)
  - `RECYCLABLE_CLASSES` `conf >= 0.70` (with zero hazards/uncertain) → `ALLOW_RECYCLE`
  - `RECYCLABLE_CLASSES` `[0.65, 0.70)` or empty → `RESCAN_HOLD`
- **Temporal Voting (Live Webcam Stream):** Maintain 3-frame rolling decision history per `session_id`. Any single frame triggering `DIVERT_QUARANTINE` acts immediately (`0` frame delay for hazards); `ALLOW_RECYCLE` requires `>= 2` clean frames out of 3.
- **Out-of-Distribution (OOD) / Failure Handling:** Unseen electronics or odd clutter typically yield low/split confidence (`[0.35, 0.65)` → safe quarantine) or `< 0.35` / empty (`RESCAN_HOLD`). Model exceptions or missing model files fail `/healthz` (`503`) and never emit `ALLOW_RECYCLE`.

---

## 7. Evaluation Metrics & Precision/Recall Trade-Offs (Targets Only)

*Important: No benchmark numbers below have been measured yet; all figures are engineering targets pending Day 5 holdout evaluation (`TASK-006`).*

| Metric | Engineering Target | Rationale |
| :--- | :--- | :--- |
| **Hazard Recall (Classes 0–3 combined)** | `>= 80%` (`>= 85%` stretch) | False negatives (missed battery) risk MRF fire; recall takes priority over precision. |
| **Overall mAP@0.50** | `>= 0.75` | Balanced localization quality across 7 classes. |
| **Metal Can False-Positive Rate into Hazard** | `<= 15%` | Prevents excessive nuisance quarantine of shiny aluminum cans via hard-negative mining. |
| **CPU P95 Inference + FSM Latency (`640x480`)** | `<= 150 ms` | Ensures responsive real-time chute actuation. |

---

## 8. Model Versioning, Active Learning & Reproducibility

- **Versioning:** Track `model_version` (e.g., `pyro-v1.0-onnx`), dataset manifest hash, training seed (`42`), and git commit inside `models/metadata.json`.
- **Active Learning (`AdaptionLabs` Alignment):** Operator-reviewed events in `QUARANTINE_REVIEWS` export as standardized YOLO/JSONL manifests (`GET /api/v1/export/jsonl`) for incremental fine-tuning.

## Experimental seven-class operating profile

The local experimental graph uses the seven canonical classes and the existing preprocessing and 0.55 hazard threshold. The recorded test is an internal grouped holdout. Under the experimental authorization profile, live uploads can quarantine or hold. Fixture recycling continues to exercise the 180° route. The aggregate point estimate and CPU timing met their targets. Per-hazard recall, material provenance, external validation and distribution requirements remain open. [Frozen evaluation](../ml/INDEPENDENT_EVALUATION.md) · [ADR-015](DECISION_LOG.md#adr-015--experimental-seven-class-model)
