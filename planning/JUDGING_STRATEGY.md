# Judging Strategy — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Target Track:** Arbiter Hacks V1 — Rethinking Waste  
**Strategic Alignment Note:** Weighted scores below measure alignment against public rubric criteria and judge backgrounds (`SRC-016` §4 & §12). They are **not** a statistical probability of winning.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Official Judging Criteria & Weightages

### Rethinking Waste (Theme Track)
- **Impact on Waste Problem:** `35%` (`CONFIRMED`)
- **Technical Execution:** `25%` (`CONFIRMED`)
- **Feasibility:** `25%` (`CONFIRMED`)
- **Presentation & Demo Clarity:** `15%` (`PyroGate.pdf` inferred) vs. `20%` (`SRC-001` Devpost summary — **sum 105%, flagged `CONFLICTING` in `OQ-001`**)

### General Track (Reference Benchmark Only)
- Technical Execution (`35%`), Innovation & Originality (`25%`), Completeness & Polish (`25%`), Presentation & Demo Clarity (`15%`).

---

## 2. Publicly Listed Judge Profiles & Alignment

`PyroGate.pdf` (§4, p.7) lists 15+ confirmed judges from the public Devpost panel (`SRC-005` confirms Suman Debnath, Sharath Chandra Kampili, and the Arbiter Hacks panel; remaining individual bios are cited from `PyroGate.pdf` [J1–J7] and should be cross-checked directly inside the logged-in Devpost Judges tab):

| Judge / Group | Reported Role / Domain | What They Scrutinize | How PyroGate Answers With Evidence |
| :--- | :--- | :--- | :--- |
| **Suman Debnath** (Crusoe) | AI infrastructure, managed inference, cloud efficiency (`CONFIRMED` panelist) | Inference latency, compute cost, avoiding unnecessary GPU APIs | CPU-only ONNX execution (`<= 150 ms` target) with benchmark table in UI & README; zero paid cloud GPU dependencies. |
| **Sharath Chandra Kampili** (Cockroach Labs) | Enterprise architecture, distributed data, transactional integrity (`CONFIRMED` panelist) | Audit log integrity, edge-drop resilience, schema rigor | SQLite WAL persistence, SHA-256 chained event ledger, and firmware watchdog + offline inference resilience. |
| **Gayathri Chilukala** (Microsoft) | Azure OpenAI / agentic AI systems (`REPORTED` [J1, J4]) | Whether AI is actually needed vs. deterministic engineering | Clear architectural boundary: neural net strictly outputs bounding boxes; deterministic Python FSM + firmware enforce all safety gates. |
| **Tanya Kapoor** (Sheladia Associates) | Multidisciplinary engineering & physical infrastructure (`REPORTED` [J1, J5]) | Real-world facility retrofit feasibility | <\$50 camera + servo baffle retrofit on low-velocity intake chutes without belt replacement; honest disclosure of opaque-bag limits. |
| **Aishwarya Kannoth Putlumbath** (AMD) | Hardware & semiconductor ecosystem (`REPORTED` [J1, J6]) | Edge runtime efficiency & hardware fail-safe behavior | ONNX Runtime CPU optimization + ESP32 Wokwi hardware simulation with 2.5s watchdog (`90°` Closed) and physical E-Stop button. |
| **FinTech / Enterprise Risk Judges** (US Bank, Barclays, PwC names listed in [J1]) | Risk quantification, compliance, fraud/auditability (`REPORTED` [J1]) | False-negative vs. false-positive cost asymmetry | Asymmetric fail-safe policy (`[0.35, 0.65)` routes to Quarantine) grounded in National Academies \$8–\$40/t insurance surcharge data. |
| **Sponsor / Systems UX Judges** (AXEIS, Amazon, Apple, Cruze, Apexlayer, Gateway names listed in [J1]) | Product polish, remote reliability, sponsor fit (`REPORTED` [J1, J7]) | Zero-crash remote demo without localhost hacks | Public HTTPS deployment, 3-second comprehension UI, Digital Twin + public Wokwi ESP32 link, AdaptionLabs JSONL export, Deployxa Dockerfile. |

---

## 3. Sponsor Alignment Strategy

| Sponsor / Partner | Alignment Opportunity | Authentic Engineering Feature |
| :--- | :--- | :--- |
| **AdaptionLabs** | Continuous model & data adaptation (`SRC-016` p.5) | Quarantine Review Queue exports operator-corrected edge cases in YOLO/JSONL format for continuous fine-tuning. |
| **Deployxa** | Cloud container deployment credits (`SRC-001`, `SRC-016` p.5) | Clean single-container `Dockerfile` + `GET /healthz` + environment-variable configuration. |
| **Arbiter & Community Partners** | Open-source, measurable waste-tech engineering | MIT/Apache-compliant clean-room repository, `pytest` + `wokwi-cli` automated tests, reproducible setup guide. |

