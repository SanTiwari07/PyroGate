# Master Task Backlog — PyroGate

**Status Legend:** `NOT STARTED` | `IN PROGRESS` | `BLOCKED` | `IMPLEMENTED` | `TESTED` | `VERIFIED` | `COMPLETED`  
*(Per governance rules, no task may be marked `COMPLETED` without actual implementation and verification evidence.)*

---

## Pre-Implementation Human Gates

- [ ] `GATE-001` | Inspect logged-in Devpost Rules/Prizes/Judging tabs (`OQ-001..003`, `OQ-006`) | **Role:** Team Lead | **Priority:** `CRITICAL` | **Status:** `NOT STARTED`
- [x] `GATE-002` | Confirm `ADR-007` model license choice | **Role:** ML / Security Lead | **Priority:** `CRITICAL` | **Status:** `COMPLETE` YOLOX-nano (Apache-2.0) selected for V0.2.

---

## Phase 1: Setup & Scaffolding

- [ ] `TASK-001` | Initialize clean-room Git repo, `.gitignore`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, folder structure | **Role:** DevOps | **Priority:** `P0` | **Deps:** `GATE-001`, `GATE-002` | **Est:** `2h` | **AC:** `AC-001` | **Status:** `IN PROGRESS` Base project scaffold verified. Repository-wide license remains open.
- [ ] `TASK-002` | Set up Python 3.12 venv, Node/Vite toolchain, `arduino-cli` ESP32 core, `wokwi-cli` | **Role:** DevOps / Embedded | **Priority:** `P0` | **Deps:** `TASK-001` | **Est:** `2h` | **AC:** `AC-002` | **Status:** `IN PROGRESS` Python, Node, Arduino compilation, and diagram lint verified. Wokwi CLI simulation requires a token.

## Phase 2: Dataset & AI/ML Pipeline

- [ ] `TASK-003` | Acquire licensed seven-class detection data and create a leakage-free `70/15/15` split (`data/MANIFEST.json`) | **Role:** AI/ML | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `5h` | **AC:** `AC-003` | **Status:** `BLOCKED` Dataset V2 audited 89 new CERBEA terminal views and 195 RealWaste negative candidates. Grouped side and oblique cylindrical, external pouch and mixed scenes, three independently documented negative groups or more, and a fresh holdout are open. Five canonical classes still need verified box coverage. See `DATASET.md`.
- [ ] `TASK-004` | Train 7-class detector, run Day 5 holdout eval (`>= 80%` hazard recall target), export `pyro_detector.onnx` + `metadata.json`, benchmark CPU latency | **Role:** AI/ML | **Priority:** `P0` | **Deps:** `TASK-003` | **Est:** `5h` | **AC:** `AC-004`, `AC-005` | **Status:** `NOT STARTED` E4 remains gated on representative rights-verified data and a frozen grouped split.

## Phase 3: Backend, Safety Policy & Database

- [ ] `TASK-005` | Implement SQLite WAL schema (`001_initial.sql`), SHA-256 chain ledger, `/events`, `/metrics`, CSV/JSONL export queries | **Role:** Backend | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `4h` | **AC:** `AC-008` | **Status:** `IN PROGRESS` V0.1 SQLite, hash chaining, history, and counts tested. Exports pending.
- [ ] `TASK-006` | Implement OpenCV image decode/size guard, Laplacian blur gate (`< 80.0`), and ONNX Runtime wrapper | **Role:** Backend / AI | **Priority:** `P0` | **Deps:** `TASK-004` | **Est:** `3h` | **AC:** `AC-005`, `AC-006` | **Status:** `IN PROGRESS` Image validation and blur gate tested. ONNX adapter pending.
- [ ] `TASK-007` | Implement deterministic Safety Gate (`evaluate_safety_gate`) + 3-frame `TemporalVoteTracker` | **Role:** Safety / Backend | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `3h` | **AC:** `AC-007` | **Status:** `IN PROGRESS` Single-frame safety gate tested. Stream voting deferred.
- [ ] `TASK-008` | Implement FastAPI endpoints (`API-001..API-010`), rate limits, CORS, and `device_broker.py` | **Role:** Backend | **Priority:** `P0` | **Deps:** `TASK-005`, `TASK-006`, `TASK-007` | **Est:** `4h` | **AC:** `AC-009`, `AC-010` | **Status:** `IN PROGRESS` Inspection, fixture, and connected device contracts tested. Review and export remain pending.

## Phase 4: Firmware & Wokwi Simulation

