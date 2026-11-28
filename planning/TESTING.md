# Comprehensive Testing Strategy & Test Cases — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Policy:** No test may be marked `PASSED` without actual post-edit execution output and archived evidence. All test cases below start in `UNTESTED` status during the planning phase.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Test Coverage Matrix

PyroGate tests span 12 verification categories: Unit (Safety FSM & Policy), API Integration (`FastAPI TestClient`), Database & Hash-Chain Integrity, Dataset Leakage Validation, ONNX Model Holdout Evaluation, Frontend Component & Accessibility (`Vitest`), Browser Compatibility & Responsive UI, Performance/Memory Benchmarking, Security & Input Fuzzing, Failure Injection (Web Serial / Network), Deployment Smoke Testing, and Live Demo Rehearsal. (Embedded/Wokwi tests reside in [SIMULATION_TESTING.md](./SIMULATION_TESTING.md)).

---

## 2. Master Test Case Register

| Test ID | Category | Req / AC | Preconditions | Input / Stimulus | Execution Steps | Expected Result | Actual Result | Status | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-001` | Input Validation | `FR-001`, `AC-006` | API running | Zero-byte `empty.jpg` | `POST /api/v1/inspect` | HTTP `400` JSON `EMPTY_FILE`; server healthy | `—` | `UNTESTED` | `—` |
| `TC-002` | Input Validation | `NFR-004`, `AC-006` | API running | `sample.pdf` renamed `.jpg` | `POST /api/v1/inspect` | HTTP `422` `INVALID_IMAGE_FORMAT`; no crash | `—` | `UNTESTED` | `—` |
| `TC-003` | Input Validation | `NFR-004`, `AC-006` | API running | `6 MB` oversized image | `POST /api/v1/inspect` | HTTP `413` `PAYLOAD_TOO_LARGE` | `—` | `UNTESTED` | `—` |
| `TC-004` | Quality Gate | `FR-003`, `AC-006` | API running | Blurred hand/motion JPEG (`blur_var < 80`) | `POST /api/v1/inspect` | HTTP `200`, `decision="RESCAN_HOLD"`, `servo_deg=90`, `reason="BLUR_QUALITY_FAIL"` | `—` | `UNTESTED` | `—` |
| `TC-005` | Missing Field | `FR-016`, `AC-006` | API running | Valid image without `thermal_delta_c` | `POST /api/v1/inspect` | Defaults `thermal_delta_c=0.0`; RGB inference proceeds | `—` | `UNTESTED` | `—` |
| `TC-006` | Safety FSM | `FR-004`, `AC-007` | Unit test | `li_ion_cell (0.55)` | Call `evaluate_safety_gate` | `DIVERT_QUARANTINE`, `0°`, `HAZARD:li_ion_cell` | `—` | `UNTESTED` | `—` |
| `TC-007` | Safety FSM (Order Bug Fix) | `FR-004`, `AC-007` | Unit test | `pet_bottle (0.92)` + `li_ion_cell (0.58)` | Call `evaluate_safety_gate` | `DIVERT_QUARANTINE` (`0°`) — hazard overrides clean bottle | `—` | `UNTESTED` | `—` |
| `TC-008` | Safety FSM (Uncertainty) | `FR-005`, `AC-007` | Unit test | `powerbank (0.48)` | Call `evaluate_safety_gate` | `DIVERT_QUARANTINE`, `0°`, `UNCERTAIN_FAIL_SAFE` | `—` | `UNTESTED` | `—` |
| `TC-009` | Safety FSM (Deadzone Fix) | `FR-006`, `AC-007` | Unit test | `pet_bottle (0.67)` only | Call `evaluate_safety_gate` | `RESCAN_HOLD`, `90°`, `SUBTHRESHOLD_RECYCLE` | `—` | `UNTESTED` | `—` |
| `TC-010` | Temporal Voting | `FR-007`, `AC-007` | Unit test | Stream `[clean, clean, hazard]` | Feed 3 frames to `TemporalVoteTracker` | Frame 1 `RESCAN_HOLD`; Frame 2 `ALLOW_RECYCLE`; Frame 3 immediate `DIVERT_QUARANTINE` | `—` | `UNTESTED` | `—` |
| `TC-011` | Ledger Hash | `FR-008`, `AC-008` | Fresh SQLite DB | 3 sequential inspections | Inspect 3 items & inspect `prev_hash`/`sha256_hash` | Event N `prev_hash ==` Event N-1 `sha256_hash`; valid 64-hex SHA-256 | `—` | `UNTESTED` | `—` |
| `TC-012` | Ledger Tamper Detect | `FR-008`, `AC-008` | Populated DB | Modify row 2 `decision` directly | Run integrity check script | Hash chain verification detects mismatch at row 2 | `—` | `UNTESTED` | `—` |
| `TC-013` | Quarantine Review | `FR-015`, `AC-008` | Quarantined event | `POST /quarantine/{id}/label` | Submit `mark_safe` + `metal_can` | HTTP `200`; reflected in `QUARANTINE_REVIEWS` | `—` | `UNTESTED` | `—` |
| `TC-014` | JSONL & CSV Export | `FR-015`, `AC-008` | Reviewed event | `GET /export/jsonl` & `/export/csv` | Download both endpoints | Valid NDJSON YOLO lines and valid RFC-4180 CSV | `—` | `UNTESTED` | `—` |
| `TC-015` | Metrics Rollup | `FR-014`, `AC-008` | 5 logged events | `GET /api/v1/metrics` | Query metrics | Exact counts, purity %, P50/P95 ms, `$8-$40/t` range match DB | `—` | `UNTESTED` | `—` |
| `TC-016` | Dataset Leakage | `AC-003` | Prepared splits | `data/processed/` | Run `pHash` overlap check across train/val/test | 0 duplicate hashes across split boundaries; 7 valid class IDs | `—` | `UNTESTED` | `—` |
| `TC-017` | ONNX Holdout Eval | `FR-002`, `AC-004` | Holdout test split | 15% holdout images | Run `ml/eval_onnx.py` | Reports real Precision, Recall, F1, mAP50 (target >=80% hazard recall) | `—` | `UNTESTED` | `—` |
| `TC-018` | Health Probe | `NFR-003`, `AC-009` | API running | `GET /healthz` | Call endpoint | HTTP `200`, `onnx_ready: true`, `db_ready: true` | `—` | `UNTESTED` | `—` |
| `TC-019` | E2E Clean Recycle | `FR-002`, `FR-006` | Live API + ONNX | Inert clean PET bottle photo | `POST /api/v1/inspect` | `pet_bottle` detected, `ALLOW_RECYCLE` (`180°`) | `—` | `UNTESTED` | `—` |
| `TC-020` | E2E Hazard Divert | `FR-002`, `FR-004` | Live API + ONNX | Inert 18650 / powerbank photo | `POST /api/v1/inspect` | Hazard detected, `DIVERT_QUARANTINE` (`0°`) | `—` | `UNTESTED` | `—` |
| `TC-021` | E2E Thermal Sim | `FR-016`, `AC-007` | API running | Clean image + `thermal_delta_c=22.0, is_simulated_thermal=true` | `POST /api/v1/inspect` | `DIVERT_QUARANTINE`, `THERMAL_ANOMALY`, flag persisted | `—` | `UNTESTED` | `—` |
| `TC-022` | Security (SQLi/XSS) | `NFR-004`, `AC-019` | API running | `'; DROP TABLE inspection_events;--` in `notes` | `POST /quarantine/{id}/label` | Parameterized store; table intact; HTML escaped in UI | `—` | `UNTESTED` | `—` |
| `TC-023` | Device Command TTL | `FR-012`, `AC-010` | API running | Inspect then wait `2.5s` | Poll `GET /api/v1/device/command` | `expired: true` reported after `ttl_ms=2000` | `—` | `UNTESTED` | `—` |
| `TC-024` | CPU Perf & Leak | `NFR-001`, `AC-005` | CPU-only server | 100 consecutive `640x480` frames | Run benchmark script | P95 latency `<= 150 ms`; RSS growth bounded | `—` | `UNTESTED` | `—` |
| `TC-025` | Frontend Inspection | `FR-001`, `AC-011` | `Vitest` / Browser | Preset click + upload + webcam mock | Run `npm test` | BBoxes rendered; zero uncaught exceptions | `—` | `UNTESTED` | `—` |
| `TC-026` | Digital Twin UI | `FR-009`, `AC-012` | Frontend mounted | `0°`, `90°`, `180°` states | Render `ChuteDigitalTwin` | SVG transform & status label match state | `—` | `UNTESTED` | `—` |
| `TC-027` | Browser & Responsive | `NFR-006`, `AC-013` | Deployed UI | Chrome, Firefox, `1280px` & `375px` | Manual viewport + Web Serial fallback check | No overflow; Firefox gracefully disables Web Serial | `—` | `UNTESTED` | `—` |
| `TC-028` | Accessibility Audit | `NFR-006`, `AC-013` | Deployed UI | Lighthouse / axe DevTools | Run audit on main screen | Contrast >= 4.5:1; keyboard focus & alt labels pass | `—` | `UNTESTED` | `—` |
| `TC-029` | HW Sim Panel UI | `FR-011`, `AC-018` | Frontend mounted | Mock telemetry + mode pills | Inspect panel & click Wokwi link | All 13 fields & 5 mode distinctions clearly rendered | `—` | `UNTESTED` | `—` |
| `TC-030` | Incognito Cloud Smoke | `NFR-003`, `AC-020` | Deployed URLs | Fresh incognito window | Run preset + upload + CSV export + Wokwi link | Zero `localhost` calls; all actions succeed | `—` | `UNTESTED` | `—` |
