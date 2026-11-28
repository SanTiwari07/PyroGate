# API & Communication Contracts — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Base Prefix:** `/api/v1` (except `/healthz`)  
**Content Type:** `application/json` (except `POST /api/v1/inspect` using `multipart/form-data`, and `/export/*` returning streamable `.jsonl` / `.csv`).

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Endpoint Summary

| ID | Method | Path | Purpose | Auth |
| :--- | :--- | :--- | :--- | :--- |
| `API-001` | `GET` | `/healthz` | Container, ONNX session & SQLite readiness probe | Public |
| `API-002` | `POST` | `/api/v1/inspect` | Run blur gate + ONNX detection + safety FSM + ledger write | Public (Rate-limited) |
| `API-003` | `GET` | `/api/v1/events` | Paginated inspection audit ledger | Public |
| `API-004` | `GET` | `/api/v1/metrics` | Aggregated counts, purity %, P95 latency, modeled avoided risk | Public |
| `API-005` | `POST` | `/api/v1/quarantine/{event_id}/label` | Submit ground-truth operator label (`confirm_hazard` / `mark_safe`) | Public demo / Optional token |
| `API-006` | `GET` | `/api/v1/export/jsonl` | Export reviewed samples in YOLO/JSONL manifest format | Public |
| `API-007` | `GET` | `/api/v1/export/csv` | Export inspection audit ledger as CSV | Public |
| `API-008` | `GET` | `/api/v1/device/command` | Poll latest valid non-expired actuator command (Wokwi ESP32) | Device Key / Demo ID |
| `API-009` | `POST` | `/api/v1/device/telemetry` | Ingest Wokwi ESP32 or physical hardware telemetry | Device Key / Demo ID |
| `API-010` | `POST` | `/api/v1/device/command` | Enqueue manual test command (`Q`, `R`, `H`, `E`, `X`) from UI | Demo Rate-limited / Token |

---

## 2. Detailed Endpoint Specifications

### `API-001`: `GET /healthz`
- **Response `200 OK`:**
```json
{
  "status": "ok",
  "onnx_ready": true,
  "db_ready": true,
  "model_version": "pyro-v1.0-onnx",
  "policy_version": "fsm-v1.0",
  "timestamp_utc": "2026-12-05T10:15:30Z"
}
```
- **Error `503 Service Unavailable`:** Returned if `onnx_ready` or `db_ready` is `false`.

### `API-002`: `POST /api/v1/inspect`
- **Request (`multipart/form-data`):**
  - `image`: binary file (`.jpg`, `.jpeg`, `.png`, `.webp`, max `5 MB`) — **Required**
  - `source_mode`: `"LIVE_AI_UPLOAD" | "LIVE_AI_WEBCAM" | "SAMPLE_PRESET"` (default `"LIVE_AI_UPLOAD"`)
  - `stream_mode`: boolean (`false` default; enables 3-frame temporal voting when `true`)
  - `session_id`: string (required when `stream_mode=true`, max 64 chars)
  - `thermal_delta_c`: float (`0.0` default; range `[-20.0, 200.0]`)
  - `is_simulated_thermal`: boolean (`false` default; must be `true` if `thermal_delta_c != 0` without hardware IR)
  - `device_id`: string (default `"wokwi-esp32-01"`)
- **Validation Rules:** Reject zero-byte file (`400`), `> 5 MB` (`413`), non-image/corrupt bytes (`422`), invalid `source_mode` (`422`).
- **Response `200 OK`:**
```json
{
  "event_id": "a7c2f9c0-9c3c-4f20-9a14-83e49c1a1234",
  "created_at_utc": "2026-12-05T10:16:02Z",
  "source_mode": "LIVE_AI_UPLOAD",
  "decision": "DIVERT_QUARANTINE",
  "servo_deg": 0,
  "cmd": "Q",
  "reason": "HAZARD:li_ion_cell",
  "blur_var": 214.6,
  "thermal_delta_c": 0.0,
  "is_simulated_thermal": false,
  "latency_ms": 84.2,
  "detections": [
    {
      "label": "li_ion_cell",
      "conf": 0.89,
      "bbox": [0.31, 0.24, 0.54, 0.62]
    }
  ],
  "command_seq": 14,
  "prev_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "sha256_hash": "6f8a2b1c..."
}
```
- **Error Responses:** `400 EMPTY_FILE`, `413 PAYLOAD_TOO_LARGE`, `422 INVALID_IMAGE_FORMAT`, `429 RATE_LIMITED`.

