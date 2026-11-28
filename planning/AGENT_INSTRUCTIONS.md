# Multi-Agent Engineering Operations Guide — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


This document governs how human developers and specialized AI coding agents execute the PyroGate build cleanly, safely, and in parallel without breaking shared contracts.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Agent Roles & File Ownership

| Agent Role | Primary Responsibilities | Exclusive / Primary Owned Paths |
| :--- | :--- | :--- |
| **Orchestrator Agent** | Sequences phases, verifies human gates (`GATE-001/002`), manages cross-agent handoffs, updates `PROGRESS.md`/`TASKS.md`. | `planning/PROGRESS.md`, `planning/TASKS.md`, `planning/CHANGELOG.md` |
| **Research Agent** | Audits datasets/licenses, verifies Devpost updates, checks Wokwi/library docs. | `planning/RESEARCH.md`, `planning/REFERENCES.md` |
| **Architecture Agent** | Guards `API_SPECIFICATION.md`, `DATABASE.md`, `SAFETY_AND_SECURITY.md`; approves `ADR-*` changes. | `planning/ARCHITECTURE.md`, `planning/DECISION_LOG.md` |
| **AI/ML Agent** | Prepares `70/15/15` dataset splits, trains detector, exports ONNX, benchmarks CPU latency. | `ml/**`, `backend/models/**`, `data/MANIFEST.json` |
| **Backend Agent** | Implements FastAPI, OpenCV blur gate, ONNX wrapper, deterministic Safety FSM, SQLite ledger, device broker. | `backend/app/**`, `backend/requirements.txt` |
| **Frontend / UI-UX Agent** | Implements React 19 + Vite UI, SVG Digital Twin, Hardware Simulation panel, Recharts, Web Serial hook. | `frontend/**` |
| **Hardware / Wokwi Agent** | Implements `wokwi/PyroGate/`, `wokwi/PyroGate/` (`diagram.json`, `sketch.ino`, `wokwi.toml`), `wokwi-cli` scenarios. | `wokwi/**` |
| **Testing & QA Agent** | Authors `pytest`, `Vitest`, `wokwi-cli` regression checks; records **actual** observed outputs in `TESTING.md` / `SIMULATION_TESTING.md`. | `backend/tests/**`, `frontend/src/**/*.test.*`, `wokwi/PyroGate/scenarios/**` |
| **Security Agent** | Audits SQL parameterization, input fuzzing, command TTL/replay, secrets hygiene, AGPL/MIT license compliance. | Security test cases & `THIRD_PARTY_NOTICES.md` |
| **DevOps Agent** | Maintains `Dockerfile`, `.env.example`, Vercel/Deployxa/HF Spaces deployment, `/healthz` smoke checks. | `backend/Dockerfile`, deployment configs |
| **Documentation & Adversarial Review Agent** | Reviews diffs for contract drift, fake metrics, `EcoLoop`/`SmartDustBin` leakage, and submission readiness. | Root `README.md`, `planning/**` audits |

---

## 2. Shared Contract Protection Rules

1. **Mandatory Pre-Read:** Before writing code, every agent MUST read `planning/README.md`, `planning/DECISION_LOG.md`, and the canonical spec for its domain (`API_SPECIFICATION.md`, `DATABASE.md`, `SAFETY_AND_SECURITY.md`, or `FIRMWARE.md`).
2. **Contract Freeze Rule:** No agent may unilaterally rename an API route, JSON key, SQLite column, 7-class label, safety threshold, or ESP32 GPIO pin. Any required change must first be proposed to the **Architecture Agent**, logged as an `ADR` in `DECISION_LOG.md`, updated in the canonical spec, and broadcast to dependent agents.
3. **Clean-Room Isolation:** Never read or copy code from `EcoLoop` or `SmartDustBin` into PyroGate source files.

---

## 3. Parallel Execution Strategy

- **Stream A (Days 1–5):** `AI/ML Agent` executes `TASK-003..004` (`ml/` & `models/`).
- **Stream B (Days 3–7, in parallel):** `Backend Agent` builds `TASK-005`, `TASK-007` (SQLite ledger & Safety FSM using mock detection stubs until `pyro_detector.onnx` lands), and `Hardware Agent` builds `TASK-009` (`wokwi/PyroGate/`).
- **Stream C (Days 7–14, in parallel):** `Backend Agent` wires `TASK-008` (`routes_device.py` + ONNX); `Hardware Agent` builds `TASK-010..011` (`wokwi/PyroGate/`); `Frontend Agent` builds `TASK-013..015` against locked TypeScript contracts (`API_SPECIFICATION.md`).
- **Stream D (Days 15–19):** `Testing Agent`, `Security Agent`, `DevOps Agent`, and `Adversarial Review Agent` run full verification, deployment, and submission checks.

---

## 4. Closed-Loop Engineering Workflow & Escalation Rules

Every implementation task follows this strict loop:

```mermaid
flowchart LR
    A["Analyze Spec"] --> B["Plan Small Diff"] --> C["Implement"] --> D["Run Tests / Sim"]
    D --> E{"Pass AC?"}
    E -- "No" --> F["Diagnose Root Cause"] --> G["Fix (Max 3 Retries)"] --> D
    E -- "Yes" --> H["Adversarial Review"] --> I["Verify & Record Evidence"] --> J["Update TASKS / PROGRESS"]
```

### Anti-Infinite-Loop & Escalation Conditions
- **Maximum Autonomous Retry Cap:** An agent may attempt **at most 3** fix-and-retest cycles on a failing test, model convergence issue, or Wokwi compile/gateway failure.
- **Immediate Escalation Triggers (Stop & Report to Orchestrator / Human):**
  1. Failure persists after 3 targeted fix attempts.
  2. Fix requires altering a frozen shared contract (`API_SPECIFICATION.md`, `SAFETY_AND_SECURITY.md`, or GPIO map).
  3. External blocker encountered (e.g., Devpost portal rule ambiguity, dataset license restriction, Wokwi CI token quota exhausted, cloud free-tier RAM limit exceeded).
  4. Any safety-critical ambiguity or model recall `< 70%` on Day 5 holdout benchmark.
