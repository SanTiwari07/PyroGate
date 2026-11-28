# Embedded Firmware Architecture — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Shared Firmware Core Strategy

The project lives in `wokwi/PyroGate/`. Its header-only `sketch/pyrogate_policy.h` contains the platform-independent controller, command validation, state-to-output mapping, E-stop latch, and watchdog. `sketch/sketch.ino` adapts it to ESP32 GPIO, ultrasonic interrupts, servo PWM, buzzer, OLED, and Serial Monitor. The opt-in connected build adds `sketch/connected_transport.h` as a separate FreeRTOS task. The same controller can support a future physical HAL.

---

## 2. Firmware Modules

| Module | Responsibility |
| :--- | :--- |
| `Controller` (`pyrogate_policy.h`) | Tracks safety state, accepted sequence, communication timer, and actuation dwell. Separates periodic updates from command application. |
| `UltrasonicDriver` | Non-blocking periodic HC-SR04 ping every `120 ms` with interrupt-driven echo capture and a `25000 us` timeout. |
| `ActuatorHAL` | Maps `SafetyState` to physical/virtual outputs (Servo angle, Red/Green/Yellow LEDs, Buzzer tone pattern, SSD1306 OLED). |
| `SerialTransport` | Reads newline-delimited 1-byte (`Q`/`R`/`H`/`E`/`X`/`P`) or JSON commands at `115200` baud; emits structured JSON event telemetry. |
| `connected_transport.h` (ESP32) | Connects to `Wokwi-GUEST` and syncs time. Uses the configured root CA for TLS, aims for 500 ms polls and 1000 ms telemetry, and sends on state or acknowledgement changes. It hands parsed messages to the control loop through a bounded queue. |

---

## 3. State Machine & Command Validation Rules

### Allowed Commands
- `'Q'` → `DIVERT_QUARANTINE` (`0°` Servo, Red LED ON, Buzzer pulse)
- `'R'` → `ALLOW_RECYCLE` (`180°` Servo, Green LED ON, Buzzer OFF)
- `'H'` → `RESCAN_HOLD` (`90°` Servo, Yellow LED ON, Buzzer OFF)
- `'E'` → `EMERGENCY_STOP` (`90°` Servo, Red LED ON + Buzzer alert, latches `estopLatched = true`)
- `'X'` → `RESET_ESTOP` (only succeeds if physical `btn_estop` is released/`HIGH`; transitions to `IDLE` `90°`)
- `'P'` → `HEARTBEAT` (refreshes `lastValidCommMs` without forcing servo change if already `IDLE`)

### Rejection Rules (Scenario 7)
1. **E-Stop Lockout:** While `estopLatched == true`, any `'Q'`, `'R'`, or `'H'` command is rejected (`EMIT: ESTOP_ACTIVE_REJECTED`) and servo remains at `90°`.
2. **Stale / Expired Command:** If `ageMs > ttlMs` (`2000 ms`) or `seq <= lastSeq` (for non-zero seq), reject (`EXPIRED_CMD` / `STALE_SEQ`).
3. **Malformed Input:** Any byte outside `{Q, R, H, E, X, P}` or invalid JSON fails cleanly (`INVALID_CMD`) with zero servo motion.

---

## 4. Watchdog, Emergency Stop & Error Recovery

- **Watchdog (`ADR-006`):** Standardized at **`2500 ms`**. Whenever `Wi-Fi Sync` or `Host Serial` mode is active and `millis() - lastValidCommMs > 2500`, controller transitions to `COMM_FAULT_SAFE`:
  - `servo.write(90)`
  - `LED_YELLOW = HIGH`, `LED_RED = LOW`, `LED_GREEN = LOW`, `BUZZER = OFF`
  - Emits `{"event":"WATCHDOG_TIMEOUT","state":"COMM_FAULT_SAFE","servo_deg":90}` once per transition (not spamming serial every loop!).
- **Operating mode:** The standalone build retains its serial controls and 2.5-second diversion dwell. The connected build never switches modes on a link failure. It accepts only fixture routes over HTTPS and accepts E-stop (`E`) and reset (`X`) locally. The connected controller checks command, route, angle, boot ID, sequence and lease, including request transit and queue time. A routing pulse ends at the earlier of lease expiry or object loss. Empty authenticated polls refresh the communication watchdog and can return a communication fault to safe idle.
- **Emergency Stop (`btn_estop`):** Debounced `30 ms` active-LOW check on `GPIO 33` (and hardware interrupt flag so even brief presses are latched immediately!). Requires button release + `'X'` command (or 3-second hold-to-reset option disabled during automated test so explicit reset is verifiable).
- **Recovery (Scenario 8):** Exiting `COMM_FAULT_SAFE` requires receiving a valid non-expired `'P'`/`'H'`/`'Q'`/`'R'` command; exiting `EMERGENCY_STOP` requires `btn_estop == HIGH` AND valid `'X'` reset command.

---

## 5. Physical vs. Simulated Behavior Differences

| Aspect | Wokwi Simulation | Physical ESP32 / Uno |
| :--- | :--- | :--- |
| **HC-SR04 Noise** | Clean deterministic distance set by UI slider or YAML scenario | Real acoustic jitter / multipath echoes (apply 3-sample median filter in `UltrasonicDriver`!) |
| **Servo Power & Inertia** | Instantaneous idealized rotation (`wokwi-servo`) | Mechanical travel ~200–350 ms; requires external 5V rail to prevent ESP32 brownout reset! |
| **Wi-Fi Stack** | `Wokwi-GUEST` virtual AP (`10.10.0.2`), no ICMP | Real WPA2 SSID credentials (never hardcoded—use Wi-Fi provisioning or local `secrets.h` gitignored). |

---

## 6. Build & Compilation Instructions

Run the PowerShell build from the repository root with Arduino CLI and the documented ESP32 core and libraries installed.

`pwsh -NoProfile -File .\wokwi\PyroGate\build.ps1`

See the [Wokwi guide](../wokwi/PyroGate/README.md) for the exact dependencies and simulator launch instructions.
