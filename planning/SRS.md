# Software Requirements Specification (SRS) — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. System Purpose

The PyroGate software system provides real-time optical hazard perception, deterministic safety policy enforcement, immutable-style event auditing, operator visualization, remote Digital Twin kinematics, and embedded controller orchestration for pre-compaction lithium-battery interdiction at recycling intake chutes.

---

## 2. Software Boundaries

### Inside Software Boundary
- Web Client (React 19 + TypeScript + Vite SPA): camera/upload capture, live bounding-box overlay, Recharts telemetry, SVG Digital Twin, Hardware Simulation status panel, Quarantine Review Queue, optional Chrome Web Serial bridge.
- API & Inference Server (FastAPI + Python 3.11/3.12): image validation, OpenCV Laplacian blur computation, ONNX Runtime CPU inference, deterministic safety state machine, SQLite audit persistence, device command/telemetry broker, YOLO/JSONL & CSV export.
- Embedded Firmware (`wokwi/PyroGate/` & shared core): ESP32/Arduino C++ non-blocking loop handling HC-SR04 polling, servo PWM actuation, LEDs/buzzer, OLED display, E-Stop interrupt/debounce, 2500 ms watchdog, and Wi-Fi HTTPS / Serial command handling.

### Outside Software Boundary
- Physical chute fabrication, fire suppression sprinklers, X-ray/CT imaging hardware, cloud GPU clusters, and external LLM APIs (explicitly excluded at runtime).

---

## 3. Functional Behavior

1. **Image Ingestion & Validation:** Accept multipart/form-data image (`<= 5 MB`, MIME `image/jpeg`, `image/png`, `image/webp`; magic-byte verified via OpenCV/Pillow decode). Reject invalid/corrupt payloads with HTTP `400`/`422` JSON errors without crashing or altering servo state.
2. **Quality Gate:** Compute grayscale variance of Laplacian (`cv2.Laplacian(gray, cv2.CV_64F).var()`). If `blur_var < 80.0`, bypass unsafe actuation, log `RESCAN_HOLD`, and emit `servo_deg = 90`.
3. **ONNX Inference:** Resize/letterbox RGB frame to `640x640`, normalize `[0, 1]`, run `onnxruntime.InferenceSession` on `CPUExecutionProvider`, apply NMS (`iou=0.45`, `conf_min=0.25`), return normalized bounding boxes `[x1, y1, x2, y2]` and class probabilities.
4. **Deterministic Safety Gate:** Execute `evaluate_safety_gate()` strictly per [SAFETY_AND_SECURITY.md](./SAFETY_AND_SECURITY.md). In live continuous stream mode, apply 3-frame temporal voting buffer before emitting `ALLOW_RECYCLE`; hazards bypass smoothing immediately.
5. **Audit Persistence:** Compute canonical JSON payload + `SHA-256(prev_hash + "|" + canonical_payload)` and append row to `inspection_events` in SQLite.
6. **Device Orchestration:** On `DIVERT_QUARANTINE`, `ALLOW_RECYCLE`, or `RESCAN_HOLD`, enqueue time-bounded command (`Q`/`R`/`H`, `ttl_ms=2000`, monotonic `seq`) for polling by Wokwi ESP32 (`/api/v1/device/command`) and send immediately over Web Serial if connected.

---

## 4. Inputs and Outputs

| Interface | Inputs | Outputs |
| :--- | :--- | :--- |
| **Inspection API** | Multipart image bytes, optional `thermal_delta_c` (float), `is_simulated_thermal` (bool), `source_mode` (enum) | Decision (`DIVERT_QUARANTINE`, `ALLOW_RECYCLE`, `RESCAN_HOLD`), `servo_deg` (`0`/`90`/`180`), `reason`, `detections[]`, `blur_var`, `latency_ms`, `sha256_hash` |
| **Device Telemetry API** | `device_id`, `distance_cm`, `servo_deg`, `safety_state`, `estop_active`, `watchdog_ok`, `source_mode` | `200 OK` ack + current server sync timestamp |
| **Device Command API** | `device_id`, `last_seq` | `cmd` (`Q`/`R`/`H`/`E`/`X`/`P`), `seq`, `ttl_ms`, `expired` boolean |
| **Serial Protocol** | ASCII single-byte or JSON line (`Q`, `R`, `H`, `E`, `X`, `P`) at `115200` baud | JSON event lines (`DROP_DETECTED`, `STATE_CHANGE`, `WATCHDOG_TIMEOUT`, `ESTOP_TRIGGERED`, `INVALID_CMD`) |

---

## 5. External Interfaces

