# Project Overview — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Project Name

**PyroGate** — Edge-AI Lithium-Ion Battery & Ignition-Hazard Chute Interdictor.

---

## 2. Elevator Pitch

Hidden lithium-ion batteries, disposable vapes, and swollen pouch cells inside dry recycling streams cause devastating fires in collection trucks and Material Recovery Facilities (MRFs), adding an estimated \$8–\$40 per ton in facility fire insurance premiums on top of \$100–\$200/ton base processing costs ([SRC-007](./REFERENCES.md)). **PyroGate** is a sub-\$50 edge-AI optical chute gate that detects battery hazards in real time on commodity CPUs, routes decisions through a deterministic fail-safe state machine, and physically diverts hazards into fire-safe quarantine before compaction—backed by a tamper-evident SHA-256 audit ledger, an interactive browser Digital Twin, and a public Wokwi ESP32 hardware simulation.

---

## 3. Executive Summary

PyroGate addresses the **Rethinking Waste** track of **Arbiter Hacks V1** by targeting the highest-consequence operational failure in modern recycling: thermal runaway fires triggered when dry lithium batteries enter paper, cardboard, and plastic balers. While enterprise MRF vision/robotics systems (`Greyparrot`, `Recycleye`, `INNER`) cost \$50,000–\$250,000+ per line and consumer hackathon projects focus on point-based bottle sorting, PyroGate shifts detection upstream to low-velocity intake chutes and drop-off kiosks.

Using lightweight ONNX object detection (`YOLOv8n` or Apache-2.0 `YOLOX-nano` per [ADR-007](./DECISION_LOG.md)) paired with a strict non-AI deterministic safety gate, PyroGate ensures probabilistic AI perception never writes directly to hardware actuators. Blurred frames demand a rescan, uncertain confidence detections (`[0.35, 0.65)`) fail safe to quarantine, and verified clean recyclables open the recycling chute. Every event is hashed (`SHA-256`) in a local SQLite audit ledger and linked to an active-learning review queue for continuous model improvement.

---

## 4. Vision and Mission

- **Vision:** Eliminate preventable lithium-ion battery fires across municipal drop-off kiosks, apartment chutes, transfer stations, and small-to-midsize MRFs through affordable, fail-safe upstream interdiction.
- **Mission:** Deliver an open, reproducible, sub-\$50 hardware-software reference architecture that converts ordinary RGB cameras and commodity microcontrollers into deterministic pre-compaction hazard gates—demonstrable anywhere via a browser Digital Twin and public Wokwi simulation.

---

## 5. Target Users

| Persona | Role | Primary Need |
| :--- | :--- | :--- |
| **MRF / Transfer-Station Shift Lead** | Primary Operator | Real-time chute hazard alarms, low false-negative risk, and exportable incident/compliance audit logs. |
| **Campus / Apartment Drop-Off User** | Chute Depositor | Instant, unambiguous visual/audio feedback (Green Recycle vs. Red Quarantine) without training. |
| **ML / Systems Maintainer** | Technical Operator | Curated edge-case frames from the Quarantine Review Queue exported as YOLO/JSONL fine-tuning batches. |
| **Hackathon Judges (Remote Evaluators)** | Technical & Track Reviewers | Zero-setup live web evaluation, transparent metrics, and interactive Wokwi hardware verification without physical USB hardware. |

---

## 6. Core Innovation

1. **Hardware-Software Asymmetry at Low-Velocity Chutes:** Industrial belt sorters require high-speed pneumatic ejectors or \$100k+ delta robots. Placing CPU-only ONNX inference at an intake throat allows a \$4–\$8 high-torque servo baffle to achieve physical separation.
2. **Strict Separation of Probabilistic AI and Deterministic Safety:** The neural network outputs bounding boxes and class confidences only. A deterministic Python policy engine (`QUALITY_GATE` → `EVALUATING` → `DIVERT_QUARANTINE` / `ALLOW_RECYCLE` / `RESCAN_HOLD`) plus a firmware watchdog (`2500 ms` fail-closed `90°`) governs all physical actuation.
3. **Triple-Mode Verifiability (Live AI + Digital Twin + Wokwi ESP32):** Remote judges can test real ONNX image/webcam inference in the browser, observe synchronized SVG chute kinematics, and interact with a live public ESP32 Wokwi simulation featuring ultrasonic triggers, servo diversion, LEDs, buzzer, OLED display, and emergency stop.
4. **Quarantine Active-Learning Loop:** Uncertain or operator-flagged frames are exported as standardized YOLO/JSONL manifests to continuously improve battery recall on cluttered regional waste streams.

---

## 7. Real-World Applications

