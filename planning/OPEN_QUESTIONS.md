# Open Questions & Blockers Register — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


Every unresolved ambiguity, unverified rule, or human decision gate is tracked here with priority and blocking status.

| ID | Category | Question / Ambiguity | Impacted Docs | Priority | Blocks Implementation? | Owner | Required Action / Organizer Question |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OQ-001` | Hackathon Rules | Direct Devpost scrape blocked by Cloudflare (`403`). Verify exact **Theme Track judging weights** (`35+25+25+20=105%` anomaly in search snippet vs `15%` in PDF), **deadline timezone** (`9:00 PM PST` vs `23:59 UTC`), judging dates, and winner announcement date. | `HACKATHON_CONDITIONS.md`, `JUDGING_STRATEGY.md`, `ROADMAP.md` | **CRITICAL** | Yes (`GATE-001`) | Team Lead | Log into `arbiter-hacks-v1.devpost.com` on Day 1, inspect Overview/Rules/Judging tabs, and message organizer if rubric sums to 105%. |
| `OQ-002` | Eligibility / Prizes | Confirm max team size (`4` vs `4–5` ambiguity), cross-college eligibility, Indian student payout rails/tax (`W-8BEN`), exact cash+credit split (`$7,800` vs `$8,100` sum), and IP/AI-assistant rules. | `HACKATHON_CONDITIONS.md`, `HACKATHON_COMPLIANCE.md` | **HIGH** | Partially | Team Lead | Read full Devpost Official Rules & Prizes tabs upon registration; email hackathon manager if unclear. |
| `OQ-003` | Hackathon Rules | Does Rethinking Waste accept a public Wokwi ESP32 simulation + Browser Digital Twin + real ONNX CV without requiring physical hardware delivery? | `WOKWI_SIMULATION.md`, `HACKATHON_COMPLIANCE.md` | **HIGH** | No (P0 Software+Wokwi always safe, but confirms Track expectation) | Team Lead | Ask via Devpost "Email the hackathon manager" on Day 1. |
| `OQ-004` | Team Capacity | Confirmed roster: Sanskar Tiwari, Kanishka Salgude, and Shambhavi Patil. Verify college IDs and realistic ~60h availability across Nov 28 – Dec 20. | `ROADMAP.md`, `TASKS.md` | **HIGH** | Yes (Task assignment) | Team Lead | Confirm eligibility and schedules with teammates. |
| `OQ-005` | Hardware Assets | Confirm which physical parts (`Arduino Uno`, `ESP32`, `HC-SR04`, `MG995`/`SG90`, USB webcam) are physically available on hand if building optional P1 rig. | `HARDWARE.md`, `BUDGET.md` | **MEDIUM** | No (Only P1) | Hardware Lead | Inventory physical benchtop parts by Day 5. |
| `OQ-006` | Sponsors | Do `AdaptionLabs` or `Deployxa` credits require pre-submission signup or specific deployment integrations? | `JUDGING_STRATEGY.md`, `DEPLOYMENT.md` | **HIGH** | No (Deployxa Dockerfile + AdaptionLabs JSONL work either way) | DevOps | Inspect Devpost Prizes/Sponsors instructions on Day 1. |
| `OQ-007` | Licensing / ML | Finalize `ADR-007`: `YOLOv8n` (`AGPL-3.0` public repo) vs. `YOLOX-nano` / `RT-DETR` (`Apache-2.0` + `MIT` repo). | `TECH_STACK.md`, `AI_ML.md`, `HACKATHON_COMPLIANCE.md` | **CRITICAL** | Yes (`GATE-002`, before `TASK-001`/`004`) | ML / Security Lead | Team decides before initializing root `LICENSE` and training pipeline. |
| `OQ-008` | Dataset License | Verify exact Roboflow/Kaggle battery dataset URLs and licenses; decide whether to exclude `ZeroWaste` (`CC BY-NC 4.0`) to keep dataset commercially clean. | `DATASET.md`, `HACKATHON_COMPLIANCE.md` | **HIGH** | Yes (`TASK-003`) | AI/ML Lead | Audit dataset cards on Day 1–2 before download. |
| `OQ-009` | Wokwi PoC | Can Wokwi ESP32 (`Wokwi-GUEST`) reliably complete HTTPS GET/POST to the chosen free cloud backend within `2500 ms` from an anonymous judge browser? | `WOKWI_SIMULATION.md`, `FIRMWARE.md` | **HIGH** | No (Standalone fallback designed, but tests live sync) | Embedded Lead | Run live PoC in `TASK-010` by Day 10. |
| `OQ-010` | Wokwi Embed | Does `wokwi.com/projects/<ID>/embed` render cleanly inside an `<iframe>` without CSP/X-Frame blocks on Vercel? | `DESIGN.md`, `FRONTEND.md` | **LOW** | No (Primary CTA is external link) | Frontend Lead | Test during `TASK-015`; omit iframe if blocked. |
| `OQ-011` | `wokwi-cli` Token | Confirm team has `WOKWI_CLI_TOKEN` (`wok_...`) and remains within 50 free CI min / 30 days. | `SIMULATION_TESTING.md` | **MEDIUM** | No (Manual browser sim fallback) | Embedded / QA | Generate free Wokwi CLI token on Day 2. |
| `OQ-012` | Research Sources | Verify exact primary PDF URLs for U.S. EPA (~25% curbside contamination, 50% 2030 goal), UNEP (<20% global MSW), and EREF/MSW (~\$62–\$65/t landfill tipping) cited in `PyroGate.pdf`. | `RESEARCH.md`, `REFERENCES.md` | **LOW** | No | Research Agent | Look up exact citations before Devpost write-up & video slides. |

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## V0.1 public rules check

On 2026-11-28 the public rules listed one submission to one track, team size 1–4, and a 100-point Theme Track rubric with weights 35/25/20/20. Organizer confirmation of Wokwi-only eligibility and account-specific registration and sponsor conditions remains open. [Official Devpost rules](https://arbiter-hacks-v1.devpost.com/rules)
