# Embedded Firmware Architecture — PyroGate

## 1. Shared Firmware Core Strategy

To avoid duplicating safety state-machine logic between the Wokwi ESP32 simulation and optional physical Arduino/ESP32 hardware, PyroGate isolates platform-independent logic into `simulation/shared_core/`:

- `pyrogate_policy.h` / `pyrogate_policy.cpp`: Pure C++11 deterministic state machine, command validator (`Q`, `R`, `H`, `E`, `X`, `P`), sequence deduplication, TTL expiry check, and `2500 ms` watchdog timer logic.
- `simulation/wokwi/sketch.ino`: ESP32 Hardware Abstraction Layer (HAL) wiring `ESP32Servo`, `WiFi` (`Wokwi-GUEST`), `HTTPClient`, `Adafruit_SSD1306`, `HC-SR04`, LEDs, buzzer, and `btn_estop` into `PyroGateController`.
- Optional physical Arduino Uno sketch (if needed for P1 USB Web Serial): thin Uno HAL calling the exact same `pyrogate_policy.cpp`!

---

## 2. Firmware Modules

| Module | Responsibility |
| :--- | :--- |
| `PyroGateController` (`shared_core`) | Holds `SafetyState`, `servoDeg`, `lastValidCommMs`, `lastSeq`, `estopLatched`; executes `step(nowMs, distanceCm, estopPressed)` and `applyCommand(cmd, seq, ageMs, ttlMs)`. |
| `UltrasonicDriver` | Non-blocking periodic HC-SR04 ping every `120 ms` (`pulseIn` capped at `25000 us` timeout so loop never stalls!). |
| `ActuatorHAL` | Maps `SafetyState` to physical/virtual outputs (Servo angle, Red/Green/Yellow LEDs, Buzzer tone pattern, SSD1306 OLED). |
| `SerialTransport` | Reads newline-delimited 1-byte (`Q`/`R`/`H`/`E`/`X`/`P`) or JSON commands at `115200` baud; emits structured JSON event telemetry. |
| `WifiSyncTransport` (ESP32) | Connects to `Wokwi-GUEST` (or configurable SSID via build flags), polls `/api/v1/device/command` every `500 ms` when enabled, posts `/api/v1/device/telemetry` on state change or every `2000 ms`. |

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
- **Standalone Mode Distinction:** If the user explicitly toggles Standalone Demo Mode (no backend URL reachable at boot after 3 retries), firmware marks `commMode = STANDALONE`, logs `STANDALONE_FALLBACK`, and allows local HC-SR04 + Serial + E-Stop testing while still enforcing a `2500 ms` hold-return after active diversion pulses (or explicit command reset).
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

### Using Arduino CLI (Reproducible Headless Build for `wokwi-cli`)
```bash
arduino-cli core install esp32:esp32
arduino-cli lib install "ESP32Servo" "ArduinoJson" "Adafruit SSD1306" "Adafruit GFX Library"
arduino-cli compile --fqbn esp32:esp32:esp32 --build-path simulation/wokwi/build simulation/wokwi
```
`wokwi.toml` points `firmware` and `elf` to `simulation/wokwi/build/wokwi.ino.bin` and `.elf` so `wokwi-cli` executes the exact compiled artifact.
