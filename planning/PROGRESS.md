# Project Progress Dashboard — PyroGate

**Last Updated:** 2026-11-28  
**Current Phase:** Local Prototype Verification
**Current Milestone:** `V0.1 — Local intake workflow and standalone ESP32`

---

## 1. Overall Subsystem Status

| Subsystem | Status | Completion | Evidence / Current State |
| :--- | :--- | :--- | :--- |
| **Planning Knowledge Base** | `COMPLETED (42/42)` | 100% | All 42 Markdown documents authored and cross-audited in `planning/`. |
| **Hackathon Compliance & Registration** | `PENDING VERIFICATION` | 20% | Public listings audited; logged-in Devpost Rules/Prizes/Judging tabs pending (`OQ-001..003`). |
| **AI/ML & Dataset** | `NOT STARTED` | 0% | Taxonomy & split rules locked; dataset acquisition starts `TASK-003`. |
| **Backend & Safety FSM** | `V0.1 VERIFIED` | — | Validated single-frame gate and durable event ledger. Streaming and device endpoints pending. |
| **Frontend & Digital Twin** | `V0.1 VERIFIED` | — | Console, uploads, fixture routing, history, and safe disconnect tested in Edge. |
| **Wokwi ESP32 Simulation** | `V0.1 BROWSER VERIFIED` | — | ESP32 compiled, circuit linted, eight standalone scenarios exercised. CLI needs a token. |
| **Physical Hardware Rig (P1)** | `NOT STARTED` | 0% | Optional inert benchtop rig (`TASK-012`). |
| **Testing & Benchmarks** | `V0.1 TESTED` | — | 31 backend tests, 4 browser tests, and a server restart persistence check passed. Model benchmarks pending. |
| **Cloud Deployment** | `NOT STARTED` | 0% | Vercel + HF Spaces/Deployxa strategy defined (`TASK-017`). |
| **Demo Video & Submission** | `NOT STARTED` | 0% | Script & checklist ready (`DEMO.md`, `SUBMISSION_CHECKLIST.md`). |

---

## 2. Completed, Pending & Blocked Items

- **Completed:** Workspace inspection, 22-page `PyroGate.pdf` forensic audit, external web verification of Arbiter Hacks V1, National Academies/CPCB stats, dataset licenses, YOLOv8 licensing, and Wokwi ESP32/CLI capabilities; creation of all 42 planning docs.
- **Blocked / Human Action Required:**
  - `GATE-001` (`OQ-001..003`): Confirm Devpost portal Rules/Prizes/Judging tabs behind Cloudflare.
  - `GATE-002` (`OQ-007`): Confirm `ADR-007` detector license decision (`YOLOv8n` AGPL-3.0 vs. `YOLOX-nano` Apache-2.0).
- **Known Bugs (In Original PDF — Resolved in Planning):** Loop-order hazard bypass, `[0.65, 0.70)` deadzone, blur `422` vs `90°` mismatch, `vape`/`vape_device` mismatch, ESP32 SPI flash pin overlap (`GPIO 6–11`), watchdog `2s` vs `2500 ms` mismatch, deadline timezone error (`9:00 PM PST != 23:59 UTC`).
- **Next milestone:** Resolve detector licensing, then integrate and validate a seven-class ONNX detector. See [V0.1 checkpoint](PROTOTYPE_STATUS.md).
