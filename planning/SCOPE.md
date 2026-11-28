# Scope & Prioritization Matrix — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**MVP Feature Freeze:** December 14, 2026  
**Final Submission:** December 20, 2026 (9:00 PM PST)  
**Sprint Capacity Assumption:** ~60 engineering hours across 22 calendar days (Nov 28 – Dec 20, 2026)

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## Current MVP scope

The hackathon demonstration focuses on `li_ion_cell` and `pouch_battery` for quarantine and `metal_can` as a recycling candidate. A candidate can holds or quarantines under the current live policy. Labeled fixtures exercise 180° recycling. `pet_bottle`, `paper_cardboard`, `vape_device` and `powerbank` remain experimental outputs of the earlier graph. The full earlier seven-class plan below is retained for reference. The active scope is set by ADR-019. [Decision](DECISION_LOG.md#adr-019--focused-three-class-demonstration-and-qualification)

Demonstrate actual local ONNX measurements when an authorized model is installed, the offline Virtual Hardware Lab, persistent SQLite and CSV, and the separately labeled Wokwi firmware simulation. The physical bench remains documented with prior simulator evidence used for hardware verification. [Judge walkthrough](DEMO.md#current-judge-walkthrough)

---

## 1. Priority Tiers (P0–P3)

### P0: Mandatory, Submission-Critical Features (Never Cut)

| Feature ID | Feature | Effort | Dependencies | Judging Value | Complexity | Impact If Removed |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SCP-01` | Clean-room Git repo + Dockerized Python/React scaffold | 4h | None | Critical (Compliance) | Low | **Disqualification risk** under fresh-code rule. |
| `SCP-02` | Dataset curation + 7-class detector training + ONNX export (`<= 150 ms` CPU) | 10h | `SCP-01` | Critical (Technical 25%) | High | Prototype becomes fake/mock; fatal judge failure. |
| `SCP-03` | FastAPI `/inspect`, OpenCV Laplacian blur gate, Deterministic Safety FSM | 7h | `SCP-02` | Critical (Technical + Safety) | Medium | Core safety differentiation disappears. |
| `SCP-04` | SQLite append-only SHA-256 audit ledger (`/events`, `/metrics`) + avoided-risk calc | 5h | `SCP-03` | High (Impact 35% + Data integrity) | Low | Loses quantitative MRF insurance wedge & auditability. |
| `SCP-05` | React 19 + Vite + Recharts UI: webcam/upload view, bounding boxes, mode badges | 8h | `SCP-03` | Critical (Demo Clarity 15–20%) | Medium | Remote judges cannot test live AI easily. |
| `SCP-06` | Interactive Browser SVG Chute Digital Twin (`0°`/`90°`/`180°` + telemetry) | 4h | `SCP-05` | Critical (Feasibility 25%) | Low | Remote judges have no chute visualization without hardware. |
| `SCP-07` | Wokwi ESP32 Simulation (`wokwi/PyroGate/`): 8 scenarios, circuit, firmware, Hardware Sim dashboard panel, public URL | 8h | `SCP-03`, `SCP-05` | Critical (Mandatory requirement + Hardware credibility) | Medium | Violates Section 11 mandatory Wokwi deliverable. |
| `SCP-08` | Public Cloud Deployment (Vercel + Render/HF/Deployxa) + `/healthz` + `pytest` + `wokwi-cli` tests | 4h | `SCP-01..07` | Critical (Submission gate) | Medium | Broken/localhost demo fails remote judging. |
| `SCP-09` | 2–3 min Demo Video + Devpost Write-up + README with measured metrics | 4h | `SCP-08` | Critical (Eligibility gate) | Low | **Automatic ineligibility** without video/public repo. |

**Total P0 Effort:** ~54 hours (fits inside 60h budget with 6h buffer!).

### P1: Important Competitive Features

| Feature ID | Feature | Effort | Dependencies | Judging Value | Complexity | Impact If Removed |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SCP-10` | Physical ESP32/Arduino Uno + HC-SR04 + Servo chute rig over Chrome Web Serial + cardboard/acrylic Y-chute | 5h | `SCP-05`, `SCP-07` | High (Visceral video hook) | Medium | Ship Wokwi simulation + Browser Digital Twin cleanly; only loses physical benchtop video shot. |
| `SCP-11` | Live bidirectional Wokwi ESP32 ↔ Deployed Backend HTTPS polling sync (`/api/v1/device/command` & `/telemetry`) | 3h | `SCP-07`, `SCP-08` | High (End-to-end wow factor) | Medium | Wokwi runs independently in standalone interactive mode with identical command contract (disclosed clearly). |

### P2: Optional Enhancements (Keep If On Schedule by Dec 12)

| Feature ID | Feature | Effort | Dependencies | Judging Value | Complexity | Impact If Removed |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SCP-12` | Operator Quarantine Review Queue (`POST /quarantine/{id}/label`) + 1-click YOLO/JSONL export (AdaptionLabs hook) | 2.5h | `SCP-04`, `SCP-05` | Medium-High (Sponsor alignment) | Low | Minimal impact on core fire-interdiction score; worth keeping if time permits. |
| `SCP-13` | CSV Audit Ledger Export (`GET /api/v1/export/csv`) | 1h | `SCP-04` | Medium (Operator utility) | Low | Print/JSON table remains available. |

### P3: Future Development / Cut First If Behind Schedule

| Feature ID | Feature | Effort | Dependencies | Judging Value | Complexity | Impact If Removed |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SCP-14` | `[SIMULATED / MANUAL TEST INPUT]` thermal delta UI toggle | 1h | `SCP-03`, `SCP-05` | Low (Risk of confusion if mislabeled) | Low | **Cut First** if behind on Dec 12; zero rubric loss. |
| `SCP-15` | Multi-user RBAC / login authentication screen | 4h+ | `SCP-04` | Negative (Blocks Frictionless Judge Demo!) | Medium | **Do NOT build** for hackathon demo. |
| `SCP-16` | Inductive coil / X-ray sensor fusion for sealed black bags | Out of window | Hardware R&D | Low (Unfeasible in 22 days) | Very High | Document in future roadmap only. |

---

## 2. Explicit "Do Not Build" List (Anti-Scope-Creep Guardrails)

The engineering team and AI agents **MUST NOT** build any of the following during Arbiter Hacks V1:

1. **No Code Reuse from `EcoLoop` or `SmartDustBin`:** Do not copy `server.js`, `SocietyDashboard.jsx`, `MINC_best.keras`, or `Smart_Dust_Bin.ino` files directly.
2. **No High-Speed Robotic Belt Picker:** Do not attempt multi-axis inverse kinematics or 2–3 m/s conveyor tracking.
3. **No X-Ray / Bag Penetration Claims:** Never imply RGB cameras can see inside opaque black garbage bags.
4. **No Runtime LLM / Ollama / External Paid API Dependencies:** Zero `localhost:11434` calls, zero OpenAI/Gemini API keys required for `/inspect`, preventing rate-limit or credit failures during judging.
5. **No Login Wall Blocking Judges:** Judges must land directly on the working dashboard without creating an account.
6. **No Formatted PDF Report Generator:** Replace heavy PDF libraries with clean CSV/JSONL export.
7. **No Destructive Battery Testing:** Never puncture, heat, crush, or short-circuit real lithium batteries for photos or video.
8. **No Fake Hardware Telemetry:** Never display synthetic thermal values or Digital Twin animations as real physical sensor measurements.
