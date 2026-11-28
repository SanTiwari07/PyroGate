# Implementation Execution Plan — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


This is the central engineering execution guide for developers and AI coding agents. Every task maps directly to requirements (`FR-*`, `NFR-*`), test cases (`TC-*`, `STC-*`), and acceptance criteria (`AC-*`).

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## Phase 1: Workspace, Clean-Room Repo & Environment Setup

### `TASK-001`: Initialize Clean-Room Git Repository & Directory Scaffold
- **Objective:** Establish brand-new Git history complying with `HC-001` / `HC-002` and directory layout (`backend/`, `frontend/`, `ml/`, `wokwi/PyroGate/`, `wokwi/PyroGate/`, `docs/`).
- **Steps:** (1) Verify human Git author config; (2) Create `.gitignore`, `LICENSE` (aligned with `ADR-007`), `THIRD_PARTY_NOTICES.md`, root `README.md`; (3) Scaffold empty subproject folders.
- **Dependencies:** `OQ-007` (`ADR-007` license decision).
- **Relevant Files:** `.gitignore`, `LICENSE`, `README.md`, `THIRD_PARTY_NOTICES.md`.
- **Expected Output:** Clean `git log` starting Nov 28, 2026 with zero copied `EcoLoop`/`SmartDustBin` files.
- **Priority / Effort:** `P0` / `2h`.
- **Acceptance Criteria / Tests:** `AC-001` / Manual `git log` & file audit.
- **Failures & Fallback:** Wrong Git author → fix before first commit.

### `TASK-002`: Development Environment & Tooling Verification
- **Objective:** Set up Python 3.12 venv, Node.js 20+, `arduino-cli` (`esp32:esp32`), and `wokwi-cli`.
- **Steps:** Create `backend/requirements.txt` & `ml/requirements-train.txt` (separating runtime from training); run `npm create vite@latest` setup; install ESP32 core & Wokwi libraries (`ESP32Servo`, `ArduinoJson`, `Adafruit SSD1306`, `Adafruit GFX Library`); verify `wokwi-cli --version`.
- **Dependencies:** `TASK-001`.
- **Priority / Effort:** `P0` / `2h`.
- **Acceptance Criteria / Tests:** `AC-002` / `python -m pytest --version`, `npm run build`, `arduino-cli version`.
- **Failures & Fallback:** `wokwi-cli` token quota unavailable → test interactively on `wokwi.com` browser + serial verification.

---

## Phase 2: Dataset Preparation & Model Training

### `TASK-003`: Dataset Acquisition, License Audit & Safe Prop Capture
- **Objective:** Assemble clean 7-class training/validation/holdout dataset (`DATASET.md`).
- **Steps:** (1) Download `TACO` (`CC BY 4.0`) & `TrashNet` (`MIT`); (2) Audit & download licensed Roboflow/Kaggle battery/vape/powerbank bounding-box sets; (3) Capture ~100–150 safe inert prop photos over cluttered cardboard/plastic scenes (zero damaged/swollen physical batteries); (4) Deduplicate via perceptual hash (`pHash`) and split `70/15/15` grouped by item/session.
- **Dependencies:** `TASK-002`.
- **Relevant Files:** `ml/scripts/prepare_dataset.py`, `data/MANIFEST.json`.
- **Expected Output:** `data/processed/data.yaml` + verified license manifest.
- **Priority / Effort:** `P0` / `5h`.
- **Acceptance Criteria / Tests:** `AC-003` / `TC-016` (no train/test leakage, all 7 class IDs `0..6` valid).
- **Failures & Fallback:** Insufficient `vape_device` or `pouch_battery` public samples → capture additional multi-angle safe inert prop photos.

### `TASK-004`: Model Training, Day 5 Holdout Evaluation & ONNX Export
- **Objective:** Train 7-class detector (`YOLOv8n` or `YOLOX-nano` per `ADR-007`), evaluate on holdout test set, export `models/pyro_detector.onnx`, and benchmark CPU latency.
- **Steps:** (1) Train 60–80 epochs with mosaic/specularity augmentation + >=200 aluminum can hard negatives; (2) Evaluate Confusion Matrix, mAP50, Hazard Recall; (3) Export static `1x3x640x640` ONNX opset 17 + `models/metadata.json`; (4) Benchmark FP32 vs INT8 ONNX on CPU (`640x480` -> `640x640`).
- **Dependencies:** `TASK-003`.
- **Relevant Files:** `ml/train.py`, `ml/export_onnx.py`, `ml/eval_onnx.py`, `backend/models/pyro_detector.onnx`, `backend/models/metadata.json`.
- **Expected Output:** ONNX weights (~6–12 MB) meeting `>= 80%` hazard recall and `<= 150 ms` P95 CPU target.
- **Priority / Effort:** `P0` / `5h`.
- **Acceptance Criteria / Tests:** `AC-004`, `AC-005` / `TC-017`, `TC-024`.
- **Failures & Fallback:** Recall `< 80%` on Day 5 → expand cluttered tabletop props and rebalance class loss weights before freezing model.

