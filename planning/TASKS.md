# Master Task Backlog — PyroGate

**Status Legend:** `NOT STARTED` | `IN PROGRESS` | `BLOCKED` | `IMPLEMENTED` | `TESTED` | `VERIFIED` | `COMPLETED`  
*(Per governance rules, no task may be marked `COMPLETED` without actual implementation and verification evidence.)*

---

## Pre-Implementation Human Gates

- [ ] `GATE-001` | Inspect logged-in Devpost Rules/Prizes/Judging tabs (`OQ-001..003`, `OQ-006`) | **Role:** Team Lead | **Priority:** `CRITICAL` | **Status:** `NOT STARTED`
- [ ] `GATE-002` | Confirm `ADR-007` model license choice (`YOLOv8n` AGPL-3.0 public repo vs. `YOLOX-nano` Apache-2.0 MIT repo) | **Role:** ML / Security Lead | **Priority:** `CRITICAL` | **Status:** `NOT STARTED`

---

## Phase 1: Setup & Scaffolding

- [ ] `TASK-001` | Initialize clean-room Git repo, `.gitignore`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, folder structure | **Role:** DevOps | **Priority:** `P0` | **Deps:** `GATE-001`, `GATE-002` | **Est:** `2h` | **AC:** `AC-001` | **Status:** `NOT STARTED`
- [ ] `TASK-002` | Set up Python 3.12 venv, Node/Vite toolchain, `arduino-cli` ESP32 core, `wokwi-cli` | **Role:** DevOps / Embedded | **Priority:** `P0` | **Deps:** `TASK-001` | **Est:** `2h` | **AC:** `AC-002` | **Status:** `NOT STARTED`

## Phase 2: Dataset & AI/ML Pipeline

- [ ] `TASK-003` | Acquire TACO/TrashNet + audited Roboflow/Kaggle battery sets + safe inert prop photos; create leakage-free `70/15/15` split (`data/MANIFEST.json`) | **Role:** AI/ML | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `5h` | **AC:** `AC-003` | **Status:** `NOT STARTED`
- [ ] `TASK-004` | Train 7-class detector, run Day 5 holdout eval (`>= 80%` hazard recall target), export `pyro_detector.onnx` + `metadata.json`, benchmark CPU latency | **Role:** AI/ML | **Priority:** `P0` | **Deps:** `TASK-003` | **Est:** `5h` | **AC:** `AC-004`, `AC-005` | **Status:** `NOT STARTED`

## Phase 3: Backend, Safety Policy & Database

- [ ] `TASK-005` | Implement SQLite WAL schema (`001_initial.sql`), SHA-256 chain ledger, `/events`, `/metrics`, CSV/JSONL export queries | **Role:** Backend | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `4h` | **AC:** `AC-008` | **Status:** `NOT STARTED`
- [ ] `TASK-006` | Implement OpenCV image decode/size guard, Laplacian blur gate (`< 80.0`), and ONNX Runtime wrapper | **Role:** Backend / AI | **Priority:** `P0` | **Deps:** `TASK-004` | **Est:** `3h` | **AC:** `AC-005`, `AC-006` | **Status:** `NOT STARTED`
- [ ] `TASK-007` | Implement deterministic Safety Gate (`evaluate_safety_gate`) + 3-frame `TemporalVoteTracker` | **Role:** Safety / Backend | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `3h` | **AC:** `AC-007` | **Status:** `NOT STARTED`
- [ ] `TASK-008` | Implement FastAPI endpoints (`API-001..API-010`), rate limits, CORS, and `device_broker.py` | **Role:** Backend | **Priority:** `P0` | **Deps:** `TASK-005`, `TASK-006`, `TASK-007` | **Est:** `4h` | **AC:** `AC-009`, `AC-010` | **Status:** `NOT STARTED`

## Phase 4: Firmware & Wokwi Simulation

