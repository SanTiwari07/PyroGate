# Research Synthesis — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


This document consolidates all verified external research, industry evidence, dataset analyses, and technical feasibility findings supporting PyroGate. Every factual claim maps to [REFERENCES.md](./REFERENCES.md) with explicit verification status.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Real-World Problem & Industry Evidence

### 1.1 Lithium-Ion Battery Fires in Material Recovery Facilities (MRFs)
- **Finding (`CONFIRMED`, `SRC-007`):** A National Academies of Sciences, Engineering, and Medicine report (*Municipal Solid Waste Recycling in the United States: Analysis of Current and Alternative Approaches*) documents that lithium-ion batteries entering single-stream recycling cause MRFs to average roughly **18 fires per year per facility**, with catastrophic fires exceeding \$10 million in damage affecting roughly **1% of MRFs annually**.
- **Insurance & Processing Cost Impact (`CONFIRMED`, `SRC-007`):** Rising fire risk has driven MRF insurance premiums up by an estimated **\$8 to \$40 per ton recycled**, representing a major surcharge on top of typical **\$100–\$200/ton** base MRF processing costs.
- **Relevance to PyroGate:** Quantifies the B2B operational pain directly—even small improvements in upstream battery interdiction protect facility margins and worker safety (toxic HF gas exposure).

### 1.2 Global, U.S., and India Waste Benchmarks
- **India E-Waste Statistics (`CONFIRMED`, `SRC-009`):** Official CPCB data published via Press Information Bureau (PIB) Parliamentary answers shows India generated **1,397,955.59 MT (~1.398M MT)** of e-waste in FY 2024–25 under the E-Waste (Management) Rules 2022, with **70.71%** formally collected/dismantled/recycled—leaving **~29.29% (~409k MT)** outside formal channelization.
- **U.S. Recycling & Tipping Benchmarks (`REPORTED`, `SRC-008` / `SRC-016` p.9):** `PyroGate.pdf` cites ~25% curbside recycling contamination (EPA), 50% U.S. 2030 target recycling goal (EPA), <20% effective global MSW recycling (UNEP), and ~\$62–\$65/ton MSW landfill tipping fees. *Action: verify exact primary PDF URLs before citing in academic/final paper (`OQ-012`).*

---

## 2. Dataset Research & Licensing Feasibility

| Dataset | Domain & Utility | Format | License | Verification & Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **TACO** (`SRC-011`) | Litter & cluttered scene recyclables (bottles, cans, cardboard) | COCO JSON polygons/bboxes | `CC BY 4.0` (data) / `MIT` (code) | `CONFIRMED`. Essential for cluttered backgrounds and shiny aluminum can hard negatives; few/no lithium batteries. |
| **TrashNet** (`SRC-012`) | 6-class clean indoor waste (glass, paper, cardboard, plastic, metal, trash) | Image classification folders | `MIT` (repo) | `CONFIRMED`. Clean white-background studio photos; insufficient alone for cluttered real-world scenes. |
| **ZeroWaste** (`SRC-013`) | Real industrial MRF conveyor clutter (plastic, metal, cardboard) | COCO polygons | `CC BY-NC 4.0` | `CONFIRMED`. Realistic MRF clutter, **but Non-Commercial (`NC`) license** restricts commercial reuse without separate permission. |
| **Roboflow Universe / Kaggle Battery Sets** (`SRC-014`) | Cylindrical batteries, pouch cells, e-waste/PCB components | YOLO / COCO | Varies per dataset (`CC BY 4.0`, `CC0`, custom) | `REPORTED`. Many Kaggle "lithium battery" sets are tabular BMS voltage curves, NOT images; each vision set must be manually audited for class quality and license before training. |

---

## 3. Computer Vision & Model Licensing Research