---

## Phase 3: Backend, Safety Policy, Database & APIs

### `TASK-005`: SQLite Schema, Migrations & SHA-256 Chain Ledger
- **Objective:** Implement `backend/app/db/migrations/001_initial.sql` and `backend/app/services/ledger.py`.
- **Steps:** Create all 6 tables (`DATABASE.md`), enable `WAL` mode, write parameterized queries, implement `SHA-256(prev_hash + "|" + canonical_json)` chain calculation and `/metrics` / `/events` / `/export/csv` / `/export/jsonl` queries.
- **Dependencies:** `TASK-002`.
- **Priority / Effort:** `P0` / `4h`.
- **Acceptance Criteria / Tests:** `AC-008` / `TC-011..TC-015`, `TC-022`.

### `TASK-006`: OpenCV Image Quality Gate & ONNX Inference Wrapper
- **Objective:** Implement `image_quality.py` (decode, max 5 MB guard, Laplacian variance) and `detector.py` (thread-safe ONNX session, letterbox, NMS).
- **Steps:** Validate `models/metadata.json` class taxonomy matches canonical 7 classes at startup; return normalized detections `[x1, y1, x2, y2]` and `blur_var`.
- **Dependencies:** `TASK-004`.
- **Priority / Effort:** `P0` / `3h`.
- **Acceptance Criteria / Tests:** `AC-005`, `AC-006` / `TC-001..TC-005`.

### `TASK-007`: Deterministic Safety State Machine & 3-Frame Temporal Voter
- **Objective:** Implement `safety_gate.py` (`ADR-002`) strictly isolated from ML libraries.
- **Steps:** Implement hazard-first pass (`>= 0.55`), uncertainty band `[0.35, 0.65)`, thermal guard (`>= 18.0` with `is_simulated_thermal` flag), `[0.65, 0.70)` `SUBTHRESHOLD_RECYCLE` hold, and `TemporalVoteTracker` (`2/3` clean for stream recycle, `1` frame immediate quarantine).
- **Dependencies:** `TASK-002`.
- **Priority / Effort:** `P0` / `3h`.
- **Acceptance Criteria / Tests:** `AC-007` / `TC-006..TC-010`.

### `TASK-008`: FastAPI Endpoints & Device Command/Telemetry Broker
- **Objective:** Implement `routes_health.py`, `routes_inspect.py`, `routes_ledger.py`, `routes_device.py`, CORS, and rate limiting (`API_SPECIFICATION.md`).
- **Steps:** Wire `POST /api/v1/inspect` to enqueue `{cmd, seq, ttl_ms: 2000}` into `device_broker.py` alongside `GET/POST /api/v1/device/command` and `POST /api/v1/device/telemetry`.
- **Dependencies:** `TASK-005`, `TASK-006`, `TASK-007`.
- **Priority / Effort:** `P0` / `4h`.
- **Acceptance Criteria / Tests:** `AC-009`, `AC-010` / `TC-018..TC-023`.

---

## Phase 4: Embedded Firmware & Wokwi Hardware Simulation

### `TASK-009`: Shared C++ Policy Core (`wokwi/PyroGate/`)
- **Objective:** Implement `pyrogate_policy.h` / `.cpp` covering states, `Q/R/H/E/X/P` validation, `seq` + `ttl_ms` checks, E-Stop latch, and `2500 ms` watchdog.
- **Dependencies:** `TASK-002`.
- **Priority / Effort:** `P0` / `3h`.
- **Acceptance Criteria / Tests:** `AC-014` / `STC-001..STC-008`.

### `TASK-010`: Wokwi ESP32 Circuit (`diagram.json`) & Firmware (`sketch.ino`)
- **Objective:** Build interactive Wokwi project (`wokwi/PyroGate/`) with ESP32 DevKitC v4, HC-SR04, Servo, Red/Green/Yellow LEDs, Buzzer, E-Stop button, SSD1306 OLED, `Wokwi-GUEST` HTTPS polling + Serial fallback.
- **Steps:** Author `diagram.json`, `libraries.txt`, `wokwi.toml`, `sketch.ino`, `README.md`; compile cleanly with `arduino-cli`; publish public Wokwi URL.
- **Dependencies:** `TASK-009`, `TASK-008`.
- **Priority / Effort:** `P0` / `5h`.
- **Acceptance Criteria / Tests:** `AC-015`, `AC-016` / `STC-001..STC-016`.
- **Failures & Fallback:** `Wokwi-GUEST` HTTPS latency exceeds 2.5s → firmware auto-switches to Standalone Interactive Mode (`OLED: STANDALONE`), zero fake sync.

