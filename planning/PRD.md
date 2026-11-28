# Product Requirements Document (PRD) — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Document Version:** 1.0  
**Status:** Baseline Approved for Implementation  
**Track:** Arbiter Hacks V1 — Rethinking Waste  

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Product Vision

Provide recycling drop-off operators and small-to-midsize Material Recovery Facilities (MRFs) with an affordable (<\$50 BOM), fail-safe optical intake gate that intercepts lithium-ion batteries and ignition hazards before compaction, enforces deterministic quarantine rules, and offers remote stakeholders a verifiable browser Digital Twin and interactive Wokwi ESP32 simulation.

---

## 2. Target Audience & User Personas

### Persona 1: MRF / Transfer-Station Shift Lead (`PER-01`)
- **Profile:** Operational supervisor overseeing intake hoppers and balers.
- **Pain Points:** Frequent small fires, rising insurance premiums, lack of shift-level proof of hazard interdiction.
- **Goals:** Immediate alarm visibility, low missed-battery rate, one-click CSV/audit log export.

### Persona 2: Campus / Apartment Drop-Off User (`PER-02`)
- **Profile:** Resident or student disposing of dry recyclables at a smart chute.
- **Pain Points:** Unsure whether vapes, old powerbanks, or loose cells belong in dry bins.
- **Goals:** Instant, self-explanatory visual/audio indication (`Green` = recycled, `Red` = quarantined) within 1 second.

### Persona 3: ML & Safety Maintainer (`PER-03`)
- **Profile:** Developer or reliability engineer tuning model thresholds and reviewing false positives.
- **Pain Points:** Shiny aluminum cans resembling cylindrical cells; cluttered backgrounds causing uncertain scores.
- **Goals:** Review quarantined snapshots in a queue, relabel edge cases, and export YOLO/JSONL batches for retraining.

### Persona 4: Remote Hackathon Judge (`PER-04`)
- **Profile:** Technical judge (AI infra, distributed systems, hardware, risk) evaluating via Devpost URL, GitHub, and 2–3 min video without physical hardware.
- **Pain Points:** Broken `localhost` links, opaque mock demos, inability to test embedded hardware remotely.
- **Goals:** Understand value in 3 seconds, run real ONNX inference via browser webcam/upload, verify safety edge cases, and test the live Wokwi ESP32 simulation.

---

## 3. Jobs to Be Done (JTBD)

- **JTBD-1:** *When* an item enters an open recycling chute, *I want* automated optical screening and physical diversion within milliseconds, *so that* hidden batteries never reach the compactor.
- **JTBD-2:** *When* an image is blurred or model confidence is ambiguous, *I want* the gate to hold or quarantine automatically, *so that* uncertainty never defaults to unsafe recycling.
- **JTBD-3:** *When* a remote judge or operator lacks physical hardware at their desk, *I want* an interactive browser Digital Twin and public Wokwi circuit simulation, *so that* firmware, sensor triggers, watchdog timeouts, and servo states can be tested live.

---

## 4. User Stories

| ID | Persona | Story | Priority |
| :--- | :--- | :--- | :--- |
| `US-001` | `PER-02` | As a drop-off user, I want the chute to open Green for clean PET bottles, metal cans, and cardboard, and slam Red to Quarantine for batteries/vapes so hazards are isolated automatically. | P0 |
| `US-002` | `PER-01` | As a shift lead, I want a live dashboard showing recent detections, bounding boxes, safety state, and cumulative avoided-risk metrics so I can monitor chute safety at a glance. | P0 |
| `US-003` | `PER-04` | As a remote judge, I want to upload test images or use my webcam on a deployed URL and watch a synchronized SVG Digital Twin actuate without plugging in hardware. | P0 |
| `US-004` | `PER-04` | As a remote judge, I want to open a public Wokwi ESP32 simulation link (and see live Hardware Simulation status on the dashboard) to test ultrasonic triggers, servo angles, E-Stop, and watchdog fail-safes. | P0 |
| `US-005` | `PER-01` | As a shift lead, I want every inspection persisted with a UTC timestamp, policy version, and SHA-256 event hash so incident records are verifiable. | P0 |
| `US-006` | `PER-03` | As an ML maintainer, I want a Quarantine Review Queue to confirm hazards or mark false positives and export YOLO/JSONL manifests for continuous training. | P2 |
| `US-007` | `PER-01` | As an operator, I want a physical hardware emergency stop button and Web Serial / ESP32 fallback so the gate halts safely during maintenance or faults. | P0 (Wokwi) / P1 (Physical) |
| `US-008` | `PER-04` | As a skeptical judge, I want clear labels separating Live AI Inference, Wokwi Simulation, Digital Twin, Physical Hardware, and Manual Test Inputs so nothing is misleading. | P0 |

---

## 5. User Journeys