- **Browser MediaDevices API (`navigator.mediaDevices.getUserMedia`):** Optional live webcam capture at 640x480.
- **Browser Web Serial API (`navigator.serial`):** Chromium-only optional bridge to local physical ESP32/Arduino USB port (`115200` baud).
- **Wokwi Public IoT Gateway (`Wokwi-GUEST`):** Simulated ESP32 outbound HTTPS GET/POST requests to deployed backend URL.
- **Wokwi CLI (`wokwi-cli`):** Local/CI headless test runner driving `diagram.json` and YAML scenarios.

---

## 6. Performance Requirements

- **Model Load Time:** `< 3.0 s` on container startup.
- **Frame Inference + FSM Latency:** P50 `<= 100 ms`, P95 `<= 150 ms` on 2-vCPU/student-laptop CPU (`640x480` input).
- **API Throughput:** Sustain `>= 5` inspections/second single-worker without unbounded memory growth over 100 consecutive frames (`TC-024`).
- **Frontend Render:** UI transition to updated Digital Twin angle `<= 200 ms` after response receipt.

---

## 7. Reliability Requirements

- **Crash Isolation:** Corrupt image, missing optional fields, or Web Serial failure must never terminate the FastAPI process or freeze the React UI.
- **Watchdog Recovery:** Hardware controller automatically reverts servo to `90°` (`COMM_FAULT_SAFE`) within `2500 ms` of command silence.
- **Offline / Cold-Start Resilience:** Frontend displays explicit health indicator (`/healthz` poll) and switches seamlessly to Digital Twin / standalone Wokwi instructions if cloud backend is cold-starting.

---

## 8. Compatibility Requirements

- **Browsers:** Chrome 110+, Edge 110+ (full features including Web Serial); Firefox 115+, Safari 16+ (full AI inspection, Digital Twin, and Wokwi link; Web Serial gracefully disabled with informative badge).
- **Server Runtime:** Python `3.11` or `3.12` on Linux x86_64/ARM64 Docker container (and Windows 11 local dev).
- **Firmware Toolchain:** Arduino framework for ESP32 (`espressif32` via PlatformIO or Arduino CLI) and optional Arduino AVR (`arduino:avr:uno`) for legacy benchtop fallback.

---

## 9. Data Requirements

- Store inspection metadata, bounding boxes, operator review labels, device telemetry snapshots, and SHA-256 chain hashes in SQLite (`WAL` mode enabled).
- Store uploaded/quarantined frame thumbnails locally on bounded disk path (`data/frames/`, capped retention or configurable max count for free-tier cloud safety).
- Never persist raw webcam video streams continuously; capture discrete frames only on trigger or interval.

---

## 10. Error Handling

- Standardized JSON error schema across all endpoints: `{"error": {"code": "...", "message": "...", "detail": ...}}`.
- HTTP `400`: Malformed request / empty file.
- HTTP `413`: Payload exceeds `5 MB`.
- HTTP `422`: Invalid schema / unreadable non-image file.
- HTTP `404`: Missing `event_id` in review endpoint.
- HTTP `503`: ONNX model not initialized or DB unreachable (`/healthz`).

---

## 11. Security Requirements

- Zero dynamic SQL string concatenation; use parameterized queries exclusively (`SQLite` via `sqlite3` / `SQLAlchemy` Core).
- Restrict CORS origins via environment variable `CORS_ALLOWED_ORIGINS`.
- Validate command sequences and TTL (`ttl_ms <= 2000`) on firmware before actuation; reject stale or malformed commands (`STC-007`).
- No hardcoded API keys or credentials in source code or Wokwi public `sketch.ino`; use scoped device demo tokens or rate-limited public demo endpoints with input sanitization.

---

## 12. Hardware-Software Interaction & System Constraints

- Probabilistic AI outputs never map directly to GPIO pins. Only validated state-machine decisions (`Q`, `R`, `H`) issue actuation commands.
- Wokwi public simulations run in the judge's browser and **cannot** connect to `localhost` or browser Web Serial; therefore, Wokwi ESP32 integration uses outbound HTTPS to the public deployed backend URL (or runs standalone interactive mode if disconnected).
- Free-tier cloud hosting constraints (ephemeral container storage, 512 MB–1 GB RAM, cold starts) require compact ONNX weights (`~6–12 MB`) and lightweight Python dependencies (no full PyTorch runtime inside production Docker image—use `onnxruntime` + `opencv-python-headless` + `numpy`!).

---

## 13. Requirement Dependencies

`FR-002` (ONNX inference) depends on `TASK-006` (model export) → feeds `FR-003..FR-007` (Safety FSM) → feeds `FR-008` (Audit ledger) + `FR-009` (Digital Twin) + `FR-010/FR-012` (Wokwi ESP32).