### `API-003`: `GET /api/v1/events`
- **Query Params:** `limit` (`1..100`, default `20`), `offset` (`>= 0`, default `0`), `decision` (optional filter).
- **Response `200 OK`:** `{"total": 42, "limit": 20, "offset": 0, "items": [ ... ]}`.

### `API-004`: `GET /api/v1/metrics`
- **Response `200 OK`:**
```json
{
  "total_scanned": 120,
  "quarantined_count": 19,
  "recycled_count": 94,
  "rescan_hold_count": 7,
  "stream_purity_pct": 83.19,
  "p50_latency_ms": 72.4,
  "p95_latency_ms": 118.9,
  "modeled_avoided_risk_usd_low": 15.20,
  "modeled_avoided_risk_usd_high": 76.00,
  "pricing_model_note": "Illustrative model based on National Academies $8-$40/ton MRF insurance surcharge range"
}
```

### `API-005`: `POST /api/v1/quarantine/{event_id}/label`
- **Request:** `{"operator_label": "mark_safe", "ground_truth_class": "metal_can", "notes": "Shiny soda can false positive"}`
- **Validation:** `operator_label` in `{"confirm_hazard", "mark_safe", "uncertain"}`; parameterized lookup on `event_id`.
- **Response `200 OK`:** `{"event_id": "...", "operator_label": "mark_safe", "reviewed_at_utc": "..."}`. (`404 EVENT_NOT_FOUND` if missing).

### `API-006` & `API-007`: `GET /api/v1/export/jsonl` & `GET /api/v1/export/csv`
- `API-006` returns `application/x-ndjson` lines containing `image_rel_path`, `decision`, `operator_label`, `ground_truth_class`, and normalized YOLO bounding-box annotations.
- `API-007` returns `text/csv` with `Content-Disposition: attachment; filename="pyrogate_audit.csv"`.
  The local preview accepts `limit` from 1 to 1,000, defaults to 1,000 and orders the latest events first. An empty ledger yields a header row. CSV includes source and hardware fields, the recorded decision and the stored chain links. Formula-like text fields are escaped for spreadsheet applications. Canonical event JSON remains in SQLite for hash verification.

### `API-008`: `GET /api/v1/device/command`
- **Query Params:** `device_id` (required, e.g., `wokwi-esp32-01`), `last_seq` (integer, default `0`).
- **Response `200 OK`:**
```json
{
  "device_id": "wokwi-esp32-01",
  "has_new_command": true,
  "seq": 14,
  "cmd": "Q",
  "servo_deg": 0,
  "reason": "HAZARD:li_ion_cell",
  "ttl_ms": 2000,
  "age_ms": 310,
  "expired": false
}
```
*Note:* If `age_ms > ttl_ms`, `expired` is `true` and firmware ignores actuation (or defaults to heartbeat/safe).

### `API-009`: `POST /api/v1/device/telemetry`
- **Request:**
```json
{
  "device_id": "wokwi-esp32-01",
  "source_mode": "WOKWI_SIMULATION",
  "distance_cm": 11.4,
  "servo_deg": 0,
  "safety_state": "DIVERT_QUARANTINE",
  "estop_active": false,
  "watchdog_ok": true,
  "last_cmd_seq": 14
}
```
- **Response `200 OK`:** `{"status": "recorded", "received_at_utc": "2026-12-05T10:16:03Z"}`.

### `API-010`: `POST /api/v1/device/command`
- **Purpose:** Allows dashboard's explicitly labeled `MANUAL TEST INPUT` controls to enqueue `Q`, `R`, `H`, `E` (E-Stop), or `X` (Reset) for the Wokwi ESP32 or Digital Twin.
- **Request:** `{"device_id": "wokwi-esp32-01", "cmd": "E", "reason": "MANUAL_TEST_ESTOP"}`
- **Response `200 OK`:** `{"seq": 15, "cmd": "E", "ttl_ms": 2000}`.

---

## 3. Rate Limiting & Security Headers

- `POST /api/v1/inspect`: max `30 requests/minute` per IP in public cloud demo (prevents DoS on CPU inference).
- `POST /api/v1/device/command` & `telemetry`: max `120 requests/minute` per IP/device.
- Standardized error payload across all 4xx/5xx responses:
```json
{
  "error": {
    "code": "INVALID_IMAGE_FORMAT",
    "message": "Uploaded file could not be decoded as a valid RGB image.",
    "detail": null
  }
}
```