---

## 4. Feature-to-Rubric Mapping

| Rubric Category (Theme) | Weight | Primary PyroGate Evidence |
| :--- | :--- | :--- |
| **Impact on Waste Problem** | 35% | Solves MRF lithium-battery fire crisis (+\$8–\$40/t insurance surcharge, ~18 fires/MRF/yr); live avoided-risk & stream-purity metrics; AdaptionLabs battery-hazard dataset export. |
| **Technical Execution** | 25% | Real 7-class ONNX CPU inference, OpenCV Laplacian blur gate, hazard-first deterministic Safety FSM, SQLite SHA-256 chain, React/Vite UI, ESP32 Wokwi C++ firmware + `pytest`/`wokwi-cli` tests. |
| **Feasibility** | 25% | Sub-\$50 BOM targeting low-velocity chutes (vs. \$100k+ MRF robots); runs on commodity CPUs; zero external paid API keys; verified remotely via Digital Twin & Wokwi ESP32. |
| **Presentation & Demo Clarity** | ~15–20% | 3-second visual comprehension; 8-step live demo + <=3 min video; explicit separation of Live AI, Digital Twin, and Wokwi Simulation; transparent limitation disclosure. |

---

## 5. Potential Weaknesses & Hard Judge Q&A Defense

1. **Q: "Can an RGB camera detect a battery inside a black garbage bag?"**
   - **Evidence-Backed Answer:** No. We explicitly scope PyroGate to open, single-item intake chutes and shallow drop hoppers (such as apartment chutes, campus e-waste kiosks, and manual pre-sort throats). Opaque sealed bags require inductive/eddy-current coils or X-ray sensors, which are documented in our Phase 2 sensor-fusion roadmap.
2. **Q: "Why didn't you use physical hardware instead of Wokwi?"**
   - **Evidence-Backed Answer:** Remote Devpost judges cannot test a physical servo sitting on our desk. By building both a browser SVG Digital Twin and an interactive public Wokwi ESP32 simulation running identical C++ state-machine and watchdog firmware (plus optional P1 physical ESP32/Arduino benchtop footage if completed), judges can independently trigger the ultrasonic sensor, test Emergency Stop, and verify watchdog fail-safes remotely.
3. **Q: "What happens if a shiny aluminum can looks like a cylindrical 18650 lithium cell?"**
   - **Evidence-Backed Answer:** We mitigate this at two layers: (1) hard-negative mining of intact/crushed cans during training, and (2) asymmetric fail-safe routing where any uncertain score `[0.35, 0.65)` diverts to Quarantine instead of Recycling. Operators then click "Mark Safe" in the Quarantine Review Queue to export a corrected JSONL training sample.
4. **Q: "Why trust an AI model with a fire-safety gate?"**
   - **Evidence-Backed Answer:** We don't trust AI with the gate. AI only produces bounding boxes and confidences. A deterministic Python state machine (`blur_var < 80` → Hold, `hazard >= 0.55` or `[0.35, 0.65)` → Quarantine) and a 2500 ms ESP32 firmware watchdog (`90°` Closed) enforce safety deterministically. We also explicitly state this prototype is not certified industrial fire-suppression equipment.
5. **Q: "What is your latency and cost per 1,000 frames?"**
   - **Evidence-Backed Answer:** We run quantized/compact nano ONNX weights on CPU locally with zero per-call cloud GPU API fees; exact measured P50/P95 ms/frame on our benchmark machine will be published directly in `README.md` and the dashboard after Day 5 testing (never estimated before measurement).

---

## 6. Strategic Winnability Assessment (Not a Win Probability)

`PyroGate.pdf` (§12, p.17) scored the design at **86.00 / 100** (Default) and **86.50 / 100** (Theme skew) using an internal rubric. Adding **mandatory Wokwi ESP32 simulation** directly strengthens **Technical Credibility** and **Feasibility** (eliminating any hardware-vaporware criticism).

### Top Prioritized Improvements From Planning Audit
1. **Fix Safety Gate Edge Cases (`ADR-002`):** Eliminate the `[0.65, 0.70)` deadzone and loop-order vulnerability found in `PyroGate.pdf` p.12.
2. **Switch to ESP32 for Wokwi Live Sync (`ADR-004`):** Enables outbound HTTPS over `Wokwi-GUEST` instead of impossible browser Web-Serial-to-Wokwi bridging.
3. **Resolve Detector License Ambiguity (`ADR-007`):** Ensure model + repo licensing is 100% legally consistent before publishing.
4. **Day 5 Recall Gate:** Validate real battery recall (`>= 80%` target) early so 10+ days remain for dataset tuning if needed.
