# Acceptance Criteria (Definition of Done) — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


No feature or task may be marked `COMPLETED` solely because code compiles. Every subsystem must satisfy the measurable conditions below.

| AC ID | Subsystem | Mapped PRD/SRS | Mapped Tests | Measurable Acceptance Condition |
| :--- | :--- | :--- | :--- | :--- |
| `AC-001` | Clean-Room Repo | `HC-001`, `HC-002` | Manual audit | Fresh Git repo created >= Nov 28, 2026; zero files copied from `EcoLoop`/`SmartDustBin`; valid `LICENSE` & `THIRD_PARTY_NOTICES.md`. |
| `AC-002` | Tooling & Env | `NFR-007` | CLI checks | `pytest`, `npm run build`, `arduino-cli compile`, and `wokwi-cli` execute cleanly in documented setup. |
| `AC-003` | Dataset Quality | `FR-002` | `TC-016` | `data/MANIFEST.json` lists licenses & URLs; 0 image hash overlaps across train/val/test; all 7 canonical class IDs present. |
| `AC-004` | AI/ML Accuracy | `FR-002` | `TC-017` | Quantitative evaluation script prints real measured Precision, Recall, F1, and mAP50 on holdout split (target >=80% hazard recall). |
| `AC-005` | CPU Inference Latency | `NFR-001` | `TC-024` | 100 consecutive `640x480` frames complete with P95 latency `<= 150 ms` and stable RSS memory on CPU-only runtime. |
| `AC-006` | Quality & Input Gate | `FR-003`, `NFR-004` | `TC-001..005` | Zero-byte/non-image/>5MB payloads return HTTP `400`/`413`/`422`; valid frame with `blur_var < 80.0` returns `RESCAN_HOLD` (`90°`). |
| `AC-007` | Deterministic Safety FSM | `FR-004..007`, `NFR-002` | `TC-006..010` | 100% pass rate on hazard-first precedence, `[0.35, 0.65)` quarantine, `[0.65, 0.70)` hold, `>= 0.70` clean recycle, and 3-frame voting. |
| `AC-008` | Audit Ledger & Export | `FR-008`, `FR-015` | `TC-011..015`, `TC-022` | Every inspection persists valid `SHA-256` hash chain; SQLi payloads fail safely; CSV & YOLO/JSONL exports match stored records. |
| `AC-009` | API Readiness | `NFR-003` | `TC-018..021` | `/healthz` reports `onnx_ready: true`, `db_ready: true`; OpenAPI schema matches `API_SPECIFICATION.md` 100%. |
| `AC-010` | Device Broker | `FR-012` | `TC-023` | `GET /api/v1/device/command` serves monotonic `seq` + `ttl_ms=2000`; `POST /telemetry` updates latest device snapshot. |
| `AC-011` | Frontend Inspection | `FR-001`, `NFR-005` | `TC-025` | Sample presets, file upload, and `getUserMedia()` webcam render bounding boxes and decision banners without runtime errors. |
| `AC-012` | Digital Twin | `FR-009` | `TC-026` | SVG baffle rotates cleanly to `0°`, `90°`, `180°` matching API decision within `200 ms`; works offline from physical hardware. |
| `AC-013` | Accessibility & Resp. | `NFR-006` | `TC-027..028` | Clean layout at `1280px` and `375px`; contrast >= 4.5:1; every color state has text + degree label; `Vitest` passes. |
| `AC-014` | Shared C++ Policy | `NFR-008` | `STC-001..008` | Compiles for ESP32 without warnings; enforces E-Stop latch, TTL/seq validation, and 2500 ms watchdog. |
| `AC-015` | Wokwi Circuit & Sync | `FR-010`, `FR-012` | `STC-009..012` | All 10 Wokwi components wired properly; public Wokwi URL runs in anonymous browser; HTTPS sync or disclosed standalone fallback works. |
| `AC-016` | Wokwi 8 Scenarios | `FR-010`, §11.6 | `STC-001..008` | Idle, Clean, Hazard, Uncertain, Comm Fail/Watchdog, E-Stop, Invalid Cmd, and Recovery all pass with captured evidence. |
| `AC-017` | Wokwi CLI Regression | `NFR-007` | `STC-001..008` | `wokwi-cli --scenario` logs and screenshots archived in `wokwi/PyroGate/evidence/`. |
| `AC-018` | Hardware Sim UI Panel | `FR-011`, §11.7 | `TC-029` | Dashboard displays all 13 required fields, explicit mode badges (`LIVE AI`/`WOKWI`/`DIGITAL TWIN`/`PHYSICAL`/`MANUAL`), and Wokwi link. |
| `AC-019` | Security & Audits | `NFR-004` | `TC-022`, `TC-030` | `pip-audit`/`npm audit` show no critical unmitigated flaws; zero secrets in repo; rate limiter tested. |
| `AC-020` | Cloud Deployment | `NFR-003` | `TC-030` | Public Vercel + backend HTTPS URLs pass incognito E2E smoke test with zero `localhost` references. |
| `AC-021` | Demo Readiness | `HC-007` | Rehearsal | <=3:00 YouTube/Vimeo video shows live AI, Digital Twin, and Wokwi ESP32 scenarios with honest telemetry labels. |
| `AC-022` | Hackathon Submission | `HC-001..014` | Checklist | All `SUBMISSION_CHECKLIST.md` gates checked and Devpost submission confirmed before deadline. |
| `AC-023` | Optional Physical Rig (P1) | `FR-013` | `TC-014` | If built: inert bottle/dummy battery tests over Web Serial actuate physical servo and auto-fallback to Digital Twin on USB unplug. |