### Journey A: Remote Judge End-to-End Evaluation (`PER-04`)
1. Judge opens deployed PyroGate URL → sees zero-clutter Command Center with mode badge (`LIVE AI INFERENCE` + `DIGITAL TWIN ACTIVE`).
2. Judge clicks a sample preset or uploads a photo of a `18650` cell / PET bottle (or enables webcam) → backend executes real ONNX inference and returns bounding boxes + deterministic decision (`DIVERT_QUARANTINE 0°` or `ALLOW_RECYCLE 180°`).
3. Judge uploads a blurred frame or triggers an uncertain confidence test → sees `RESCAN_HOLD (90°)` or `DIVERT_QUARANTINE (0°, UNCERTAIN_FAIL_SAFE)` rather than unsafe recycling.
4. Judge inspects the **Hardware Simulation** panel → clicks **"Open Interactive Hardware Simulation"** → opens public Wokwi ESP32 circuit, slides HC-SR04 distance `< 15 cm`, tests `Q`/`R`/`H`, presses Emergency Stop, and observes watchdog recovery.

### Journey B: Operator Quarantine Review (`PER-01` / `PER-03`)
1. Operator opens Quarantine Review Queue filtered to `DIVERT_QUARANTINE` events.
2. Inspects stored thumbnail, bounding box, and confidence score (e.g., shiny aluminum can flagged in `[0.35, 0.65)`).
3. Clicks **"Mark Safe (False Positive)"** or **"Confirm Hazard"** → record updates in SQLite.
4. Clicks **"Export JSONL"** → downloads structured training manifest.

---

## 6. Functional Requirements

