# Wokwi Hardware Simulation Testing Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Target Artifact:** `wokwi/PyroGate/` (`sketch.ino`, `diagram.json`, `wokwi.toml`, `scenarios/*.yaml`)
**Policy:** All simulation test results remain `UNTESTED` until executed via `wokwi-cli` or interactive Wokwi verification with saved evidence in `wokwi/PyroGate/evidence/`.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Automated Scenario Testing (`wokwi-cli`)

`wokwi-cli` supports YAML automation scenarios via `--scenario` (`SRC-018`, alpha feature). Note free Community tier quota: **50 CI minutes per rolling 30 days**, max **5-minute wall-clock per run**. Keep each scenario concise (`10–30 seconds` simulation time) so full regression consumes `< 3 minutes` of quota!

---

## 2. Complete Simulation Test Matrix (Covering All 8 Mandatory Scenarios)

| Test ID | Scenario | Preconditions | Stimulus / YAML Steps | Expected Serial & Hardware Result | Actual Result | Status | Evidence Path |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `STC-001` | **Scenario 1: Idle** | Boot complete | `hc-sr04` distance = `35 cm`; wait `1000 ms` | Servo = `90°`; Red/Green/Yellow LEDs OFF; Buzzer OFF; Serial prints `STATE:IDLE` | `—` | `UNTESTED` | `—` |
| `STC-002` | **Scenario 2: Clean Recyclable** | State `IDLE` | Set `ultrasonic` distance = `10 cm`; inject valid `R` command (`seq=1`) | Serial emits `DROP_DETECTED`; Servo moves `180°`; Green LED HIGH; Red/Yellow LOW | `—` | `UNTESTED` | `—` |
| `STC-003` | **Scenario 3: Battery Hazard** | State `IDLE` | Set `ultrasonic` distance = `10 cm`; inject valid `Q` command (`seq=2`) | Servo moves `0°`; Red LED HIGH; Buzzer active; Serial emits `DIVERT_QUARANTINE` | `—` | `UNTESTED` | `—` |
| `STC-004` | **Scenario 4: Uncertain Detection** | State `IDLE` | Set `ultrasonic` distance = `10 cm`; inject `H` (or `UNCERTAIN` hold) | Servo holds `90°`; Yellow LED HIGH; Green LED strictly LOW (never `180°`) | `—` | `UNTESTED` | `—` |
| `STC-005` | **Scenario 5: Comm Failure / Watchdog** | Active host sync; Servo at `180°` | Stop sending commands/heartbeats for `2700 ms` | Watchdog fires after `2500 ms`; Servo reverts to `90°`; Yellow LED HIGH; Green LOW; Serial `WATCHDOG_TIMEOUT` | `—` | `UNTESTED` | `—` |
| `STC-006` | **Scenario 6: Emergency Stop** | State `IDLE` or `ALLOW_RECYCLE` | Trigger `btn_estop` (`pressed: 1` for `200 ms`, release); then send `R` (`seq=3`) | Immediate `EMERGENCY_STOP`; Servo `90°`; Red LED ON; Buzzer alert; subsequent `R` rejected (`ESTOP_ACTIVE_REJECTED`) | `—` | `UNTESTED` | `—` |
| `STC-007` | **Scenario 7: Invalid / Stale Command** | State `IDLE` | Send `Z`, malformed `{bad`, and expired `{cmd:"R",seq:4,age_ms:2500,ttl_ms:2000}` | All 3 rejected (`INVALID_CMD` / `EXPIRED_CMD`); Servo remains `90°` | `—` | `UNTESTED` | `—` |
| `STC-008` | **Scenario 8: System Recovery** | In `EMERGENCY_STOP` or `COMM_FAULT_SAFE` | Ensure `btn_estop` released; send valid `X` + `P` heartbeat | Recovery checks pass; returns to `IDLE (90°)`; subsequent valid `R` succeeds | `—` | `UNTESTED` | `—` |
| `STC-009` | Sensor Range Validation | State `IDLE` | Set `ultrasonic` distance = `1 cm` (below 2 cm min) or `450 cm` | Firmware flags invalid read without unsafe `ALLOW_RECYCLE` | `—` | `UNTESTED` | `—` |
| `STC-010` | Duplicate Sequence Reject | `last_seq = 10` | Send `Q` with `seq = 10` | Rejected as `STALE_SEQ`; no double actuation | `—` | `UNTESTED` | `—` |
| `STC-011` | OLED Readout Accuracy | Simulation running | Transition `IDLE` → `Q` → `E` | OLED buffer updates State, Angle (`90d`/`0d`), Distance, and Mode | `—` | `UNTESTED` | `—` |
| `STC-012` | `Wokwi-GUEST` HTTPS sync | Device-only relay accessible over HTTPS | Boot connected ELF and queue the hazard fixture through the local operator route | ESP32 polls command, actuates `0°`, posts telemetry and acknowledgement | Gateway WebSocket failed before telemetry | `BLOCKED` | [Connected run](../wokwi/PyroGate/evidence/connected-verification.md) |
| `STC-013` | Offline connected startup | Public gateway unreachable | Boot connected ELF, trigger E-stop, release and send Serial `X` | Output holds at `90°`. E-stop remains local, and reset re-arms watchdog | Boot timeout, E-stop, reset, and second timeout observed at `90°` | `BROWSER VERIFIED` | [Connected run](../wokwi/PyroGate/evidence/connected-verification.md) |
| `STC-014` | Optional Physical Benchtop (P1) | Physical ESP32/Uno connected | Present inert bottle then dummy 18650 prop | Physical servo rotates `180°` then `0°`; unplug USB triggers UI Digital Twin fallback | `—` | `UNTESTED` | `—` |

---

## 3. Evidence Collection Protocol

For each passing run during implementation:
1. Save raw `wokwi-cli` stdout logs as `wokwi/PyroGate/evidence/stc_<id>.log`.
2. Capture screenshots of the Wokwi browser circuit in **Idle (`90°`)**, **Clean Recycle (`180°` Green)**, **Battery Quarantine (`0°` Red)**, and **Emergency Stop (`90°` Red/E-Stop)** states in `wokwi/PyroGate/evidence/`.
3. Record actual measured run date, firmware commit SHA, and pass/fail status in `SIMULATION_TESTING.md` and `PROGRESS.md`.