### `TASK-011`: Automated Wokwi CLI Scenario Suite (`wokwi/PyroGate/scenarios/`)
- **Objective:** Author YAML test scenarios for all 8 mandatory scenarios and execute via `wokwi-cli --scenario`, capturing logs/screenshots into `wokwi/PyroGate/evidence/`.
- **Dependencies:** `TASK-010`.
- **Priority / Effort:** `P0` / `3h`.
- **Acceptance Criteria / Tests:** `AC-017` / `STC-001..STC-008`.

### `TASK-012`: Optional Physical ESP32/Uno Benchtop Rig & Cardboard Y-Chute (P1)
- **Objective:** Assemble inert physical Y-chute + HC-SR04 + MG995/SG90 + ESP32/Uno over Web Serial for live demo filming.
- **Dependencies:** `TASK-009`.
- **Priority / Effort:** `P1` / `5h`.
- **Failures & Fallback:** Cut if hardware glitches past Dec 12; ship Browser Digital Twin + Wokwi ESP32.

---

## Phase 5: Frontend, Digital Twin & Hardware Simulation Panel

### `TASK-013`: React + Vite Scaffold, Design Tokens & Inspection Stage
- **Objective:** Build `TopStatusBar`, `InspectionStage` (Presets, Upload, Webcam), `DetectionCanvas`, and `SafetyGateBanner` (`DESIGN.md`, `FRONTEND.md`).
- **Dependencies:** `TASK-008`.
- **Priority / Effort:** `P0` / `5h`.
- **Acceptance Criteria / Tests:** `AC-011`.

### `TASK-014`: Interactive SVG Chute Digital Twin & Recharts Audit Views
- **Objective:** Build `ChuteDigitalTwin.tsx` (`0°/90°/180°` animated baffle + LEDs), `MetricsCards`, `RiskChart`, and `AuditLedgerTable` + CSV export.
- **Dependencies:** `TASK-013`.
- **Priority / Effort:** `P0` / `4h`.
- **Acceptance Criteria / Tests:** `AC-012`, `AC-013`.

### `TASK-015`: Dedicated Hardware Simulation Panel & Optional Web Serial Hook
- **Objective:** Build `HardwareSimulationPanel.tsx` displaying all required fields (mode badges, `"Open Interactive Hardware Simulation"` Wokwi link, distance, servo, decision, state, LEDs, last cmd, watchdog, E-Stop, event history) + `MANUAL TEST INPUT` controls + optional `useWebSerial` (P1) + `QuarantineQueue` JSONL export (P2) + optional `[SIMULATED IR]` toggle (P3 cuttable).
- **Dependencies:** `TASK-010`, `TASK-014`.
- **Priority / Effort:** `P0` (panel) + `P1/P2` / `4h`.
- **Acceptance Criteria / Tests:** `AC-018`.

---

## Phase 6: Integration, Testing, Deployment, Demo & Submission

### `TASK-016`: Full Integration, Security Review, Performance & Failure Injection
- **Objective:** Run complete `pytest` suite, `Vitest` frontend tests, `wokwi-cli` suite, 100-frame CPU benchmark, SQLi/bad-file tests, and `pip-audit`/`npm audit`.
- **Dependencies:** `TASK-008`, `TASK-011`, `TASK-015`.
- **Priority / Effort:** `P0` / `4h`.
- **Acceptance Criteria / Tests:** `AC-019` / `TC-001..TC-030`.

### `TASK-017`: Dockerization, Cloud Deployment & Incognito Smoke Testing
- **Objective:** Build `backend/Dockerfile`, deploy backend (`HF Spaces` / `Deployxa` / `Render`), deploy frontend (`Vercel`), connect Wokwi ESP32 to public backend URL, verify `/healthz` and all flows in incognito browser.
- **Dependencies:** `TASK-016`.
- **Priority / Effort:** `P0` / `3h`.
- **Acceptance Criteria / Tests:** `AC-020`.

### `TASK-018`: Demo Video Recording (<=3 Min), Devpost Write-Up & Final Submission
- **Objective:** Film crisp 2m45s YouTube/Vimeo video per `DEMO.md`, finalize `README.md` with measured Precision/Recall/Latency tables, complete `SUBMISSION_CHECKLIST.md`, and submit on Devpost by Dec 19 internal deadline.
- **Dependencies:** `TASK-017`.
- **Priority / Effort:** `P0` / `4h`.
- **Acceptance Criteria / Tests:** `AC-021`, `AC-022`.
