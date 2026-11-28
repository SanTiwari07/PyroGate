# Backend Engineering Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Current implementation

The current route implementation is `backend/app/main.py`. Services include `detector.py` (protocol), `onnx_detector.py` (runtime adapter), `yolox.py` (tensor contract), `safety_gate.py`, `ledger.py`, `device.py` and `virtual_lab.py`. The module split and environment names below are historical design proposals; use `.env.example` and the API contract for supported configuration.

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Backend Architecture

PyroGate uses a **modular FastAPI monolith** (`backend/`) running in Python 3.12 with Uvicorn. Keeping API routing, OpenCV preprocessing, ONNX Runtime CPU inference, deterministic safety evaluation, SQLite ledger persistence, and device command orchestration in a single container eliminates inter-service HTTP/IPC latency and simplifies free-tier deployment (`Deployxa`, `Hugging Face Spaces`, `Render`).

---

## 2. Module Responsibilities & Service Boundaries

| Module | Responsibility | Strict Boundary |
| :--- | :--- | :--- |
| `app/main.py` | FastAPI app factory, CORS middleware, lifespan initialization (load ONNX model once, init SQLite tables), global exception handlers. | No business or safety rules in route decorators. |
| `app/config.py` | Pydantic `BaseSettings` reading `MODEL_PATH`, `DB_PATH`, `FRAME_DIR`, `CORS_ALLOWED_ORIGINS`, `DEVICE_DEMO_TOKEN`, thresholds. | Zero hardcoded secrets or `localhost` origins in prod. |
| `app/api/routes_inspect.py` | `POST /api/v1/inspect`, file size/MIME checks, calls quality gate + ONNX + safety FSM + ledger + device command enqueue. | Must never catch and silence validation errors as `ALLOW_RECYCLE`. |
| `app/api/routes_ledger.py` | `GET /api/v1/events`, `GET /api/v1/metrics`, `POST /api/v1/quarantine/{id}/label`, `GET /api/v1/export/jsonl`, `GET /api/v1/export/csv`. | Parameterized DB queries only. |
| `app/api/routes_device.py` | `GET /api/v1/device/command`, `POST /api/v1/device/command`, `POST /api/v1/device/telemetry`, `GET /api/v1/device/status`. | Enforces command TTL (`ttl_ms`) and monotonic `seq`. |
| `app/services/image_quality.py` | Decode bytes via OpenCV (`cv2.imdecode`), validate dimensions, compute Laplacian variance (`blur_var`). | Pure deterministic OpenCV math. |
| `app/services/detector.py` | Thread-safe `onnxruntime.InferenceSession` wrapper, 640x640 letterboxing, output decoding, NMS across 7 canonical classes. | Returns raw detections only; **zero safety decisions**. |
| `app/services/safety_gate.py` | `evaluate_safety_gate()` + 3-frame temporal voting buffer (`TemporalVoteTracker`) for live stream mode. | **Zero AI dependencies**; 100% pure deterministic Python. |
| `app/services/ledger.py` | SQLite WAL repository, canonical JSON serialization, `SHA-256` chained hashing, avoided-risk metrics aggregation. | Serialized write lock to prevent `SQLITE_BUSY`. |
| `app/services/device_broker.py` | Stores latest device command queue (`seq`, `cmd`, `ttl_ms`, `issued_at_ms`) and latest Wokwi/physical telemetry snapshots in SQLite/memory. | Separates `WOKWI_SIMULATION`, `PHYSICAL_HARDWARE`, and `MANUAL_TEST`. |

---

## 3. Core Business & Safety Gate Logic

### 3.1 Quality Gate & Safety FSM (`app/services/safety_gate.py`)
Implements [ADR-002](./DECISION_LOG.md) verbatim:
1. If `blur_var < 80.0` → `RESCAN_HOLD` (`servo_deg=90`, `reason="BLUR_QUALITY_FAIL"`).
2. If `thermal_delta_c >= 18.0` → `DIVERT_QUARANTINE` (`servo_deg=0`, `reason="THERMAL_ANOMALY"`).
3. Scan **all** detections: if any `det.label in HAZARD_CLASSES` and `det.conf >= 0.55` → `DIVERT_QUARANTINE` (`servo_deg=0`, `reason=f"HAZARD:{det.label}"`).
4. Scan **all** detections: if any `0.35 <= det.conf < 0.65` → `DIVERT_QUARANTINE` (`servo_deg=0`, `reason="UNCERTAIN_FAIL_SAFE"`).
5. If `detections` is empty → `RESCAN_HOLD` (`servo_deg=90`, `reason="NO_OBJECT_DETECTED"`).
6. If any `det.label in RECYCLABLE_CLASSES` and `det.conf >= 0.70` → candidate `ALLOW_RECYCLE` (`servo_deg=180`, `reason="VERIFIED_CLEAN"`).
   - If `stream_mode == True`: pass through `TemporalVoteTracker` (3-frame sliding window per `session_id`); emit `ALLOW_RECYCLE` only when `>= 2` of last 3 frames are `VERIFIED_CLEAN` with zero hazards; otherwise `RESCAN_HOLD` (`90°`, `reason="TEMPORAL_VOTE_PENDING"`).
