# Hardware Architecture & Physical Prototype Guide — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Scope Boundary:** Hardware simulation in **Wokwi** ([WOKWI_SIMULATION.md](./WOKWI_SIMULATION.md)) is **P0 Mandatory**. Physical hardware assembly using inert objects is **P1 Optional** and strictly non-certified.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Prototype vs. Industrial Equipment Disclaimer

PyroGate's <\$50 hardware BOM demonstrates pre-compaction chute logic and mechanical diversion using hobbyist components (`SG90`/`MG995` servo, `HC-SR04`, `ESP32`). **It is NOT certified industrial fire-prevention, explosion-proof, or fire-suppression equipment.** Industrial deployment requires IP65+ enclosures, UL/CE-rated power isolation, pneumatic or industrial-torque diverters, and compliant fire-containment hoppers.

---

## 2. Microcontroller Selection (`ADR-004`)

- **Primary Controller:** **ESP32 DevKitC v4** (`38-pin` / `30-pin` dev board). Selected because it runs identical Wi-Fi HTTPS polling inside Wokwi (`Wokwi-GUEST`) and supports USB Serial (`115200` baud) on a physical benchtop.
- **Legacy Compatibility (`SmartDustBin` Note):** An existing **Arduino Uno** (`ATmega328P`) from `SmartDustBin` can be used for a P1 local USB Web-Serial benchtop rig if an ESP32 is not on hand physically—using the separate Uno pin table below, while Wokwi runs ESP32!

---

## 3. Complete Hardware Bill of Materials (<$50 Target)

| Component | Model / Spec | Role | Est. Cost (USD) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Camera | USB 720p/1080p Webcam or Phone Cam | Captures `640x480` RGB frames at chute throat | \$0 (existing) | Browser `getUserMedia()` or upload |
| Microcontroller | ESP32 DevKitC v4 (or existing Arduino Uno) | Runs deterministic actuator & watchdog firmware | \$0–\$12 | \$0 in Wokwi; ~\$6–\$10 physical |
| Ultrasonic Sensor | `HC-SR04` (2–400 cm) | Triggers inspection when object enters `< 15 cm` | \$2 | Requires 5V->3.3V divider on ESP32 `ECHO` |
| Diverter Servo | `MG995` (metal gear recommended) or `SG90` | Rotates chute baffle (`0°` Quar, `90°` Hold, `180°` Recyc) | \$4–\$8 | External 5V supply recommended for physical `MG995` |
| Status LEDs + Resistors | 1x Red, 1x Green, 1x Yellow 5mm LED + 3x 220Ω | Visual state feedback | \$1 | Anode via 220Ω to GPIO |
| Piezo Buzzer | Active/Passive 3.3V–5V Buzzer | Audible alarm on `DIVERT_QUARANTINE` / `E-STOP` | \$1 | Driven via `tone()` / digital pin |
| E-Stop Pushbutton | Momentary tactile pushbutton (`INPUT_PULLUP`) | Immediate local safety halt (`EMERGENCY_STOP`) | \$1 | Hardware fail-safe control |
| OLED Display (Opt.) | `SSD1306` 128x64 I2C (`0x3C`) | Local state & distance readout | \$3 | Connects to ESP32 `GPIO 21/22` |
| Chute Rig | Cardboard/acrylic Y-chute + metal quarantine bin | Physical two-way diversion demonstration | \$5–\$10 | Built for inert-object demo video |
| **Total Incremental BOM** | — | — | **\$17–\$37** (<\$50 ceiling) | Well under \$50 target |

---

## 4. Canonical Pin Mapping & Electrical Compatibility

### 4.1 Primary Pin Mapping: ESP32 DevKitC v4 (Physical & Wokwi Identical)
*CRITICAL HARDWARE RULE: ESP32 `GPIO 6–11` are wired to internal SPI flash and MUST NOT be used (corrects `SmartDustBin` Uno pins `6, 7, 9, 11, 12` from `PyroGate.pdf`).*

| Signal | ESP32 GPIO | Direction | Physical Electrical Notes |
| :--- | :--- | :--- | :--- |
| `HC-SR04 TRIG` | `GPIO 4` | Output | 3.3V logic high reliably triggers most HC-SR04 modules |
| `HC-SR04 ECHO` | `GPIO 5` | Input | **MANDATORY on physical hardware:** 5V `ECHO` must pass through `1kΩ + 2kΩ` voltage divider (`~3.3V`) to protect ESP32 pin! |
| `SERVO PWM` | `GPIO 18` | Output (50Hz) | Power physical servo from dedicated 5V 2A rail (common GND with ESP32), NOT ESP32 3.3V pin |
| `LED_RED` | `GPIO 25` | Output | Through `220Ω` resistor to GND |
| `LED_GREEN` | `GPIO 26` | Output | Through `220Ω` resistor to GND |
| `LED_YELLOW` | `GPIO 27` | Output | Through `220Ω` resistor to GND |
| `BUZZER` | `GPIO 14` | Output | Passive piezo (`tone()` 2000 Hz) |
| `ESTOP_BTN` | `GPIO 33` | Input (`INPUT_PULLUP`) | Switch connects `GPIO 33` to `GND` (active `LOW`) |
| `OLED SDA / SCL` | `GPIO 21 / 22` | I2C | 3.3V native I2C (`0x3C`) |

### 4.2 Legacy Fallback Pin Mapping: Physical Arduino Uno (Web Serial Only)
If using existing `SmartDustBin` Arduino Uno hardware on benchtop (`TRIG=12`, `ECHO=11`, `SERVO=9`, `LED_RED=6`, `LED_GREEN=7`, `LED_YELLOW=5`, `BUZZER=4`, `ESTOP=2`), compile the shared firmware core with `#define TARGET_UNO` (serial-only mode, no Wi-Fi).

---

## 5. Hardware Calibration, Testing & Safety Rules

- **Servo Angle Calibration:** Verify physical baffle alignment at `90°` (horizontal closed block), `0°` (tilted toward fire-resistant metal quarantine bucket), and `180°` (tilted toward clean recycling bin) using inert plastic bottle and dummy cylinder props before filming.
- **Ultrasonic Calibration:** Confirm empty chute background distance `> 25 cm` so idle chute wall never falsely triggers `< 15 cm` drop detection.
- **Inert Testing Mandate:** Use **only** empty plastic bottles, empty aluminum cans, cardboard scraps, and inert/undamaged dummy battery props during physical testing. Never perform thermal, crush, or puncture tests on real batteries.
- **Digital Twin Fallback:** Whenever physical hardware is unplugged or Web Serial is unavailable, Browser Digital Twin + Wokwi simulation remain 100% operational.
