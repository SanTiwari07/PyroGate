# Safety and Security Engineering — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Mandatory Disclaimer:** PyroGate is a software and low-cost prototype reference architecture. **It is NOT certified industrial fire-prevention, explosion-proof (ATEX/NEC), or active fire-suppression equipment.**

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Safety-Critical Contradictions Resolved (`PyroGate.pdf` Audit)

| Issue Found in `PyroGate.pdf` | Risk If Left Unresolved | Canonical Resolution (Logged in `DECISION_LOG.md`) |
| :--- | :--- | :--- |
| **Loop-Order Hazard Bypass (p.12)** | If a frame contained `pet_bottle (0.85)` and `li_ion_cell (0.45)`, iterating linearly could return early or behave inconsistently. | `ADR-002`: Evaluate ALL detections in priority passes: (1) any `HAZARD >= 0.55` → `DIVERT_QUARANTINE`, (2) any box in `[0.35, 0.65)` → `DIVERT_QUARANTINE`, (3) `RECYCLABLE >= 0.70` → `ALLOW_RECYCLE`. |
| **Undocumented `[0.65, 0.70)` Deadzone (p.12)** | Recyclables scoring `0.67` silently fell out of all branches without an explicit reason code. | `ADR-002`: Explicit `RESCAN_HOLD` (`90°`, `reason="SUBTHRESHOLD_RECYCLE"`). |
| **Blur Check `422` vs. `RESCAN_HOLD` Conflict (p.12)** | Table said blur `< 80` returns HTTP 422, while code & test matrix expected `RESCAN_HOLD (90°)`. | `ADR-002`: Valid image with `blur_var < 80.0` returns HTTP `200` with `decision="RESCAN_HOLD"`, `servo_deg=90`, logged in ledger. HTTP `422` is strictly for unreadable/non-image payloads. |
| **Class Name `vape` vs `vape_device` (p.12 vs p.14)** | Model class mismatch could cause a missed vape hazard (`KeyError` / missed `HAZARD_CLASSES` lookup)! | `ADR-003`: Canonicalize to `vape_device` everywhere and enforce startup validation check against `models/metadata.json`. |
| **Watchdog `2s` vs `2500 ms` + Stuck LEDs (p.13)** | Prose said `2s`, code said `2500 ms`, and Red/Green LEDs stayed lit after watchdog timeout. | `ADR-006`: Standardize at `2500 ms`; watchdog turns Red/Green OFF, Yellow ON, and moves servo to `90°` Closed. |

---

## 2. Deterministic Safety State Machine & Policy Rules

1. **Non-AI Gate Authority:** Probabilistic detections never drive actuators directly.
2. **Fail-Safe Default Angle:** `90°` (`CLOSED / HOLD`) on boot, empty frame, blur failure, watchdog timeout, and Emergency Stop.
3. **Asymmetric Risk Bias:** False negatives (battery → recycling) risk fires; false positives (can → quarantine) cost only manual review. Therefore `[0.35, 0.65)` uncertainty **always** diverts to Quarantine (`0°`), never Recycling (`180°`).
4. **3-Frame Temporal Voting (Live Stream):** `ALLOW_RECYCLE` requires `>= 2` consecutive clean votes across 3 frames; `DIVERT_QUARANTINE` triggers instantaneously on `1` frame.

---

## 3. Threat Model & Failure Mode Behavior

| Failure / Threat | Impact | Deterministic Behavior |
| :--- | :--- | :--- |
| **Corrupt / Zero-Byte / Spoofed File Upload** | Parser crash or DoS | Reject size `> 5 MB` (`413`), zero-byte (`400`), failed `cv2.imdecode` (`422`); gate untouched. |
| **Camera Disconnected / Blank Frame** | Missed object | Empty detections → `RESCAN_HOLD` (`90°`), `NO_OBJECT_DETECTED`. |
| **Sensor Failure (`HC-SR04` timeout / `0 cm` stuck)** | Missed trigger or infinite trigger | Firmware caps `pulseIn` timeout (`25 ms`), treats `0` / out-of-range (`<2` or `>400 cm`) as invalid sensor read (`SENSOR_FAULT`), refuses `ALLOW_RECYCLE`. |
| **Backend / Network Loss** | Stale or missing commands | Firmware `2500 ms` watchdog enters `COMM_FAULT_SAFE` (`90°`, Yellow LED). |
| **Hardware USB Disconnection (P1)** | Loss of physical actuator | UI catches Web Serial error, switches to Digital Twin; physical MCU watchdog resets to `90°` within `2.5 s`. |
| **Power Loss (Physical Rig)** | Loss of torque | Servo loses holding PWM; mechanical baffle design must gravity-bias or spring-bias toward `90°` Closed / Quarantine (`HARDWARE.md`). |
| **SQL Injection / XSS** | Ledger corruption / script execution | Parameterized SQLite queries exclusively; Pydantic strict enums; React auto-escaping. |
| **Replay / Spoofed Stale Commands** | Delayed wrong-bin actuation | Commands include monotonic `seq` + `ttl_ms = 2000`; firmware drops expired or out-of-order `seq`. |

---

## 4. API Security, Secrets, Dependencies & Privacy

The ADR-014 simulator profile uses distinct temporary device and operator tokens. The public HTTPS ingress forwards only authenticated device polling and telemetry requests to the local app. Fixture selection and access to inspection records stay local. The controller checks the command lease, sequence, sensor and E-stop without waiting for network I/O. Use ephemeral tokens exclusively for the isolated simulation. [Connected API profile](API_SPECIFICATION.md#7-connected-wokwi-development-profile)

- **Secrets Management:** Zero secrets in Git; `.env` gitignored; `DEVICE_DEMO_TOKEN` (optional scoped header for manual test command route) and `CORS_ALLOWED_ORIGINS` injected via environment variables.
- **Rate Limiting:** `30 req/min` on `/api/v1/inspect` and `120 req/min` on device routes to prevent CPU exhaustion on free-tier hosting.
- **Dependency Hygiene:** Pin exact versions in `requirements.txt` and `package-lock.json`; run `pip-audit` / `npm audit` before release (`TASK-026`).
- **Privacy:** Continuous webcam video is never recorded; only single inspection snapshots (bounded ring buffer, max 500 frames) are stored locally for the Quarantine Review Queue, with no user PII collected.
