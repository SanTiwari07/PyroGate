# Competitor Analysis — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Competitive Landscape Overview

Waste-sorting and battery-detection solutions span three distinct tiers: (1) high-capex industrial MRF robotics/vision, (2) commercial smart bins for lobbies/airports, and (3) student/open-source waste classification apps. PyroGate does not claim "no competitors exist"; instead, it targets a specific underserved gap: **low-cost (<\$50 BOM), pre-compaction, fail-safe optical hazard diversion at low-velocity intake chutes**.

---

## 2. Direct & Indirect Competitors Comparison

| Solution | Category | Target User | Core Technology | Pricing / Capex | Key Strengths | Verified Limitations / Gaps |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Greyparrot Analyzer** (`SRC-010`) | Commercial MRF Vision | Large industrial MRFs | Over-belt AI cameras analyzing waste composition, material, brand, and value | Enterprise SaaS/capex (\$50k+ scale) | Proven industrial accuracy; deep composition analytics over high-volume conveyor belts | Passive analytics; does not physically actuate small upstream chutes; priced out of kiosks/small transfer stations |
| **Recycleye** (`SRC-010`, `SRC-016`) | Commercial MRF Robotics | Large industrial MRFs | Computer vision + high-speed robotic picking arms / air jets | High capex (\$100k–\$250k+ per line) | High-speed sorting of dry commodities on wide industrial belts | Prohibitive cost for small MRFs, campuses, and apartment chutes; focused on commodity recovery |
| **CleanRobotics (TrashBot) / Bin-e** (`SRC-010`, `SRC-016`) | Commercial Smart Bins | Airports, malls, corporate offices | Integrated sensor + camera smart bins separating 2–3 public streams | ~\$5,000–\$10,000+ per proprietary bin | Sleek turnkey lobby form factor; consumer-friendly UX | Closed proprietary enclosures; cannot retrofit existing municipal chutes; not engineered around lithium-battery quarantine safety FSMs |
| **INNER / X-Ray Battery Scanners** (`SRC-010`, `SRC-016`) | Industrial Battery Diagnostics / MRF X-Ray | EV battery recyclers & large MRFs | X-ray / CT / 3D thermal imaging + AI | High capex + radiation shielding | Can inspect internal structure / opaque clutter | Requires expensive X-ray hardware and safety shielding unsuitable for open municipal drop-off chutes |
| **Devpost Waste Apps** (`MaterialOps`, `EcoScan`, `Carbocycle`, `WasteWise` — `SRC-019`) | Hackathon Prototypes | Consumers & students | MobileNet/TensorFlow.js or GenAI phone camera scan + points/carbon tips | Free / hackathon prototypes | Easy mobile access; consumer engagement & education | Heavy saturation around passive "scan bottle for points"; zero physical chute actuation, no deterministic fail-safe gate, no MRF insurance economics |
| **DIY Moisture/Ultrasonic Bins** (e.g., `SmartDustBin` legacy) | Open-Source / Student Hardware | Makers & students | Arduino + HC-SR04 + resistive soil moisture probe + servo | \$15–\$30 BOM | Very cheap; physical lid/flap actuation | Moisture sensors are 100% blind to dry lithium cells, vapes, and powerbanks—routing fire hazards directly into dry paper bins |

---

## 3. PyroGate Meaningful Differentiation

| Dimension | How PyroGate Differentiates |
| :--- | :--- |
| **Problem Wedge** | Targets lithium-ion thermal-runaway prevention (+\$8–\$40/t MRF insurance surcharge) rather than generic plastic-vs-paper consumer points. |
| **Hardware-Software Asymmetry** | Moves detection upstream to low-velocity intake throats so a \$4–\$8 servo baffle replaces \$100k+ pneumatic/robotic pickers. |
| **Safety Architecture** | Enforces deterministic fail-safe quarantine (`blur < 80` → Hold; `[0.35, 0.65)` → Quarantine; `2500 ms` watchdog → `90°` Closed) instead of raw AI-to-pin actuation. |
| **Deployment Accessibility** | Runs CPU-only ONNX locally (<150 ms target) with zero cloud GPU bills or runtime LLM API dependencies. |
| **Remote Evaluation & Open Ecosystem** | Pairs browser SVG Digital Twin + public Wokwi ESP32 simulation + AdaptionLabs-aligned JSONL active-learning export. |

---

## 4. Honest Limitations vs. Competitors

- Unlike **INNER / X-Ray systems**, PyroGate's RGB camera cannot detect batteries concealed inside opaque black trash bags or buried beneath thick paper layers.
- Unlike **Recycleye**, PyroGate cannot sort dense high-speed 2–3 m/s multi-layer MRF conveyor belts; it requires single-item or shallow-chute presentation.
- Unlike **Greyparrot**, PyroGate is an uncertified hackathon prototype requiring field validation before industrial MRF deployment.
