# System Architecture — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## V0.5 guided inspection

FastAPI validates the input, runs the local detector when applicable, applies the deterministic policy, and saves the inspection in SQLite. React uses the inspection ID to load the analysis, decision, sorting stage and report independently. Only the explicit sorting action writes a controller execution. The original decision and the execution share an inspection ID.

Automatic mode prefers the authenticated Wokwi broker when telemetry, sensor state, operator credential and the command slot are ready. A running virtual session reserves the local controller mode until explicitly closed. The virtual controller owns its own boot, state, sensor and receipt. The same inspection cannot silently switch controllers after dispatch. A separate local run requires the connected command to remain unconfirmed after its lease and dwell.

The execution row records mode, boot, command ID, sequence and target. Its receipt contains the reported angle when the matched acknowledgement arrived. Web navigation reads those records. The existing firmware transport, simulation policy and hash-chained inspection payload remain independent of browser state. [API contract](API_SPECIFICATION.md#9-guided-inspection)



## 1. High-Level System Design

PyroGate enforces strict architectural isolation between **probabilistic computer-vision perception** and **deterministic safety actuation**. No neural network prediction ever directly triggers a GPIO pin or servo angle; instead, all detections pass through a deterministic Python safety state machine, an append-style SHA-256 event ledger, and a time-bounded hardware command contract consumed by either the Browser Digital Twin, the public Wokwi ESP32 simulation, or an optional physical ESP32/Arduino Uno rig.

```mermaid
flowchart LR
    subgraph SENSING["1. Edge & Browser Input Tier"]
        CAM["Webcam / Image Upload (640x480 RGB)"]
        SIM_IR["Labeled Simulated Thermal Input (Optional P3)"]
        WOKWI_SENS["Wokwi ESP32 HC-SR04 + E-Stop"]
    end

    subgraph PERCEPTION["2. Probabilistic AI Tier (FastAPI)"]
        VAL["Payload & Image Validation"]
        BLUR["OpenCV Laplacian Quality Gate (Var >= 80)"]
        ONNX["ONNX Runtime CPU Detector (7 Classes)"]
    end

    subgraph SAFETY["3. Deterministic Safety & Audit Tier"]
        FSM["Non-AI Safety State Machine + 3-Frame Vote"]
        LEDGER["SQLite WAL + SHA-256 Chain Ledger"]
        BROKER["Device Command Broker (seq + ttl_ms)"]
        ALQ["Quarantine Review Queue & JSONL Export"]
    end

    subgraph ACTUATION["4. Actuation & Visualization Tier"]
        UI["React 19 Ops Dashboard + Recharts"]
        TWIN["Interactive SVG Chute Digital Twin"]
        WOKWI["Public Wokwi ESP32 Simulation (HTTPS Poll)"]
        PHYS["Optional Physical ESP32/Uno (Web Serial)"]
    end

    CAM --> VAL --> BLUR --> ONNX --> FSM
    SIM_IR --> FSM
    FSM --> LEDGER
    FSM --> BROKER
    LEDGER --> ALQ
    LEDGER --> UI
    FSM --> TWIN
    BROKER -->|"GET /api/v1/device/command"| WOKWI
    WOKWI_SENS -->|"POST /api/v1/device/telemetry"| BROKER
    BROKER -->|"Sync Telemetry"| UI
    UI -->|"Web Serial Q/R/H (Optional P1)"| PHYS
```

---

## 2. Trust Boundaries & Strict AI/Safety Separation

```mermaid
flowchart TD
    T1["Untrusted Client Zone: Browser Upload, Webcam, Simulated Thermal Toggle"]
    T2["API Validation Boundary: Size <= 5MB, MIME/Magic Decode, Pydantic Schema"]
    T3["Probabilistic Zone: ONNX Runtime Inference (Untrusted for Actuation)"]
    T4["Deterministic Safety Zone: Blur Gate, Hazard-First FSM, Temporal Vote, SQLite Ledger"]
    T5["Actuation Zone: Digital Twin State, Command Broker (ttl_ms=2000), ESP32 Watchdog (2500ms)"]

    T1 --> T2 --> T3 --> T4 --> T5
```

- **Boundary 1 (Client → API):** Untrusted multipart images and optional JSON fields are strictly validated; malformed payloads fail at HTTP 400/413/422 before reaching OpenCV or ONNX.
- **Boundary 2 (ONNX → Safety Gate):** The ONNX model only returns bounding boxes and class scores. Even a 99% `pet_bottle` score is overridden if any `HAZARD_CLASSES` box >= `0.55` or any box falls in `[0.35, 0.65)`.
- **Boundary 3 (Backend → Hardware/Wokwi):** Commands carry monotonic `seq` and `ttl_ms = 2000`. Firmware validates command syntax, ignores expired/duplicate commands, refuses actuation when `EMERGENCY_STOP` is active, and reverts to `90°` Closed if `2500 ms` elapses without a valid heartbeat/command.

---

## 3. Deterministic Safety State Machine

```mermaid
stateDiagram-v2
    [*] --> IDLE : Boot / Servo 90 deg Closed
    IDLE --> QUALITY_GATE : Frame Submitted or HC-SR04 < 15 cm
    QUALITY_GATE --> RESCAN_HOLD : Laplacian Var < 80.0
    QUALITY_GATE --> EVALUATING : Laplacian Var >= 80.0
    EVALUATING --> DIVERT_QUARANTINE : Hazard >= 0.55 OR Band [0.35, 0.65) OR Sim Thermal >= 18C
    EVALUATING --> RESCAN_HOLD : Empty OR Recyclable in [0.65, 0.70)
    EVALUATING --> ALLOW_RECYCLE : Recyclable >= 0.70 (and 2/3 Vote in Live Mode)
    DIVERT_QUARANTINE --> IDLE : Diverter Returns 0->90 deg After Dwell
    ALLOW_RECYCLE --> IDLE : Diverter Returns 180->90 deg After Dwell
    RESCAN_HOLD --> IDLE : Hold 90 deg / Request Clear Frame
    IDLE --> EMERGENCY_STOP : Hardware E-Stop Pressed
    EVALUATING --> EMERGENCY_STOP : Hardware E-Stop Pressed
    DIVERT_QUARANTINE --> EMERGENCY_STOP : Hardware E-Stop Pressed
    ALLOW_RECYCLE --> EMERGENCY_STOP : Hardware E-Stop Pressed
    EMERGENCY_STOP --> IDLE : Explicit Reset (X) + Safe Clear Check
    IDLE --> COMM_FAULT_SAFE : Watchdog > 2500 ms
    ALLOW_RECYCLE --> COMM_FAULT_SAFE : Watchdog > 2500 ms
    DIVERT_QUARANTINE --> COMM_FAULT_SAFE : Watchdog > 2500 ms
    COMM_FAULT_SAFE --> IDLE : Valid Heartbeat/Command Restored
```

---

## 4. Request Lifecycle & Wokwi Synchronization Sequence

In the ADR-014 development profile, connected routing starts with the authenticated local operator's named fixture. Only device polling and telemetry pass through the HTTPS relay. Ordinary fixture runs and uploads reach the Digital Twin through their existing inspection response. See the [connected API profile](API_SPECIFICATION.md#7-connected-wokwi-development-profile).

```mermaid
sequenceDiagram
    participant User as Judge / Operator Browser
    participant API as FastAPI Backend
    participant ONNX as ONNX Runtime + Safety FSM
    participant DB as SQLite Ledger & Command Broker
    participant Wokwi as Wokwi ESP32 (Wokwi-GUEST)

    User->>API: POST /api/v1/inspect (image frame + source_mode)
    API->>ONNX: Validate image + Laplacian blur + ONNX inference
    ONNX->>ONNX: Evaluate hazard-first deterministic Safety FSM
    ONNX->>DB: Persist inspection_events (SHA-256 chain) + enqueue cmd (Q/R/H, seq, ttl_ms)
    API-->>User: 200 OK (decision, servo_deg, detections, latency_ms, sha256_hash)
    User->>User: Update SVG Digital Twin + Recharts + Audit Feed

    loop Every 500 ms (when Wokwi Wi-Fi Sync active)
        Wokwi->>API: GET /api/v1/device/command?device_id=wokwi-esp32-01
        API-->>Wokwi: 200 OK {cmd: "Q", seq: 14, ttl_ms: 2000}
        Wokwi->>Wokwi: Validate E-Stop & TTL -> Servo 0 deg, Red LED ON, Buzzer ON
        Wokwi->>API: POST /api/v1/device/telemetry (distance_cm, servo_deg, safety_state)
    end
```

---

## 5. Offline Behavior & Failure Handling

- **Backend Offline / Cold-Start:** Frontend `/healthz` poller indicates `CONNECTING` or `OFFLINE`; inspection triggers show clear retry guidance instead of silent hangs.
- **Physical USB Disconnect (P1):** Chrome Web Serial `try/catch` detects port closure and automatically switches active actuator feedback to the Browser SVG Digital Twin.
- **Wokwi Public Gateway Unavailable:** Wokwi ESP32 firmware detects HTTP failure, logs `COMM_FAULT_SAFE` after `2500 ms`, sets servo `90°` Closed + Yellow LED, and continues working in **Standalone Interactive Mode** via the HC-SR04 slider, Serial commands (`Q`/`R`/`H`), and E-Stop button.

---

## 6. Component, Frontend, Backend, Data & Deployment Summaries

- **Frontend Architecture:** React 19 SPA with strict mode separation (`LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, `MANUAL TEST INPUT`). Details in [FRONTEND.md](./FRONTEND.md).
- **Backend Architecture:** Modular FastAPI monolith (`api`, `inference`, `safety`, `ledger`, `device_broker`, `export`). Details in [BACKEND.md](./BACKEND.md).
- **AI Inference Architecture:** Single-worker `onnxruntime` CPU session loaded once at FastAPI lifespan startup; `640x480` RGB → letterboxed `640x640` tensor → NMS → Safety FSM. Details in [AI_ML.md](./AI_ML.md).
- **Hardware & Wokwi Architecture:** ESP32 DevKitC v4 + HC-SR04 + Servo + 3 LEDs + Buzzer + E-Stop + SSD1306 OLED. Details in [WOKWI_SIMULATION.md](./WOKWI_SIMULATION.md) and [HARDWARE.md](./HARDWARE.md).
- **Deployment & Scalability:** Single Docker container for backend + SQLite volume/local store (or optional managed DB if scaled), paired with static CDN hosting on Vercel; horizontal scaling beyond 1 node would require moving SQLite + in-memory command broker to PostgreSQL + Redis. Details in [DEPLOYMENT.md](./DEPLOYMENT.md).

## 7. Integrated controller paths

The API owns the safety decision and records the inspection. The browser Digital Twin visualizes that decision. The Virtual Hardware Lab consumes a trusted outcome inside a distinct local session and returns simulated telemetry, including its actual modeled state and acknowledgement. Connected Wokwi downloads a leased, boot-bound command through an authenticated outbound HTTPS transport and reports ESP32 firmware state. Standalone Wokwi uses the independent Serial Monitor path. [Connected inspection ADR](DECISION_LOG.md#adr-016--trusted-connected-image-dispatch) · [Virtual Lab ADR](DECISION_LOG.md#adr-017--offline-virtual-hardware-lab)
