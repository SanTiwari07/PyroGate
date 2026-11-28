# Project Progress Dashboard — PyroGate

**Last Updated:** 2026-11-28  
**Current Phase:** V0.2 dataset acquisition & V0.3 live hardware verified (`main`)  
**Current Milestone:** V0.1 (`v0.1.0`) published; V0.3 live Connected Wokwi fixture routes verified; V0.2 seven-class dataset/model and Phase D integration in progress. [Evidence](../wokwi/PyroGate/evidence/connected-verification.md)

---

## 1. Overall Subsystem Status

| Subsystem | Status | Completion | Evidence / Current State |
| :--- | :--- | :--- | :--- |
| **Planning Knowledge Base** | `COMPLETED (42/42)` | 100% | All 42 Markdown documents authored and cross-audited in `planning/`. |
| **Hackathon Compliance & Registration** | `PENDING VERIFICATION` | 20% | Public listings audited; logged-in Devpost Rules/Prizes/Judging tabs pending (`OQ-001..003`). |
| **AI/ML & Dataset** | `EXPERIMENTAL ONNX VERIFIED` | — | Frozen E2 reached 89.24% on historical test and 0% on 42 external terminal-view cylinders. Prerelease remains gated. New source acquisition and seven-class coverage remain open. |
| **Backend & Safety FSM** | `DEVICE BROKER TESTED` | — | Authenticated fixture delivery, telemetry, and status tested. Streaming stays deferred. |
| **Frontend & Digital Twin** | `CONSOLE TESTED` | — | Edge regressions passed. Connected panel showed disconnected during the actual gateway outage and rendered injected reports in browser tests. |
| **Wokwi ESP32 Simulation** | `STANDALONE VERIFIED` | — | Both builds compile. Connected firmware boot, watchdog, and E-stop verified in Wokwi. The public gateway blocked command and telemetry exchange. CLI needs a token. |
| **Physical Hardware Rig (P1)** | `NOT STARTED` | 0% | Optional inert benchtop rig (`TASK-012`). |
| **Testing & Benchmarks** | `HARDWARE REGRESSION TESTED` | — | 43 backend tests, eight browser tests, frontend build, native controller checks, ESP32 builds, and circuit lint passed. |
| **Cloud Deployment** | `NOT STARTED` | 0% | Vercel + HF Spaces/Deployxa strategy defined (`TASK-017`). |
| **Demo Video & Submission** | `NOT STARTED` | 0% | Script & checklist ready (`DEMO.md`, `SUBMISSION_CHECKLIST.md`). |

---

## 2. Completed, Pending & Blocked Items

- **Completed:** Workspace inspection, 22-page `PyroGate.pdf` forensic audit, external web verification of Arbiter Hacks V1, National Academies/CPCB stats, dataset licenses, YOLOv8 licensing, and Wokwi ESP32/CLI capabilities; creation of all 42 planning docs.
- **Blocked / Human Action Required:**
  - `GATE-001` (`OQ-001..003`): Confirm Devpost portal Rules/Prizes/Judging tabs behind Cloudflare.
- **Known Bugs (In Original PDF — Resolved in Planning):** Loop-order hazard bypass, `[0.65, 0.70)` deadzone, blur `422` vs `90°` mismatch, `vape`/`vape_device` mismatch, ESP32 SPI flash pin overlap (`GPIO 6–11`), watchdog `2s` vs `2500 ms` mismatch, deadline timezone error (`9:00 PM PST != 23:59 UTC`).
- **Release scope:** The V0.1 demonstration uses a deterministic policy and labeled fixtures. See [V0.1 checkpoint](PROTOTYPE_STATUS.md).