- [ ] `TASK-009` | Implement `wokwi/PyroGate/pyrogate_policy.h` (states, `Q/R/H/E/X/P`, `seq`+`ttl_ms`, E-Stop latch, 2500 ms watchdog) | **Role:** Embedded | **Priority:** `P0` | **Deps:** `TASK-002` | **Est:** `3h` | **AC:** `AC-014` | **Status:** `IN PROGRESS` Standalone controller compiled and exercised in the browser.
- [ ] `TASK-010` | Build `wokwi/PyroGate/` (`diagram.json`, `sketch.ino`, `libraries.txt`, `wokwi.toml`, `README.md`), verify ESP32 compile & `Wokwi-GUEST` HTTPS PoC + standalone fallback, publish public URL | **Role:** Embedded | **Priority:** `P0` | **Deps:** `TASK-009`, `TASK-008` | **Est:** `5h` | **AC:** `AC-015`, `AC-016` | **Status:** `LIVE VERIFICATION BLOCKED` Both builds and standalone browser operation verified. Public Wokwi gateway WebSocket failed. [Evidence](../wokwi/PyroGate/evidence/connected-verification.md)
- [ ] `TASK-011` | Author and run `wokwi-cli` YAML automated scenarios (`STC-001..STC-008`), save logs/screenshots to `wokwi/PyroGate/evidence/` | **Role:** Embedded / QA | **Priority:** `P0` | **Deps:** `TASK-010` | **Est:** `3h` | **AC:** `AC-017` | **Status:** `IN PROGRESS` Eight scenarios exercised in the Wokwi browser. CLI YAML authored. Token required to run it.
- [ ] `TASK-012` | Optional physical ESP32/Arduino Uno + HC-SR04 + Servo Y-chute inert demo rig | **Role:** Hardware | **Priority:** `P1` | **Deps:** `TASK-009` | **Est:** `5h` | **AC:** `AC-023` | **Status:** `NOT STARTED`

## Phase 5: Frontend, Digital Twin & Simulation UI

- [ ] `TASK-013` | Scaffold React 19 + TypeScript + Vite + Tailwind UI; implement `TopStatusBar`, `InspectionStage` (presets/upload/webcam), `DetectionCanvas`, `SafetyGateBanner` | **Role:** Frontend / UI | **Priority:** `P0` | **Deps:** `TASK-008` | **Est:** `5h` | **AC:** `AC-011` | **Status:** `IN PROGRESS` React console, scenario controls, upload and decision display verified. Webcam pending.
- [ ] `TASK-014` | Implement `ChuteDigitalTwin.tsx` (`0°/90°/180°`), `MetricsCards`, Recharts `RiskChart`, `AuditLedgerTable`, CSV export | **Role:** Frontend | **Priority:** `P0` | **Deps:** `TASK-013` | **Est:** `4h` | **AC:** `AC-012`, `AC-013` | **Status:** `IN PROGRESS` SVG twin, counts, and event table verified. Risk chart and export pending.
- [ ] `TASK-015` | Implement `HardwareSimulationPanel.tsx` (mode pills, Wokwi public link, telemetry grid, manual test cmds), optional Web Serial (P1), Quarantine Review Queue + JSONL (P2), optional `[SIMULATED IR]` toggle (P3) | **Role:** Frontend | **Priority:** `P0` | **Deps:** `TASK-010`, `TASK-014` | **Est:** `4h` | **AC:** `AC-018` | **Status:** `IN PROGRESS` Standalone link, connected fixture controls and disconnected display verified. Live telemetry awaits gateway access.

## Phase 6: Verification, Deployment & Submission

- [ ] `TASK-016` | Execute `pytest` (`TC-001..TC-030`), `Vitest`, `wokwi-cli` regression, 100-frame CPU benchmark, SQLi/fuzz tests, dependency audit | **Role:** QA / Security | **Priority:** `P0` | **Deps:** `TASK-008`, `TASK-011`, `TASK-015` | **Est:** `4h` | **AC:** `AC-019` | **Status:** `IN PROGRESS` 31 pytest and five Playwright tests pass for V0.1. CLI regression pending.
- [ ] `TASK-017` | Build `Dockerfile`, deploy backend + Vercel frontend, run incognito E2E & Wokwi live-sync verification | **Role:** DevOps | **Priority:** `P0` | **Deps:** `TASK-016` | **Est:** `3h` | **AC:** `AC-020` | **Status:** `NOT STARTED`
- [ ] `TASK-018` | Record <=3 min demo video, update `README.md` with measured metrics, complete `SUBMISSION_CHECKLIST.md`, submit on Devpost by Dec 19 | **Role:** All / Demo Lead | **Priority:** `P0` | **Deps:** `TASK-017` | **Est:** `4h` | **AC:** `AC-021`, `AC-022` | **Status:** `NOT STARTED`