---

## 4. Serial & Digital Twin Message Contracts

- **Web Serial / USB UART (`115200` baud, newline-terminated):**
  - Host → MCU: `Q`, `R`, `H`, `E`, `X`, `P` (1-byte ASCII command + `\n`).
  - MCU → Host: JSON line `{"event":"DROP_DETECTED","distance_cm":12.1,"state":"IDLE"}` or `{"event":"STATE_CHANGE","state":"DIVERT_QUARANTINE","servo_deg":0,"estop":false}`.
- **Digital Twin Contract (Frontend State):** Mirrors identical `decision`, `servo_deg` (`0`/`90`/`180`), `safety_state`, and `reason` enums directly from `API-002` and `API-009`.

---

## 5. V0.1 Local Prototype Profile

- `GET /livez` reuses the health payload and returns 200 when the API and ledger are accessible, including while `onnx_ready=false`. The canonical `GET /healthz` returns 503 until the ledger and model are ready.
- `POST /api/v1/scenarios` accepts `{"scenario":"clean"}`. Supported IDs are `clean`, `hazard`, `uncertain`, `blur`, `empty`, `mixed`, and `low_confidence`. The response uses the inspection event shape with `source_mode="SAMPLE_PRESET"`, a `scenario` field, and no fixture bounding boxes.
- `POST /api/v1/inspect` handles still uploads. Decoded sharp inputs that reach an unavailable detector return a logged `MODEL_NOT_READY` / 90° hold. `SAMPLE_PRESET` is served through the scenario endpoint. Stream and webcam modes return a structured 422 until temporal voting is implemented.
- Both inspection responses include `safety_state`, `top_class`, and `top_conf`. `command_seq` is null for ordinary inspection events. History returns the same event records.
- Metrics expose `total_scanned`, `quarantined_count`, `recycled_count`, `rescan_hold_count`, `test_events`, and `upload_events`. All counts come from the local ledger. Purity, modeled savings, and latency percentiles remain deferred.
- The local profile exposes API-001 through API-004 plus the two local additions above. Review, exports, device endpoints, and deployment rate limits are deferred.

## 6. Experimental battery model profile

- The launcher selects the authorized local ONNX export and supplies its directory through `PYROGATE_MODEL_DIR`. For direct API startup, set the same variable explicitly. The local API checks the graph hash, class order, tensor contract and a CPU inference self-check before reporting readiness. The service stays up on model-load failure and model readiness returns 503 with the failure reason.
- Health and liveness report model_mode and supported_classes. Still-image inspection events add model_mode and inference_ms. Inference time includes preprocessing, model execution and postprocessing, and is null when the detector did not return a valid result. Upload boxes use normalized [x1, y1, x2, y2] in the EXIF-oriented image coordinate system.
- Both probes also report `mvp_classes` and `deferred_classes` under ADR-019, including when the model is unavailable. `supported_classes` remains the active graph's full output roster. A deferred hazard detection remains visible and participates in the same safety decision. `live_recycle_authorized` remains false.

## 7. Connected Wokwi development profile

ADR-014 applies these constraints to API-008 through API-010. Configure distinct `PYROGATE_DEVICE_TOKEN` and `PYROGATE_OPERATOR_TOKEN` of at least 32 bytes to enable the broker. Use a single API process. Device identity is fixed to `wokwi-esp32-01`.