- **CPU Inference Feasibility:** Compact single-stage detectors (`YOLOv8n` ~3.2M params or `YOLOX-nano` ~0.91M params) exported to ONNX (`640x640` or `416x416`) run efficiently on modern x86_64/ARM64 CPUs via `onnxruntime` without PyTorch or CUDA in the production container (`SRC-015`, `SRC-016`).
- **CRITICAL Licensing Discovery (`CONFIRMED`, `SRC-015`):** Ultralytics `YOLOv8` is licensed under **AGPL-3.0**, and exporting weights to ONNX does **not** remove AGPL-3.0 derivative obligations for networked applications unless an Enterprise License is purchased. However, for an open-source hackathon submission published publicly under AGPL-3.0, network source disclosure is naturally satisfied—OR the team can choose Apache-2.0 **YOLOX-nano** / **RT-DETR** to maintain a pure MIT/Apache-2.0 repository (`ADR-007`).

---

## 4. Wokwi Embedded Simulation Feasibility Research

- **ESP32 + Virtual Wi-Fi (`CONFIRMED`, `SRC-017`, `SRC-018`):** Wokwi's `board-esp32-devkit-c-v4` connects automatically to the open virtual AP `Wokwi-GUEST` (IP `10.10.0.2` on Public Gateway), supporting outbound TCP/HTTP/HTTPS/MQTT/WebSockets from anonymous browser sessions.
- **SNTP Requirement for HTTPS (`CONFIRMED`, `SRC-018`):** Simulated ESP32 firmware using TLS/HTTPS should sync time via SNTP (`configTime()`) before TLS certificate checks (or document `.setInsecure()` strictly for hackathon demo endpoints if needed, though proper root CA / SNTP is cleaner).
- **Inbound Connection Limitation (`CONFIRMED`, `SRC-017`):** Public anonymous browser simulations cannot accept inbound HTTP connections from a user's browser or connect to `localhost` without a paid Private Gateway. Therefore, **outbound HTTPS polling** (`GET /api/v1/device/command`, `POST /api/v1/device/telemetry`) to the deployed cloud backend is the simplest reliable live-sync architecture—with full standalone Wokwi fallback!
- **Automation & CI Limits (`CONFIRMED`, `SRC-018`):** `wokwi-cli` supports YAML automation scenarios (`--scenario`, alpha) with `WOKWI_CLI_TOKEN` (`wok_` prefix). Free Community tier provides **50 CI minutes per rolling 30 days** and a **5-minute wall-clock limit per run**, which easily accommodates short automated regression runs (<60s each).
- **Component Support (`CONFIRMED`, `SRC-017`):** `wokwi-hc-sr04`, `wokwi-servo`, `wokwi-led`, `wokwi-buzzer`, `wokwi-pushbutton`, `board-ssd1306`, and `wokwi-resistor` are all native Wokwi parts.
- **Iframe Embedding Caution (`INFERRED`, `SRC-017`):** Wokwi supports `/embed` URLs for sharing, but framing policies/browser CSPs can vary; PyroGate's dashboard will provide a prominent **"Open Interactive Hardware Simulation"** external link (`target="_blank"`) as the guaranteed primary path and test `/embed` compatibility before optionally embedding.

---

## 5. Technical Audit of Legacy Assets (`PyroGate.pdf` Findings)

Independent review of `PyroGate.pdf` revealed five critical engineering issues that this planning base resolves:

1. **Deadline Timezone Mismatch:** PDF conflated `9:00 PM PST` with `23:59 UTC` (5-hour error; resolved in `ADR-001`).
2. **Safety Policy Bugs:** PDF Python snippet had loop-order hazard bypass risk, an undocumented `[0.65, 0.70)` deadzone, no multi-frame voting code, and a `422` vs. `RESCAN_HOLD` contradiction (resolved in `ADR-002`).
3. **Class Naming Inconsistency:** `vape` (p.12) vs. `vape_device` (p.14) (standardized to `vape_device` in `ADR-003`).
4. **ESP32 Pin Conflict:** PDF Arduino Uno pins `6, 7, 9, 11, 12` overlap ESP32 internal SPI flash pins `GPIO 6–11` (fatal boot crash on ESP32; resolved via safe ESP32 GPIO map in `ADR-004`).
5. **Watchdog Mismatch:** PDF text said `2s` while code checked `> 2500` ms without resetting LEDs (standardized to `2500 ms` with full LED/servo safe state in `ADR-006`).
