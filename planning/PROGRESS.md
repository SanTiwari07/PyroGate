# Project Progress Dashboard — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## V0.5 guided product demonstration · 2026-11-28

The guided client runs from landing through inspection report. History, source-aware CSV, model research and hardware controls remain accessible from separate routes. Server-side execution records preserve the inspection decision, command correlation and controller receipt through refresh and restart. The default automatic mode uses the local controller when an authenticated connected Wokwi session is unavailable.

Functional ONNX, responsive browser and virtual-controller gates passed. Wokwi coverage is partial, including a fresh boot and a real battery upload matched through the guided report. The source-only release gate remains independent of model qualification and physical testing. [Evidence and case outcomes](../wokwi/PyroGate/evidence/v05-guided-verification.md)


**Last Updated:** 2026-11-28  
**Current Phase:** Integrated educational demonstration verified on `main`.

**Current Milestone:** The focused demonstration covers cylindrical cells, pouch batteries and metal cans. The existing experimental graph runs locally with full detection reporting and quarantine-or-hold uploads. Offline startup, CSV and the virtual hardware workflow passed regression. Fresh model qualification and weight redistribution remain open. [Current checkpoint](PROTOTYPE_STATUS.md) · [Completion matrix](COMPLETION_STATUS.md)

---

## 1. Overall Subsystem Status

| Subsystem | Status | Completion | Evidence / Current State |
| :--- | :--- | :--- | :--- |
| **Planning Knowledge Base** | `COMPLETED (42/42)` | 100% | All 42 Markdown documents authored and cross-audited in `planning/`. |
| **Hackathon Compliance & Registration** | `PENDING VERIFICATION` | 20% | Public listings audited; logged-in Devpost Rules/Prizes/Judging tabs pending (`OQ-001..003`). |
| **AI/ML & Dataset** | `EXPERIMENTAL ONNX VERIFIED` | — | Run 2 epoch 3 scored 87.78% aggregate hazard recall, 15.79% vape recall and 20.00% powerbank recall on the grouped internal holdout. Release gates remain open. [Evaluation](../ml/INDEPENDENT_EVALUATION.md) |
| **Backend & Safety FSM** | `DEVICE BROKER TESTED` | — | Authenticated fixture delivery, telemetry, and status tested. Streaming stays deferred. |
| **Frontend & Digital Twin** | `CONSOLE TESTED` | — | Edge fixtures, real experimental ONNX, Connected Wokwi and the offline Virtual Hardware Lab verified. |
| **Wokwi ESP32 Simulation** | `CONNECTED VERIFIED` | — | Live model and fixture commands verified. Connected reboot registered a fresh boot at 90°, rejected the retired boot and acknowledged a new fixture. [Reboot evidence](../wokwi/PyroGate/evidence/connected-verification.md#connected-esp32-reboot--2026-11-28) |
| **Physical Hardware Rig (P1)** | `PLAN VERIFIED` | — | Proposed wiring, assembly, estimate and acceptance plan. Construction remains pending. [Bench plan](PHYSICAL_HARDWARE_DEPLOYMENT.md) |
| **Testing & Benchmarks** | `INTEGRATED REGRESSION TESTED` | — | 55 backend, 14 ML and 11 browser cases passed across compatible profiles. The frontend build, cached launcher, native controller and lint passed. [Demo checkpoint](PROTOTYPE_STATUS.md#v04-demonstration-preview--2026-11-28) |
| **Cloud Deployment** | `NOT STARTED` | 0% | Vercel + HF Spaces/Deployxa strategy defined (`TASK-017`). |
| **Demo Video & Submission** | `NOT STARTED` | 0% | Script & checklist ready (`DEMO.md`, `SUBMISSION_CHECKLIST.md`). |

---

## 2. Completed, Pending & Blocked Items

- **Completed:** Workspace inspection, 22-page `PyroGate.pdf` forensic audit, external web verification of Arbiter Hacks V1, National Academies/CPCB stats, dataset licenses, YOLOv8 licensing, and Wokwi ESP32/CLI capabilities; creation of all 42 planning docs.
- **Blocked / Human Action Required:**
  - `GATE-001` (`OQ-001..003`): Confirm Devpost portal Rules/Prizes/Judging tabs behind Cloudflare.
- **Known Bugs (In Original PDF — Resolved in Planning):** Loop-order hazard bypass, `[0.65, 0.70)` deadzone, blur `422` vs `90°` mismatch, `vape`/`vape_device` mismatch, ESP32 SPI flash pin overlap (`GPIO 6–11`), watchdog `2s` vs `2500 ms` mismatch, deadline timezone error (`9:00 PM PST != 23:59 UTC`).
- **Release scope:** The V0.1 demonstration uses a deterministic policy and labeled fixtures. See [V0.1 checkpoint](PROTOTYPE_STATUS.md).