| Method and path | Contract |
| --- | --- |
| `GET /api/v1/device/command` | Requires `X-Device-Token`, `device_id`, and the registered 32-character lowercase hex `boot_id`. Optional `last_seq` defaults to 0. A fresh command adds `command_id` (32 lowercase hex characters), `safety_state`, `issued_at_utc`, `expires_at_utc`, `decision_source` (`SAMPLE_PRESET` or `LIVE_AI_UPLOAD`), and the ledger `event_id` to API-008. With no fresh command, returns only `device_id`, `boot_id`, and `has_new_command: false`. A command is served once, with a 2-second lease. |
| `POST /api/v1/device/telemetry` | Requires `X-Device-Token`. Add `boot_id`, increasing integer `sample_seq` beginning at 1, and optional `acknowledgement: {command_id, seq, result}` to API-009. A reboot registers a new boot ID and clears the old command. Duplicate or out-of-order telemetry returns 409. Missing sensor data is `null`. The servo value is the firmware's reported output, with no independent position sensor. |
| `POST /api/v1/device/command` | Local operator route requiring `X-Operator-Token` and `{"device_id":"wokwi-esp32-01","scenario":"clean"}`. Uses the named fixture and safety gate, records the event, and returns the usual fixture response with the assigned `command_seq`. Requires recent device telemetry. The test profile accepts named fixtures, and E-stop recovery is local. |
| `POST /api/v1/inspect` | The optional multipart field `send_to_wokwi=true` requires the local operator token and the configured Wokwi device ID. The inspection and controller command share a ledger event and sequence. Image validation and the safety gate determine the action. A compatible model is required for live quarantine. Valid uploads with blur, empty detections, model unavailability or detector failure can issue a hold. Experimental live recycle, injected thermal input, and arbitrary routes are outside this profile. |
| `GET /api/v1/device/status` | Local dashboard route. Returns `connection`, `device_id`, `source_mode`, `last_heartbeat_at_utc`, `last_telemetry_at_utc`, and nullable `command`, `telemetry`, and `acknowledgement`. An accepted poll or report updates the heartbeat. Five seconds without telemetry or a heartbeat makes the device disconnected. |

The public relay allowlist contains only GET command and POST telemetry. It bounds request and response sizes and upstream concurrency. Alert timestamps are received time unless otherwise indicated. Commands and acknowledgements are volatile. The inspection ledger persists the decision with its assigned sequence. Unqualified image uploads and fixture submissions remain independent of device delivery. A connected upload must complete within two seconds on the original controller boot and cannot replace a command accepted after it began. E-stop cancels an unserved live command when reported, and firmware rejects a live command during its local latch.
- The experimental model can quarantine a hazard or uncertain result and holds when the model is unavailable or returns no qualifying detection. A battery-only upload cannot authorize recycling. Named fixtures remain separately labeled and retain their deterministic routes.

## 8. Offline Virtual Hardware Lab

This loopback profile follows ADR-017. `POST /api/v1/virtual/session` opens a fresh session with a server-generated boot ID. `POST /api/v1/virtual/session/{boot_id}/control` accepts `heartbeat`, `connect`, `disconnect`, `distance`, `press`, `release`, or `reset`. A distance is 2–400 cm or null for no echo. Session heartbeats and valid commands refresh the 2.5-second watchdog. After a lost virtual link, the operator explicitly reconnects. After an E-stop, the operator releases the control and resets the latch.

`POST /api/v1/virtual/session/{boot_id}/scenarios` accepts a named fixture. Image inspection accepts a single optional `virtual_session` instead of the connected Wokwi flag. `DELETE /api/v1/virtual/session/{boot_id}` ends the simulation. Each simulated snapshot uses `source_mode=LOCAL_VIRTUAL_LAB` and `device_id=virtual-esp32-01`. The browser uses the controller's distance, LEDs, buzzer, state, commanded angle and acknowledgement for the display. Inspection events and serial transitions persist locally. The simulation advances from monotonic timestamps on requests. The firmware continues to own real-time timing and GPIO inside Wokwi.

## 9. Guided inspection

- `GET /api/v1/events/{event_id}` reads an inspection and its ordered `executions`. Unknown IDs return 404. The inspection uses its existing ledger payload and hashes. Executions contain an event ID, mode, command identifier, controller boot and sequence, target angle, issuance time, optional connected lease expiry and nullable receipt.
- `POST /api/v1/events/{event_id}/sorting` accepts `mode` (`automatic`, `connected`, or `virtual`), optional `virtual_boot`, and `separate_simulation` (default false). It reuses the persisted policy decision with no new inference and returns the execution list. Normal re-submissions return the existing executions. Current authenticated telemetry, a valid operator token, a safe sensor state and an available command slot are required for connected mode. A connected recycling fixture also needs object presence.
- `separate_simulation=true` requires virtual mode and a connected execution with no receipt. The backend rejects it until the connected lease plus the 2.5-second maximum dwell ends. Each controller mode has a distinct command and receipt. Expiry alone does not establish whether actuation occurred.
- `GET /api/v1/events?include_executions=true` includes execution lists in bounded history pages. CSV preserves the inspection columns and appends the first controller command outcome and receipt angle, where recorded.
- `/livez` and `/healthz` include an optional human-readable `model_status_reason` when the model is unavailable.

The browser persists its current lab boot and mode preference for the tab. It keeps the most recent uploaded preview in browser storage. The API keeps image observations, not upload bytes. Existing fixture, image upload and device clients keep their original routes.
