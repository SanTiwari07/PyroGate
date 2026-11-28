# Wokwi Hardware Simulation Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Platform:** [https://wokwi.com/](https://wokwi.com/) | **Docs:** [https://docs.wokwi.com/](https://docs.wokwi.com/)  
**Priority:** **P0 Mandatory Core Deliverable**

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Simulation Objectives

1. Provide remote Arbiter Hacks V1 judges an interactive, zero-hardware-required public URL demonstrating PyroGate's complete embedded controller behavior.
2. Execute real compiled ESP32 C++ firmware (`sketch.ino` + shared core) enforcing deterministic safety states, ultrasonic object detection, servo chute diversion, LEDs, buzzer alarm, OLED telemetry, emergency stop, and `2500 ms` watchdog fail-safe recovery.
3. Support live integration with the deployed FastAPI backend via Wokwi's `Wokwi-GUEST` virtual Wi-Fi (when online) **and** full standalone interactive operation via Serial/virtual controls so the simulation never depends on fragile external tunnels.
4. Enable automated regression testing via `wokwi-cli` YAML scenarios ([SIMULATION_TESTING.md](./SIMULATION_TESTING.md)).

---

## 2. Microcontroller Selection & Justification (`ADR-004`)

| Criterion | Arduino Uno (`ATmega328P`) | ESP32 DevKitC v4 (`board-esp32-devkit-c-v4`) |
| :--- | :--- | :--- |
| **Network Connectivity in Wokwi** | None (USB Serial only; **cannot** reach browser Web Serial or deployed backend from public Wokwi URL) | Built-in `Wokwi-GUEST` Wi-Fi (`10.10.0.2`) supporting outbound HTTP/HTTPS/MQTT directly in judge's browser |
| **Remote Judge Interactivity** | Manual Serial Monitor typing only | **Both** automatic HTTPS command/telemetry sync with deployed PyroGate backend AND manual Serial/button controls |
| **GPIO & I2C OLED Support** | Limited pins (`0/1` shared with UART); tight 2 KB RAM with SSD1306 + JSON | Abundant GPIOs, 520 KB SRAM, native hardware I2C (`GPIO 21/22`) for `board-ssd1306` |
| **Wokwi & Physical Cost** | \$0 Wokwi / ~\$5–\$10 physical | \$0 Wokwi / ~\$6–\$12 physical |
| **Selection** | Fallback for physical benchtop only | **SELECTED PRIMARY** |

---

## 3. Supported Wokwi Components & Complete Circuit Design

All parts verified against official Wokwi component library (`SRC-017`):

| Part ID (`diagram.json`) | Wokwi Type | Purpose | Attributes |
| :--- | :--- | :--- | :--- |
| `esp` | `board-esp32-devkit-c-v4` | Main controller & `Wokwi-GUEST` Wi-Fi | Standard ESP32 DevKitC v4 |
| `sonar` | `wokwi-hc-sr04` | Chute intake distance sensor (interactive slider 2–400 cm) | `distance: 35` (initial idle > 15 cm) |
| `servo` | `wokwi-servo` | Chute diverter baffle (`0°` Quar, `90°` Closed, `180°` Recyc) | `horn: "single"` |
| `red` | `wokwi-led` | Quarantine / E-Stop active indicator | `color: "red"` |
| `green` | `wokwi-led` | Verified Clean Recycle indicator | `color: "green"` |
| `yellow` | `wokwi-led` | Hold / Uncertain / Watchdog Comm Fault indicator | `color: "yellow"` |
| `r_red`, `r_green`, `r_yellow` | `wokwi-resistor` | Current-limiting resistors (`220` Ohm) | `value: "220"` |
| `buzzer` | `wokwi-buzzer` | Hazard & E-Stop audible alarm | `mode: "smooth"`, `volume: "0.7"` |
| `btn_estop` | `wokwi-pushbutton` | Emergency Stop momentary button | `color: "red"`, `label: "E-STOP"`, `key: "e"` |
| `oled` | `board-ssd1306` | 128x64 I2C status screen (State, Angle, Dist, Mode) | `i2cAddress: "0x3c"` |

### Circuit Connections (`diagram.json` Pin Mapping)
- `esp:5V` → `sonar:VCC`, `servo:V+` (red)
- `esp:3V3` → `oled:VCC` (red)
- `esp:GND.1` / `esp:GND.2` → `sonar:GND`, `servo:GND`, `oled:GND`, `buzzer:1`, `btn_estop:2.l`, `r_red:2`, `r_green:2`, `r_yellow:2` (black)
- `esp:4` → `sonar:TRIG` (purple)
- `esp:5` → `sonar:ECHO` (blue)
- `esp:18` → `servo:PWM` (orange)
- `esp:25` → `red:A`, then `red:C` → `r_red:1`
- `esp:26` → `green:A`, then `green:C` → `r_green:1`
- `esp:27` → `yellow:A`, then `yellow:C` → `r_yellow:1`
- `esp:14` → `buzzer:2`
- `esp:33` → `btn_estop:1.l` (`INPUT_PULLUP`)
- `esp:21` → `oled:SDA`, `esp:22` → `oled:SCL`

---

## 4. Canonical V0.1 Project Directory