7. Otherwise (e.g., recyclable in `[0.65, 0.70)`) → `RESCAN_HOLD` (`servo_deg=90`, `reason="SUBTHRESHOLD_RECYCLE"`).

### 3.2 Metrics & Economics Calculation
- **Stream Purity %:** `(allow_recycle_count / max(1, allow_recycle_count + quarantine_count)) * 100`.
- **Avoided Risk Estimate (`USD`):** Explicitly labeled estimate assuming `assumed_item_mass_kg` (configurable, e.g., `0.5 kg` stream sample / `1.0 kg` conservative demo unit or per-hazard incident avoided surcharge range `$8–$40/ton` — clearly documented as an illustrative model, never presented as audited plant revenue!). Let's standardize on displaying both **Low (\$8/t)** and **High (\$40/t)** modeled savings per protected stream ton alongside actual **Hazards Interdicted Count**!

---

## 4. Concurrency, Performance & Configuration

- **CPU Inference Threading:** `onnxruntime` inference and `cv2.imdecode` are CPU-bound; execute inside `await run_in_threadpool(...)` so the FastAPI event loop stays responsive for `/healthz` and Wokwi ESP32 `/api/v1/device/command` polling!
- **ONNX Thread Tuning:** Configure `ort.SessionOptions()` with `intra_op_num_threads = 2` (or `os.cpu_count()` capped at 4) to avoid oversubscription on small 1–2 vCPU cloud containers.
- **SQLite Concurrency:** Enable `PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=5000;` and guard writes with an `asyncio.Lock` or thread lock.
- **Structured Logging:** JSON-formatted stdout logs (`timestamp`, `request_id`, `endpoint`, `decision`, `latency_ms`, `status_code`) — never log raw image bytes or secrets.

---

## 5. Backend Directory Structure

### Current implemented structure (`backend/`)

- `backend/app/main.py` — FastAPI application factory, lifespan detector initialization, inspection/event/device/virtual-lab routes.
- `backend/app/device_ingress.py` — Isolated device-only HTTPS ingress relay for connected Wokwi telemetry and command polling.
- `backend/app/services/detector.py` — `Detector` protocol and normalized detection structures.
- `backend/app/services/onnx_detector.py` — Local ONNX Runtime CPU detector adapter with metadata, digest and self-check validation.
- `backend/app/services/yolox.py` — YOLOX preprocessing, tensor contract and NMS decoding.
- `backend/app/services/image_quality.py` — Image size, MIME/decode and Laplacian blur gate.
- `backend/app/services/safety_gate.py` — Deterministic ADR-002 hazard-first safety policy.
- `backend/app/services/scenarios.py` — Named diagnostic test fixtures (`SAMPLE_PRESET`).
- `backend/app/services/ledger.py` — SQLite WAL persistence, SHA-256 chain hashing and CSV export.
- `backend/app/services/device.py` — Authenticated device command broker and execution receipt tracking.
- `backend/app/services/virtual_lab.py` — Backend-owned local Virtual Hardware Lab behavioral controller.
- `backend/tests/` — API, safety, device broker, guided sorting, virtual lab and `launcher_integration.py` test suites.

### Historical proposed module layout (superseded)

```mermaid
flowchart TD
    Root[backend/] --> App[app/]
    Root --> Models[models/ — ONNX weights and metadata]
    Root --> Tests[tests/ — unit and contract tests]
    Root --> Env[Dockerfile, requirements.txt, pytest.ini]
    App --> Entry[main.py, config.py, schemas.py]
    App --> Api[api/ — routes_health, routes_inspect, routes_ledger, routes_device]
    App --> Services[services/ — image_quality, detector, safety_gate, ledger, device_broker]
```
