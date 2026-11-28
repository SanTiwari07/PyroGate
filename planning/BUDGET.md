# Project Budget & Resource Plan — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


This document separates **Prototype Hardware Bill of Materials (BOM)** from **Total Hackathon Development & Operational Costs**.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Hardware Prototype BOM (Target <$50)

| Item | Quantity | Minimum (Using Wokwi + Existing Parts) | Expected (If Physical P1 Built) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| USB Webcam / Laptop Cam | 1 | \$0 (existing) | \$0 (existing) | Required for live camera demo |
| Microcontroller (`ESP32` or `Arduino Uno`) | 1 | \$0 (Wokwi virtual ESP32) | \$0–\$10 | `SmartDustBin` Arduino Uno may already be owned (`OQ-005`) |
| `HC-SR04` Ultrasonic Sensor | 1 | \$0 (Wokwi) | \$0–\$2 | Reused from `SmartDustBin` or ~\$2 |
| `MG995` / `SG90` Servo Motor | 1 | \$0 (Wokwi) | \$0–\$6 | Reused from `SmartDustBin` or ~\$4–\$6 |
| LEDs (R/G/Y), 220Ω Resistors, Buzzer, Pushbutton, OLED | Set | \$0 (Wokwi) | \$5 | Optional benchtop extras |
| Cardboard / Acrylic Y-Chute + Metal Bucket | 1 | \$0 (Skipped if P0-only) | \$5–\$8 | Inert prop filming rig |
| **Hardware BOM Subtotal** | — | **\$0** | **\$10–\$31** | Strictly `< $50` ceiling |

---

## 2. Cloud, API, Software & Dataset Expenses

| Expense Category | Minimum Viable Tier | Expected Tier | Maximum Cap | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Wokwi Simulation & `wokwi-cli`** | \$0 (Community Free Tier) | \$0 | \$0 | Unlimited public browser sims; 50 CI min / 30d |
| **Frontend Hosting (Vercel)** | \$0 (Hobby Free Tier) | \$0 | \$0 | Static Vite bundle + HTTPS |
| **Backend Hosting (HF Spaces / Render / Deployxa)** | \$0 (Free Tier) | \$0 | \$0 | Zero GPU API fees; CPU ONNX inside container |
| **Training Compute (Colab / Local CPU/GPU)** | \$0 (Free Colab T4 / Local) | \$0 | \$0 | 60–80 epochs nano model trains in <30 min on free T4 |
| **External Paid APIs (OpenAI, etc.)** | \$0 | \$0 | \$0 | **Explicitly zero runtime LLM APIs** |
| **Datasets (TACO, TrashNet, Roboflow)** | \$0 | \$0 | \$0 | Open-source datasets + safe inert prop photos |
| **Domain Name (Optional)** | \$0 (`.vercel.app`) | \$0 | \$12 | Optional; not needed for Devpost |
| **Total Development & Ops Cost** | **\$0** | **\$10–\$31** | **\$43** | Fits `PyroGate.pdf` `\$0–\$20` out-of-pocket constraint when reusing existing Uno/servos |

---

## 3. Cost-Saving & Recurring Cost Notes

- **Zero Recurring Cloud Burn:** Edge/CPU ONNX inference eliminates per-request LLM/GPU token fees; free-tier static + container hosting carries **\$0/month** recurring hackathon cost.
- **If Exceeding Budget:** Drop P1 physical hardware purchases entirely (`\$0` cash outlay) and deliver 100% via **Wokwi ESP32 Simulation + Browser SVG Digital Twin + Live CPU ONNX**.
