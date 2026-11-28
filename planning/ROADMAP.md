# 22-Day Execution Roadmap — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Sprint Start:** November 28, 2026 (`Day 1`)  
**MVP Feature Freeze:** December 14, 2026 (`Day 17`)  
**Internal Submission Target:** December 19, 2026 (`Day 22`)  
**Official Submission Deadline:** December 20, 2026 at 9:00 PM PST = December 21, 2026 at 05:00 UTC / 10:30 AM IST (`ADR-001`)  
**Estimated Capacity:** ~60 focused engineering hours across 22 calendar days (~2.7 hrs/day average, heavier on weekends).

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Critical Path & Gantt Timeline

```mermaid
gantt
    title PyroGate 22-Day Sprint & Dec 14 Feature Freeze
    dateFormat  YYYY-MM-DD
    section Phase 1: Setup & Rules
    Verify Devpost Rules & Clean Repo Init (TASK-001/002) :crit, p1, 2026-11-28, 2d
    section Phase 2: Data & ML
    Dataset Audit, Safe Props & Split (TASK-003)          :crit, p2, 2026-11-29, 3d
    Model Train, Day-5 Recall Gate & ONNX (TASK-004)      :crit, p3, 2026-12-01, 3d
    section Phase 3: Backend & Safety
    SQLite Ledger, Blur Gate, Safety FSM (TASK-005..007)  :crit, p4, 2026-12-03, 4d
    FastAPI Routes & Device Broker (TASK-008)             :crit, p5, 2026-12-06, 3d
    section Phase 4: Wokwi & Firmware
    Shared C++ Core & Wokwi ESP32 Circuit (TASK-009/010)  :crit, p6, 2026-12-07, 4d
    Wokwi CLI Scenarios & Evidence (TASK-011)             :p7, 2026-12-10, 3d
    Optional Physical Rig & Chute (TASK-012, P1)          :p8, 2026-12-10, 3d
    section Phase 5: Frontend & Twin
    React UI, Digital Twin & HW Sim Panel (TASK-013..015) :crit, p9, 2026-12-09, 6d
    MVP FEATURE FREEZE (Zero New Features After Dec 14)   :milestone, m1, 2026-12-14, 0d
    section Phase 6: Test, Deploy & Demo
    Full Test Suite, Security & Latency Bench (TASK-016)  :crit, p10, 2026-12-15, 2d
    Docker Cloud Deploy & Wokwi E2E Verify (TASK-017)     :crit, p11, 2026-12-16, 2d
    Video Shoot, Write-up & Internal Submit (TASK-018)    :crit, p12, 2026-12-18, 2d
    Contingency Buffer Before Official Deadline           :p13, 2026-12-20, 1d
```

---

## 2. Weekly & Daily Milestones

### Week 1 (Nov 28 – Dec 4, Days 1–7): Compliance, Dataset & ONNX Core
- **Day 1 (Nov 28):** Log into `arbiter-hacks-v1.devpost.com`, resolve `OQ-001..OQ-007` (`ADR-007` license decision), create brand-new GitHub repo, install tooling (`TASK-001`, `TASK-002`).
- **Day 2–3 (Nov 29–30):** Download TACO/TrashNet, audit Roboflow/Kaggle battery sets, shoot safe inert prop photos, build `70/15/15` leakage-free split (`TASK-003`).
- **Day 4–5 (Dec 1–2) — CRITICAL CHECKPOINT:** Complete baseline training, run Day 5 holdout eval (`>= 80%` hazard recall target), export ONNX (`<= 150 ms` CPU target) (`TASK-004`).
- **Day 6–7 (Dec 3–4):** If recall `< 80%`, execute targeted augmentation/hard-negative iteration; begin SQLite SHA-256 ledger (`TASK-005`).

### Week 2 (Dec 5 – Dec 11, Days 8–14): Backend, Safety Gate, Wokwi ESP32 & UI Foundation
- **Day 8–9 (Dec 5–6):** Complete OpenCV blur gate, deterministic Safety FSM (`TASK-006`, `TASK-007`), and FastAPI endpoints + device command broker (`TASK-008`).
- **Day 10–11 (Dec 7–8):** Build shared C++ policy core (`TASK-009`) and Wokwi ESP32 circuit + firmware (`TASK-010`). Publish early public Wokwi link and test `Wokwi-GUEST` outbound HTTPS PoC.
- **Day 12–14 (Dec 9–11):** Build React inspection stage, SVG Digital Twin, and Hardware Simulation panel (`TASK-013..015`); write `wokwi-cli` automated scenarios (`TASK-011`).

### Week 3 (Dec 12 – Dec 20, Days 15–23): Hardening, Freeze, Cloud Deploy & Submission
- **Day 15–16 (Dec 12–13):** Complete P1 physical chute rig (cut immediately if blocking `P0`), P2 Quarantine Queue + JSONL export (`TASK-015`).
- **Day 17 (Dec 14) — HARD MVP FEATURE FREEZE:** Cut any incomplete `P2`/`P3` items (`SCOPE.md`). Lock feature code; only bugfixes, tests, deployment, and docs allowed from Dec 15 onward.
- **Day 18–19 (Dec 15–16):** Run full `pytest`, `Vitest`, `wokwi-cli`, 100-frame benchmark, security tests (`TASK-016`).
- **Day 20 (Dec 17):** Docker build, deploy backend + Vercel frontend, run incognito E2E & Wokwi verification (`TASK-017`).
- **Day 21–22 (Dec 18–19) — INTERNAL SUBMISSION:** Film & edit `<= 3:00` demo video, update `README.md` with real measured metrics, complete `SUBMISSION_CHECKLIST.md`, submit on Devpost by **Dec 19 23:59 IST**.
- **Day 23 (Dec 20):** Pure contingency buffer (~34.5 hours ahead of Dec 20 9:00 PM PST / Dec 21 10:30 AM IST hard cutoff). Zero essential coding scheduled on Dec 20!