- Municipal and university e-waste / dry-recycling drop-off kiosks.
- Residential apartment and commercial building smart recycling chutes.
- Small-to-midsize transfer-station manual sorting intake hoppers prior to compaction/baling.
- Regional recycling contamination auditing (tracking battery disposal frequency by stream).

---

## 8. Expected Impact

- **Fire & Safety Risk Reduction:** Prevents lithium-ion cells, vapes, and powerbanks from entering dry paper/cardboard compactors and shredders, reducing exposure to toxic hydrofluoric acid (HF) gas and facility fires ([SRC-007](./REFERENCES.md)).
- **Economic Exposure Mitigation (Estimated):** Documented MRF fire insurance surcharges range from \$8 to \$40 per ton recycled ([SRC-007](./REFERENCES.md)). Protecting a hypothetical 5-ton/day dry stream addresses \$40–\$200/day in insurance exposure (explicitly labeled as an unvalidated economic projection in [BUSINESS_MODEL.md](./BUSINESS_MODEL.md)).
- **Contamination Data Capture:** Creates structured, auditable visual logs of battery contamination events.

---

## 9. Product Differentiation

| Dimension | Consumer Smart-Bin Apps | Industrial MRF Robotics | PyroGate |
| :--- | :--- | :--- | :--- |
| **Primary Problem** | Gamified bottle/paper sorting | High-throughput commodity recovery | Upstream battery fire interdiction |
| **Target Cost** | Free app / \$5k–\$10k smart bin | \$50k–\$250k+ capex | <\$50 target retrofit BOM |
| **Fail-Safe Policy** | None / best-effort guess | Industrial PLC interlocks | Deterministic `[0.35, 0.65)` quarantine + 2.5s watchdog |
| **Remote Judge Proof** | Static video / localhost | Enterprise sales demo only | Deployed web app + Digital Twin + public Wokwi ESP32 |

---

## 10. Hardware and Software Overview

- **Software Stack:** React 19 + TypeScript + Vite + Tailwind CSS + Recharts frontend; FastAPI + OpenCV + ONNX Runtime Python backend; SQLite persistence with SHA-256 payload/chain hashing; Dockerized deployment.
- **AI/ML Pipeline:** 7-class object detector (`li_ion_cell`, `pouch_battery`, `vape_device`, `powerbank`, `pet_bottle`, `metal_can`, `paper_cardboard`) exported to ONNX for CPU-only inference.
- **Embedded & Wokwi Simulation:** ESP32 DevKitC v4 (`board-esp32-devkit-c-v4`) running non-blocking C++ firmware interfacing with HC-SR04 ultrasonic sensor, diverter servo (`0°`/`90°`/`180°`), Red/Green/Yellow LEDs, buzzer, emergency-stop button, and SSD1306 OLED over I2C, communicating via Wi-Fi HTTPS polling (Wokwi `Wokwi-GUEST`) and Serial fallback (`115200` baud).

---

## 11. Current Limitations

1. **No Opaque Bag Penetration:** RGB cameras cannot detect batteries hidden inside sealed black trash bags or dense multi-layer clutter; scoped strictly to open single-item intake chutes/shallow hoppers.
2. **Prototype Certification Boundary:** Neither the physical prototype nor the Wokwi simulation is certified industrial fire-prevention or fire-suppression equipment.
3. **Unmeasured Model Accuracy:** Target metrics (e.g., >=80% battery recall, <=150 ms CPU latency) are engineering targets until measured on holdout data (see [AI_ML.md](./AI_ML.md)).
4. **Simulated Thermal Input:** Unless a physical MLX90640 IR sensor is attached, thermal delta testing operates strictly as a labeled `[SIMULATED / MANUAL TEST INPUT]` control.

---

## 12. Success Metrics (Engineering Targets)

*Note: All numeric performance values below are project targets to be measured during implementation and testing, not observed results.*

| Metric ID | Metric | Target | Verification Method |
| :--- | :--- | :--- | :--- |
| `SM-01` | Hazard Recall (4 battery/vape classes on holdout test set) | >= 80% | Quantitative ONNX evaluation ([AI_ML.md](./AI_ML.md)) |
| `SM-02` | P95 CPU Inference + Safety FSM Latency (640x480 frame) | <= 150 ms | Benchmark across 100 consecutive frames (`TC-024`) |
| `SM-03` | Unsafe Recycling Leakage on Blurred/Uncertain Inputs | 0% | Automated `pytest` safety gate tests (`TC-006..TC-010`) |
| `SM-04` | Wokwi Simulation Scenario Pass Rate | 8 / 8 scenarios | `wokwi-cli` / manual verification (`STC-001..STC-008`) |
| `SM-05` | Clean-Room Compliance | 100% fresh repo | Git history & license audit ([HACKATHON_COMPLIANCE.md](./HACKATHON_COMPLIANCE.md)) |
