# PyroGate engineering planning and historical record

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Target Event:** Arbiter Hacks V1 — Rethinking Waste Track ([https://arbiter-hacks-v1.devpost.com/](https://arbiter-hacks-v1.devpost.com/))  
**Project Status:** Planning Phase Complete — Ready for Human Review & Implementation Kickoff  
**Submission Deadline:** December 20, 2026 at 9:00 PM PST (December 21, 2026 at 05:00 UTC / 10:30 AM IST)  
**MVP Feature Freeze:** December 14, 2026  

> Start with the [current documentation index](../docs/README.md) and [verified checkpoint](PROTOTYPE_STATUS.md). Planning targets and proposed deployments are not proof of implemented behavior. Compliance records are retained for provenance.

---

## 1. Project Introduction

**PyroGate** is a low-cost (<$50 target BOM) edge-AI optical chute gate and deterministic safety controller designed to detect hidden lithium-ion batteries, lithium-polymer pouch cells, disposable vapes, and powerbanks at recycling intake chutes before compaction, and deterministically divert them into fire-safe quarantine.

To ensure remote hackathon judges can evaluate both the real computer-vision pipeline and embedded hardware control without physical lab equipment, PyroGate includes three demonstration tiers:

1. **P0 — Live AI + Cloud Web Dashboard & Browser Digital Twin:** Real CPU-based ONNX object detection on RGB images/video frames paired with an interactive SVG chute twin.
2. **P0 — Interactive Wokwi Hardware Simulation:** Public, browser-accessible ESP32 circuit simulation ([Wokwi](https://wokwi.com/)) modeling ultrasonic drop sensing, servo diversion, status LEDs, hazard buzzer, OLED telemetry, emergency stop, and watchdog fail-safe recovery.
3. **P1 — Optional Physical Benchtop Prototype:** Inert-object demonstration using an ESP32 or Arduino Uno, HC-SR04 ultrasonic sensor, and SG90/MG995 servo rig.

---

## 2. Historical planning baseline

| Dimension | Status | Notes |
| :--- | :--- | :--- |
| **Application Code** | NOT STARTED | Clean-room repository required; no application code written during planning phase. |
| **Planning Knowledge Base** | COMPLETE (42 Docs) | All 42 specifications, contracts, risk registers, and Wokwi plans authored and audited. |
| **Dataset & ML Model** | NOT STARTED | Day 1–5 priority; battery/TACO datasets to be acquired and benchmarked. |
| **Wokwi Simulation** | DESIGNED | Circuit, GPIO mapping, firmware state machine, and 8 test scenarios specified. |
| **Hackathon Registration** | UNVERIFIED | Team must confirm exact Devpost Rules/Prizes tabs upon login (see [OPEN_QUESTIONS.md](./OPEN_QUESTIONS.md)). |

---

## 3. Source-of-Truth Hierarchy

When resolving conflicts during implementation, follow this strict precedence order:

1. **Official Arbiter Hacks V1 Devpost Rules & Organizer Announcements** (authoritative for compliance, eligibility, deadlines, and rubrics).
2. **Architecture Decision Records** ([DECISION_LOG.md](./DECISION_LOG.md)) — authoritative for resolved contradictions from `PyroGate.pdf`.
3. **Canonical Technical Contracts** ([API_SPECIFICATION.md](./API_SPECIFICATION.md), [DATABASE.md](./DATABASE.md), [SAFETY_AND_SECURITY.md](./SAFETY_AND_SECURITY.md), [FIRMWARE.md](./FIRMWARE.md)).
4. **Product & Scope Baselines** ([PRD.md](./PRD.md), [SRS.md](./SRS.md), [SCOPE.md](./SCOPE.md)).
5. **Primary Source PDF** ([../PyroGate.pdf](../docs/archive/PyroGate.pdf)) — treated as initial research input; where errors or contradictions were found in the PDF, the updated specifications in `planning/` take precedence.

---

## 4. Recommended Reading Order

1. **New Developers & AI Coding Agents:** Start here (`README.md`) → [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) → [ARCHITECTURE.md](./ARCHITECTURE.md) → [DECISION_LOG.md](./DECISION_LOG.md) → [AGENT_INSTRUCTIONS.md](./AGENT_INSTRUCTIONS.md).
2. **Product & Hackathon Leads:** [HACKATHON_CONDITIONS.md](./HACKATHON_CONDITIONS.md) → [HACKATHON_COMPLIANCE.md](./HACKATHON_COMPLIANCE.md) → [PRD.md](./PRD.md) → [SCOPE.md](./SCOPE.md) → [SUBMISSION_CHECKLIST.md](./SUBMISSION_CHECKLIST.md).
3. **Backend & Safety Engineers:** [SRS.md](./SRS.md) → [SAFETY_AND_SECURITY.md](./SAFETY_AND_SECURITY.md) → [API_SPECIFICATION.md](./API_SPECIFICATION.md) → [DATABASE.md](./DATABASE.md) → [BACKEND.md](./BACKEND.md).
4. **AI/ML Engineers:** [AI_ML.md](./AI_ML.md) → [DATASET.md](./DATASET.md) → [TESTING.md](./TESTING.md).
5. **Frontend & UX Engineers:** [DESIGN.md](./DESIGN.md) → [FRONTEND.md](./FRONTEND.md).
6. **Embedded & Wokwi Engineers:** [HARDWARE.md](./HARDWARE.md) → [WOKWI_SIMULATION.md](./WOKWI_SIMULATION.md) → [FIRMWARE.md](./FIRMWARE.md) → [SIMULATION_TESTING.md](./SIMULATION_TESTING.md).
7. **Execution Leads:** [IMPLEMENTATION.md](./IMPLEMENTATION.md) → [ROADMAP.md](./ROADMAP.md) → [TASKS.md](./TASKS.md) → [ACCEPTANCE_CRITERIA.md](./ACCEPTANCE_CRITERIA.md).

---

## 5. Complete Documentation Index (42 Documents)

### A. Project and Product Documentation

| # | Document | Purpose |
| :--- | :--- | :--- |
| 1 | [README.md](./README.md) | Master navigation index, source hierarchy, blockers, and agent onboarding. |
| 2 | [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) | Executive summary, vision, differentiation, hardware/software overview, and metrics. |
| 3 | [PROBLEM_STATEMENT.md](./PROBLEM_STATEMENT.md) | Official track prompt vs. PyroGate industrial fire-risk problem definition and root causes. |
| 4 | [PRD.md](./PRD.md) | Personas, user stories (`US-*`), functional (`FR-*`) & non-functional (`NFR-*`) requirements. |
| 5 | [SRS.md](./SRS.md) | System boundaries, interfaces, deterministic behavior, error handling, and constraints. |
| 6 | [SCOPE.md](./SCOPE.md) | P0–P3 prioritization, effort/value matrix, cut rules, and explicit non-goals. |

### B. Hackathon Intelligence and Compliance

| # | Document | Purpose |
| :--- | :--- | :--- |
| 7 | [HACKATHON_CONDITIONS.md](./HACKATHON_CONDITIONS.md) | A-to-Z verified intelligence on Arbiter Hacks V1 rules, dates, prizes, and open questions. |
| 8 | [HACKATHON_COMPLIANCE.md](./HACKATHON_COMPLIANCE.md) | Rule-by-rule compliance matrix (`HC-*`) and clean-room strategy vs. old repositories. |
| 9 | [JUDGING_STRATEGY.md](./JUDGING_STRATEGY.md) | Judge domain mapping, feature-to-rubric alignment, Q&A defense, and winnability model. |
| 10 | [COMPETITOR_ANALYSIS.md](./COMPETITOR_ANALYSIS.md) | Commercial MRF systems, smart bins, and Devpost waste winners comparison. |

### C. Technical Architecture and Design

| # | Document | Purpose |
| :--- | :--- | :--- |
| 11 | [ARCHITECTURE.md](./ARCHITECTURE.md) | End-to-end Mermaid system diagrams, state machines, trust boundaries, and data flows. |
| 12 | [TECH_STACK.md](./TECH_STACK.md) | Technology selection, versions, license audit (including AGPL vs. Apache-2.0), and trade-offs. |
| 13 | [DESIGN.md](./DESIGN.md) | Industrial UI/UX philosophy, color system, typography, layouts, and state visuals. |
| 14 | [FRONTEND.md](./FRONTEND.md) | React/Vite routing, component hierarchy, camera/upload, Digital Twin, and Wokwi UI panel. |
| 15 | [BACKEND.md](./BACKEND.md) | FastAPI service modules, ONNX runner, safety gate, device command broker, and concurrency. |
| 16 | [DATABASE.md](./DATABASE.md) | SQLite schema, Mermaid ER diagram, indexing, retention, and SHA-256 hash-chain limits. |
| 17 | [API_SPECIFICATION.md](./API_SPECIFICATION.md) | Complete REST (`API-*`) and hardware/twin message contracts with validation and error schemas. |

### D. AI/ML, Hardware, Wokwi, and Safety Engineering

| # | Document | Purpose |
| :--- | :--- | :--- |
| 18 | [AI_ML.md](./AI_ML.md) | Detector selection, 7-class taxonomy, ONNX CPU optimization, thresholds, and OOD handling. |
| 19 | [DATASET.md](./DATASET.md) | Public dataset sources, licenses, safe prop collection rules, splits, and leakage controls. |
| 20 | [HARDWARE.md](./HARDWARE.md) | Physical BOM, electrical wiring, 3.3V/5V level safety, enclosure, and prototype limits. |
| 21 | [WOKWI_SIMULATION.md](./WOKWI_SIMULATION.md) | ESP32 Wokwi circuit design, Wi-Fi/HTTPS gateway architecture, 8 scenarios, and sharing plan. |
| 22 | [FIRMWARE.md](./FIRMWARE.md) | Shared firmware core, ESP32/Uno HAL, non-blocking servo/sonar, watchdog, and E-stop logic. |
| 23 | [SAFETY_AND_SECURITY.md](./SAFETY_AND_SECURITY.md) | Threat model, FMEA safety policy, deterministic fail-safes, input validation, and disclaimers. |

### E. Implementation and Project Management

| # | Document | Purpose |
| :--- | :--- | :--- |
| 24 | [IMPLEMENTATION.md](./IMPLEMENTATION.md) | Step-by-step execution guide (`TASK-*`) across all engineering phases for humans and agents. |
| 25 | [ROADMAP.md](./ROADMAP.md) | 22-day schedule (Nov 28 – Dec 20, 2026), critical path, Dec 14 freeze, and buffers. |
| 26 | [TASKS.md](./TASKS.md) | Trackable Markdown backlog with statuses, owners, dependencies, and effort estimates. |
| 27 | [ACCEPTANCE_CRITERIA.md](./ACCEPTANCE_CRITERIA.md) | Measurable Definition of Done (`AC-*`) mapped to PRD, SRS, and test cases. |
| 28 | [AGENT_INSTRUCTIONS.md](./AGENT_INSTRUCTIONS.md) | Multi-agent roles, file ownership, closed-loop workflow, and escalation rules. |

### F. Testing, Reliability, and Deployment

| # | Document | Purpose |
| :--- | :--- | :--- |
| 29 | [TESTING.md](./TESTING.md) | Software, API, ML evaluation, security, and failure-injection test cases (`TC-*`). |
| 30 | [SIMULATION_TESTING.md](./SIMULATION_TESTING.md) | Wokwi CLI automation scenarios (`STC-*`), hardware fault tests, and evidence protocol. |
| 31 | [RISK_ANALYSIS.md](./RISK_ANALYSIS.md) | FMEA risk register (`RISK-*`) with RPN scoring, early warnings, and fallbacks. |
| 32 | [DEPLOYMENT.md](./DEPLOYMENT.md) | Docker, Vercel/Render/HF/Deployxa hosting, HTTPS/CORS, cold starts, and rollback. |

### G. Business, Presentation, and Submission

| # | Document | Purpose |
| :--- | :--- | :--- |
| 33 | [BUSINESS_MODEL.md](./BUSINESS_MODEL.md) | Target buyers, unit economics, SaaS pricing model, and clearly labeled assumptions. |
| 34 | [BUDGET.md](./BUDGET.md) | Hardware BOM vs. cloud/software/dev costs across minimum, expected, and max tiers. |
| 35 | [DEMO.md](./DEMO.md) | Live demo flow, 30s/60s pitches, 2–3 min video script, Wokwi demo, and judge Q&A. |
| 36 | [SUBMISSION_CHECKLIST.md](./SUBMISSION_CHECKLIST.md) | Mandatory Devpost deliverables, clean-room proof, and pre-submission verification. |

### H. Documentation, Evidence, and Maintenance

| # | Document | Purpose |
| :--- | :--- | :--- |
| 37 | [RESEARCH.md](./RESEARCH.md) | Synthesized industry, academic, dataset, and competitor findings with verification tags. |
| 38 | [REFERENCES.md](./REFERENCES.md) | Centralized source register (`SRC-*`) with URLs, PDF pages, and credibility ratings. |
| 39 | [DECISION_LOG.md](./DECISION_LOG.md) | Architecture Decision Records (`ADR-*`) resolving PDF contradictions and design choices. |
| 40 | [OPEN_QUESTIONS.md](./OPEN_QUESTIONS.md) | Unverified rules, technical uncertainties, and questions requiring organizer/human action. |
| 41 | [PROGRESS.md](./PROGRESS.md) | Evidence-based live progress dashboard across subsystems. |
| 42 | [CHANGELOG.md](./CHANGELOG.md) | Chronological record of planning, requirement, and architecture changes. |

---

## 6. Important Decisions & Contradictions Resolved

Audit of `PyroGate.pdf` and primary sources identified several critical contradictions that are formally resolved in [DECISION_LOG.md](./DECISION_LOG.md):

1. **Deadline Timezone Correction (ADR-001):** `PyroGate.pdf` incorrectly paired `Dec 20, 2026 at 9:00 PM PST` with `23:59 UTC`. Verified Devpost time `9:00 PM PST` equals **December 21, 2026 at 05:00 UTC (10:30 AM IST)**.
2. **Safety Gate Ambiguity & Loop Bug Fix (ADR-002):** Fixed `PyroGate.pdf` p.12 Python logic where detection iteration order could allow a clean item to bypass a lower-confidence hazard, fixed the undocumented `[0.65, 0.70)` confidence deadzone, and aligned blur failure to return `RESCAN_HOLD` (`90°`) cleanly.
3. **Canonical Class Taxonomy (ADR-003):** Standardized `vape` vs. `vape_device` to `vape_device` across all 7 classes.
4. **ESP32 Selection & GPIO Remapping (ADR-004):** Selected ESP32 DevKitC v4 over Arduino Uno for Wokwi Wi-Fi/HTTPS capability (`Wokwi-GUEST`) and remapped pins away from ESP32 SPI flash pins (`GPIO 6–11`) used in the PDF's Uno sketch.
5. **Watchdog Timeout Alignment (ADR-006):** Standardized firmware watchdog timeout at `2500 ms` (resolving PDF `2s` prose vs. `2500 ms` code mismatch).
6. **Detector Licensing Audit (ADR-007):** Documented Ultralytics YOLOv8 AGPL-3.0 implications vs. Apache-2.0 YOLOX-nano/RT-DETR so the repository license never violates upstream terms.

---

## 7. Historical planning questions

1. **OQ-001 / OQ-002 (CRITICAL):** Log into [https://arbiter-hacks-v1.devpost.com/](https://arbiter-hacks-v1.devpost.com/) (blocked from automated scraping by Cloudflare) to verify the exact **Rules**, **Prizes**, and **Judging** tabs—specifically why Theme Track rubric weights appeared as 35%+25%+25%+20% = 105% in indexed summaries.
2. **OQ-004 (HIGH):** The [team roster](OPEN_QUESTIONS.md) is confirmed. Verify participant eligibility, availability, and physical hardware access.
3. **OQ-006 (HIGH):** Verify `Deployxa` and `AdaptionLabs` credit activation requirements in the Devpost portal before Day 5 so deployment and active-learning integrations align with any sponsor instructions.
4. **OQ-007 (CRITICAL):** Confirm model license choice (`ADR-007`: AGPL-3.0 public repo with YOLOv8n vs. MIT repo with Apache-2.0 YOLOX-nano/RT-DETR) before Day 2 model training begins.

---

## 8. Instructions for Developers and AI Coding Agents

1. **Clean-Room Mandate:** Never copy, fork, or commit files from `EcoLoop` or `SmartDustBin` into the PyroGate repository. Write 100% original code created within the hackathon window.
2. **Read Before Writing:** Every agent or developer must read [AGENT_INSTRUCTIONS.md](./AGENT_INSTRUCTIONS.md) and the canonical spec files for their subsystem before creating source files.
3. **Contract Freeze Discipline:** Do not alter API routes, JSON keys, SQLite columns, detection class names, safety thresholds, or GPIO pins without updating the canonical spec and logging an `ADR` in [DECISION_LOG.md](./DECISION_LOG.md).
4. **No Fabricated Evidence:** Never report simulated telemetry as real sensor output, never mark tasks `TESTED`/`COMPLETED` without real test execution logs, and never fabricate ML benchmarks.
5. **Documentation Maintenance:** Update [PROGRESS.md](./PROGRESS.md), [TASKS.md](./TASKS.md), and [CHANGELOG.md](./CHANGELOG.md) whenever milestones, interfaces, or requirements change.