| ID | Requirement | Measurable Acceptance Basis | Priority |
| :--- | :--- | :--- | :--- |
| `FR-001` | System shall accept RGB image frames via live browser webcam capture (`getUserMedia`) and manual file upload (`.jpg`, `.png`, `.webp`). | Valid upload or webcam capture triggers `/api/v1/inspect` and renders annotated result. | P0 |
| `FR-002` | Backend shall run CPU-based ONNX object detection across 7 canonical classes (`li_ion_cell`, `pouch_battery`, `vape_device`, `powerbank`, `pet_bottle`, `metal_can`, `paper_cardboard`). | Model loads at startup (`/healthz` reports `onnx_ready: true`) and returns class, bbox, and confidence. | P0 |
| `FR-003` | System shall compute OpenCV Laplacian blur variance before routing; frames with `blur_var < 80.0` shall deterministically return `RESCAN_HOLD` (`90°`). | Blurry test frame returns `decision="RESCAN_HOLD"`, `servo_deg=90`, `reason="BLUR_QUALITY_FAIL"`. | P0 |
| `FR-004` | Deterministic safety gate shall route any `HAZARD_CLASSES` detection with `conf >= 0.55` to `DIVERT_QUARANTINE` (`0°`), taking precedence over all recyclable detections. | Mixed frame with `pet_bottle (0.90)` and `li_ion_cell (0.60)` returns `DIVERT_QUARANTINE` (`0°`). | P0 |
| `FR-005` | Deterministic safety gate shall route any detection in uncertainty band `0.35 <= conf < 0.65` to `DIVERT_QUARANTINE` (`0°`, `UNCERTAIN_FAIL_SAFE`). | Frame with max detection `0.48` returns `DIVERT_QUARANTINE` (`0°`). | P0 |
| `FR-006` | Deterministic safety gate shall route frames with no hazards, no uncertain detections, and `RECYCLABLE_CLASSES` `conf >= 0.70` to `ALLOW_RECYCLE` (`180°`); `[0.65, 0.70)` or empty detections return `RESCAN_HOLD` (`90°`). | Clean `pet_bottle (0.85)` returns `ALLOW_RECYCLE`; `0.67` returns `RESCAN_HOLD`. | P0 |
| `FR-007` | Live continuous camera stream mode shall support 3-frame temporal voting where any 1 hazard frame triggers immediate quarantine, while `ALLOW_RECYCLE` requires >=2 of 3 consecutive clean frames. | Single hazard frame in 3-frame window interrupts clean stream into `DIVERT_QUARANTINE`. | P0 |
| `FR-008` | Backend shall persist every inspection event in SQLite with UTC ISO-8601 timestamp, policy version, latency, avoided-risk estimate, and SHA-256 hash linking payload + previous hash. | `GET /api/v1/events` returns paginated records with valid 64-char hex `sha256_hash`. | P0 |
| `FR-009` | Frontend shall render an interactive SVG Chute Digital Twin reflecting live servo angle (`0°`/`90°`/`180°`), LED state, and sensor status without hardware attached. | Twin angle updates within 200 ms of API inspection response. | P0 |
| `FR-010` | System shall provide a public Wokwi ESP32 simulation (`wokwi/PyroGate/`) implementing HC-SR04 trigger, servo diversion, Red/Green/Yellow LEDs, buzzer, E-Stop button, OLED status, and 2500 ms watchdog. | All 8 mandatory Wokwi scenarios (`STC-001..STC-008`) pass and public URL is accessible. | P0 |
| `FR-011` | Frontend shall include a dedicated **Hardware Simulation** section showing mode badges, public Wokwi link, last command, servo angle, sensor distance, watchdog, E-Stop, and telemetry state. | Panel clearly distinguishes `LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, and `MANUAL TEST INPUT`. | P0 |
| `FR-012` | Backend shall expose `/api/v1/device/command` and `/api/v1/device/telemetry` so Wokwi ESP32 (via Wi-Fi `Wokwi-GUEST` HTTPS) or physical devices can poll valid non-expired commands and report state. | Wokwi ESP32 fetches queued command and posts telemetry update visible on dashboard (or falls back cleanly to standalone mode). | P0 |
| `FR-013` | Physical hardware bridge shall support Chrome Web Serial (`115200` baud) sending `Q`/`R`/`H` commands to Arduino Uno / ESP32 and auto-fallback to Digital Twin on disconnect. | Unplugging USB triggers caught error banner and activates Digital Twin seamlessly. | P1 |
| `FR-014` | Dashboard shall display aggregate metrics (`GET /api/v1/metrics`): total scanned, hazards interdicted, purity %, P95 latency, and estimated MRF insurance savings (`$8-$40/t` model). | Metrics update dynamically after each `/inspect` call. | P0 |
| `FR-015` | Operator Quarantine Review Queue shall allow ground-truth labeling (`POST /api/v1/quarantine/{id}/label`) and 1-click YOLO/JSONL export (`GET /api/v1/export/jsonl`) plus CSV export (`GET /api/v1/export/csv`). | Labeled event updates SQLite and appears in downloaded `.jsonl` and `.csv`. | P2 |
| `FR-016` | System may provide an explicitly labeled `[SIMULATED / MANUAL TEST INPUT]` thermal delta control (`thermal_delta_c >= 18.0` → `DIVERT_QUARANTINE`) when no physical IR sensor is connected. | UI renders explicit simulated badge; omitting field defaults to `0.0`. | P3 |

---

## 7. Non-Functional Requirements

| ID | Category | Requirement | Target |
| :--- | :--- | :--- | :--- |
| `NFR-001` | Performance | End-to-end CPU inference + safety FSM latency (640x480 JPEG) | P95 <= 150 ms |
| `NFR-002` | Reliability | Fail-safe default on corrupt input, inference error, or comm loss | 0 unsafe `ALLOW_RECYCLE` actuations |
| `NFR-003` | Availability | Deployed frontend & containerized backend accessible via public HTTPS without `localhost` | 100% public judge access |
| `NFR-004` | Security | Parameterized SQL queries, strict file MIME/size validation (`<= 5 MB`), CORS allowlist | 0 SQLi/XSS vulnerabilities |
| `NFR-005` | Usability | Judge comprehension of core workflow on landing screen | <= 5 seconds visual clarity |
| `NFR-006` | Accessibility | WCAG AA color contrast (`>= 4.5:1`), keyboard navigation, non-color status text/icons | Verified via Lighthouse/axe |
| `NFR-007` | Maintainability | Clean-room MIT/Apache-compliant codebase with automated `pytest` and `wokwi-cli` suites | >= 80% backend safety logic coverage |
| `NFR-008` | Hardware Safety | Firmware watchdog timeout returns gate to `90°` Closed; physical E-Stop latches until explicit reset | Watchdog <= 2500 ms |

---

## 8. Business, Accessibility, Constraints & Edge Cases

- **Business Requirements:** Demonstrate quantified MRF unit economics (\$8–\$40/t insurance surcharge context) without inventing unverified market sizes or fake customer contracts.
- **Accessibility Requirements:** Colorblind-safe industrial indicators—every Red/Green/Yellow state pairs color with explicit text badges (`QUARANTINE`, `RECYCLE`, `HOLD`), iconography, and servo degree readout (`0°`/`90°`/`180°`).
- **Product Constraints:** \$0–\$20 cash budget, free-tier cloud hosting, CPU-only inference, 22-day schedule (~60 engineering hours), strict clean-room codebase.
- **Key Edge Cases:** Zero-byte/non-image uploads (HTTP 400/422), missing `thermal_delta_c` (default `0.0`), mixed hazard + recyclable in one frame (hazard wins), shiny aluminum can misread (quarantine + operator relabel), Wokwi public gateway offline (standalone simulation mode), Web Serial unsupported browser (Firefox/Safari gracefully shows Digital Twin + Wokwi mode).

---

## 9. Scope Boundaries (MVP vs. Future)

- **MVP Scope (P0 + P1):** Clean-room repo, 7-class ONNX detector, FastAPI + SQLite + SHA-256 ledger, Deterministic Safety Gate, React/Vite/Recharts UI + SVG Digital Twin + Hardware Simulation panel, public Wokwi ESP32 simulation (all 8 scenarios), Docker + cloud deployment, 2–3 min demo video. Optional P1 physical ESP32/Uno benchtop rig.
- **Future Scope (P3+):** Inductive/eddy-current coil sensor fusion for opaque bags, physical MLX90640 IR array integration, pneumatic industrial actuator driver, multi-chute fleet RBAC & cloud PostgreSQL sync.