- [ ] `TASK-009` | Implement `simulation/shared_core/pyrogate_policy.{h,cpp}` (states, `Q/R/H/E/X/P`, `seq`+`ttl_ms`, E-Stop latch, 2500 ms watchdog) | **Role:** Embedded | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `3h` | **AC:** `AC-014` | **Status:** `NOT STARTED`
- [ ] `TASK-010` | Build `simulation/wokwi/` (`diagram.json`, `sketch.ino`, `libraries.txt`, `wokwi.toml`, `README.md`), verify ESP32 compile & `Wokwi-GUEST` HTTPS PoC + standalone fallback, publish public URL | **Role:** Embedded | **Priority:** `P0` | **Deps:** `TASK-009`, `TASK-008` | **Est:** `5h` | **AC:** `AC-015`, `AC-016` | **Status:** `NOT STARTED`
- [ ] `TASK-011` | Author and run `wokwi-cli` YAML automated scenarios (`STC-001..STC-008`), save logs/screenshots to `simulation/wokwi/evidence/` | **Role:** Embedded / QA | **Priority:** `P0` | **Deps:** `TASK-010` | **Est:** `3h` | **AC:** `AC-017` | **Status:** `NOT STARTED`
- [ ] `TASK-012` | Optional physical ESP32/Arduino Uno + HC-SR04 + Servo Y-chute inert demo rig | **Role:** Hardware | **Priority:** `P1` | **Deps:** `TASK-009` | **Est:** `5h` | **AC:** `AC-023` | **Status:** `NOT STARTED`

## Phase 5: Frontend, Digital Twin & Simulation UI

- [ ] `TASK-013` | Scaffold React 19 + TypeScript + Vite + Tailwind UI; implement `TopStatusBar`, `InspectionStage` (presets/upload/webcam), `DetectionCanvas`, `SafetyGateBanner` | **Role:** Frontend / UI | **Priority:** `P0` | **Deps:** `TASK-008` | **Est:** `5h` | **AC:** `AC-011` | **Status:** `NOT STARTED`
- [ ] `TASK-014` | Implement `ChuteDigitalTwin.tsx` (`0°/90°/180°`), `MetricsCards`, Recharts `RiskChart`, `AuditLedgerTable`, CSV export | **Role:** Frontend | **Priority:** `P0` | **Deps:** `TASK-013` | **Est:** `4h` | **AC:** `AC-012`, `AC-013` | **Status:** `NOT STARTED`
- [ ] `TASK-015` | Implement `HardwareSimulationPanel.tsx` (mode pills, Wokwi public link, telemetry grid, manual test cmds), optional Web Serial (P1), Quarantine Review Queue + JSONL (P2), optional `[SIMULATED IR]` toggle (P3) | **Role:** Frontend | **Priority:** `P0` | **Deps:** `TASK-010`, `TASK-014` | **Est:** `4h` | **AC:** `AC-018` | **Status:** `NOT STARTED`

## Phase 6: Verification, Deployment & Submission

- [ ] `TASK-016` | Execute `pytest` (`TC-001..TC-030`), `Vitest`, `wokwi-cli` regression, 100-frame CPU benchmark, SQLi/fuzz tests, dependency audit | **Role:** QA / Security | **Priority:** `P0` | **Deps:** `TASK-008`, `TASK-011`, `TASK-015` | **Est:** `4h` | **AC:** `AC-019` | **Status:** `NOT STARTED`
- [ ] `TASK-017` | Build `Dockerfile`, deploy backend + Vercel frontend, run incognito E2E & Wokwi live-sync verification | **Role:** DevOps | **Priority:** `P0` | **Deps:** `TASK-016` | **Est:** `3h` | **AC:** `AC-020` | **Status:** `NOT STARTED`
- [ ] `TASK-018` | Record <=3 min demo video, update `README.md` with measured metrics, complete `SUBMISSION_CHECKLIST.md`, submit on Devpost by Dec 19 | **Role:** All / Demo Lead | **Priority:** `P0` | **Deps:** `TASK-017` | **Est:** `4h` | **AC:** `AC-021`, `AC-022` | **Status:** `NOT STARTED`