The existing `wokwi/PyroGate/` project contains the browser circuit, `sketch/sketch.ino`, its sibling policy header, libraries, PowerShell compile script, and simulator configuration. See its [README](../wokwi/PyroGate/README.md) for build and browser launch steps, and [browser evidence](../wokwi/PyroGate/evidence/browser-verification.md) for exercised scenarios.

---

## 5. Backend Integration Strategy & Public Gateway Verification

The [ADR-014 development profile](DECISION_LOG.md#adr-014--connected-wokwi-development-profile) implements this pathway through an authenticated relay to the local application. The separate standalone build remains available. See the [connected runbook](../wokwi/PyroGate/README.md#connected-wokwi-development) for current behavior, credential setup, and the observed gateway failure.

### Why Web Serial Cannot Bridge to Wokwi Browser
Browser Web Serial (`navigator.serial`) accesses host OS USB/COM serial ports. Wokwi runs simulated ESP32 firmware in WebAssembly inside `wokwi.com`, completely isolated from `navigator.serial`.

### Selected Live Sync Protocol: Outbound HTTPS Polling via `Wokwi-GUEST`
1. Simulated ESP32 connects to `Wokwi-GUEST` (open Wi-Fi, no password, DHCP `10.10.0.2`).
2. Firmware syncs SNTP (`configTime(0, 0, "pool.ntp.org")`) if TLS verification is enabled (or targets HTTPS deployed backend endpoint).
3. Every `500 ms` (or immediately on `DROP_DETECTED`), ESP32 calls `GET https://<DEPLOYED_BACKEND>/api/v1/device/command?device_id=wokwi-esp32-01&last_seq=<N>`.
4. When a judge runs an inspection on the PyroGate web dashboard (or sends a `MANUAL TEST INPUT` command), the backend queues `{cmd, seq, ttl_ms: 2000}`.
5. ESP32 receives the command, validates sequence & TTL, actuates Servo/LEDs/Buzzer/OLED, and posts `POST /api/v1/device/telemetry` with `source_mode: "WOKWI_SIMULATION"`.
6. **Note on Public Gateway Rate/Timeout & Proof of Concept (`TASK-015`):** During implementation, we will run an actual proof-of-concept test from public Wokwi (`wokwi.com`) to the deployed HTTPS backend. If cloud cold starts or gateway latency exceed `2500 ms` in shared Wokwi browser sessions, the firmware **automatically** falls back to **Standalone Interactive Mode** (driven by Serial `Q`/`R`/`H`/`E`/`X` commands + ultrasonic slider + E-Stop button) and displays `STANDALONE MODE` on the OLED—and the dashboard explicitly discloses the demonstration boundary without faking synchronization!

---

## 6. Mandatory 8 Simulation Scenarios

| Scenario | Trigger / Input | Expected Hardware & Firmware Behavior |
| :--- | :--- | :--- |
| **1. Idle** | Boot / `dist >= 15 cm` | Servo `90°` Closed; all 3 LEDs OFF (or standby heartbeat); buzzer OFF; OLED `IDLE 90d`. |
| **2. Clean Recyclable** | `dist < 15 cm` + valid `R` command | Servo `180°`; Green LED ON; Red/Yellow OFF; buzzer OFF; event logged. |
| **3. Battery Hazard** | `dist < 15 cm` + valid `Q` command | Servo `0°`; Red LED ON; buzzer alarm pulses; event logged. |
| **4. Uncertain Detection** | Valid `H` / `UNCERTAIN_FAIL_SAFE` (`0°` Quar or `90°` Hold) | Yellow LED ON (or Red+Yellow for uncertain quarantine); **never** moves to `180°` Recycle. |
| **5. Communication Failure** | Drop Wi-Fi / stop heartbeat `> 2500 ms` | Watchdog fires → `COMM_FAULT_SAFE` → Servo returns to `90°`, Yellow LED ON, Red/Green OFF, emits `WATCHDOG_TIMEOUT`. |
| **6. Emergency Stop** | Press `btn_estop` (`GPIO 33` LOW) or `E` cmd | Latch `EMERGENCY_STOP` → Servo `90°`, Red LED flashes/ON, buzzer alert; `Q`/`R` commands rejected until explicit `X` reset! |
| **7. Invalid Command** | Send malformed JSON, unknown byte `Z`, or expired `age_ms > ttl_ms` | Command rejected; emits `INVALID_CMD` / `EXPIRED_CMD`; servo stays safely closed (`90°`) or unchanged in safe state. |
| **8. System Recovery** | Restore heartbeat/comm OR send `X` after E-Stop released | Runs recovery check (`estop_pin == HIGH` + valid `P` ping) → clears fault → returns to `IDLE (90°)`. |

---

## 7. Public Sharing & Judge Interaction Instructions

- Publish Wokwi project publicly under team account and link prominently via **"Open Interactive Hardware Simulation"** in PyroGate's Hardware Simulation panel.
- Include clear 4-step instructions in `wokwi/PyroGate/README.md` and on the dashboard telling judges: (1) Click Green Play, (2) Click HC-SR04 to drag distance `< 15 cm`, (3) Run an image inspection on PyroGate (or type `Q`/`R`/`H`/`E`/`X` in Serial Monitor), (4) Press red `E-STOP` button (`e` key) to verify lockout & recovery.
- **Simulation Limitations Disclosure:** Wokwi models electrical logic and firmware timing only; it does not validate mechanical torque, real ultrasonic reflections, battery chemistry, or industrial fire safety.
