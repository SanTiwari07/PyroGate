# Database Architecture & Schema — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Database Selection

**Selected Engine:** **SQLite 3** (`WAL` journal mode, `FOREIGN KEY` constraints enabled).  
**Rationale:** Zero external database credentials, zero free-tier pause/connection limits, microsecond local read latency, full SQL parameterization, and seamless Docker container packaging. On stateless cloud tiers (e.g., Render/HF Spaces without persistent disk), SQLite initializes cleanly at boot and persists throughout active container lifetime; an optional persistent disk mount (`/data/pyrogate.db`) preserves history across restarts ([DEPLOYMENT.md](./DEPLOYMENT.md)).

---

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    INSPECTION_EVENTS ||--o{ DETECTION_ITEMS : "contains"
    INSPECTION_EVENTS ||--o{ QUARANTINE_REVIEWS : "reviewed_by"
    DEVICES ||--o{ DEVICE_TELEMETRY : "emits"
    DEVICES ||--o{ DEVICE_COMMANDS : "receives"

    INSPECTION_EVENTS {
        TEXT id PK
        TEXT created_at_utc
        TEXT source_mode
        TEXT policy_version
        TEXT model_version
        TEXT decision
        INTEGER servo_deg
        TEXT reason
        TEXT top_class
        REAL top_conf
        REAL blur_var
        REAL thermal_delta_c
        INTEGER is_simulated_thermal
        REAL latency_ms
        TEXT image_rel_path
        TEXT prev_hash
        TEXT sha256_hash
    }

    DETECTION_ITEMS {
        INTEGER id PK
        TEXT event_id FK
        TEXT label
        REAL conf
        REAL x1
        REAL y1
        REAL x2
        REAL y2
    }

    QUARANTINE_REVIEWS {
        INTEGER id PK
        TEXT event_id FK
        TEXT operator_label
        TEXT ground_truth_class
        TEXT notes
        TEXT reviewed_at_utc
    }

    DEVICES {
        TEXT device_id PK
        TEXT hardware_type
        TEXT firmware_version
        TEXT last_seen_utc
    }

    DEVICE_COMMANDS {
        INTEGER seq PK
        TEXT device_id FK
        TEXT cmd
        INTEGER servo_deg
        TEXT reason
        TEXT origin_mode
        INTEGER issued_at_ms
        INTEGER ttl_ms
        INTEGER acked
    }

    DEVICE_TELEMETRY {
        INTEGER id PK
        TEXT device_id FK
        TEXT source_mode
        REAL distance_cm
        INTEGER servo_deg
        TEXT safety_state
        INTEGER estop_active
        INTEGER watchdog_ok
        INTEGER last_cmd_seq
        TEXT received_at_utc
    }
```

---

## 3. Complete Table Definitions & Constraints

### 3.1 `inspection_events`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `TEXT` | `PRIMARY KEY` (UUIDv4) | Unique inspection identifier |
| `created_at_utc` | `TEXT` | `NOT NULL` | ISO-8601 UTC timestamp (`...Z`) |
| `source_mode` | `TEXT` | `NOT NULL CHECK(source_mode IN ('LIVE_AI_UPLOAD','LIVE_AI_WEBCAM','SAMPLE_PRESET'))` | Origin of RGB frame |
| `policy_version` | `TEXT` | `NOT NULL` | Safety gate version (e.g., `fsm-v1.0`) |
| `model_version` | `TEXT` | `NOT NULL` | ONNX artifact version (e.g., `pyro-v1.0-onnx`) |
| `decision` | `TEXT` | `NOT NULL CHECK(decision IN ('DIVERT_QUARANTINE','ALLOW_RECYCLE','RESCAN_HOLD'))` | Deterministic gate output |
| `servo_deg` | `INTEGER` | `NOT NULL CHECK(servo_deg IN (0, 90, 180))` | Target baffle angle |
| `reason` | `TEXT` | `NOT NULL` | Deterministic trigger reason code |
| `top_class` | `TEXT` | `NULL` | Highest-priority/confidence class label |
| `top_conf` | `REAL` | `NULL CHECK(top_conf IS NULL OR (top_conf >= 0.0 AND top_conf <= 1.0))` | Confidence score `[0.0, 1.0]` |
| `blur_var` | `REAL` | `NOT NULL` | OpenCV Laplacian variance |
| `thermal_delta_c` | `REAL` | `NOT NULL DEFAULT 0.0` | Thermal delta input (`0.0` if omitted) |
| `is_simulated_thermal` | `INTEGER` | `NOT NULL DEFAULT 0 CHECK(is_simulated_thermal IN (0, 1))` | `1` if simulated test toggle used |
| `latency_ms` | `REAL` | `NOT NULL` | End-to-end processing time in ms |
| `image_rel_path` | `TEXT` | `NULL` | Bounded path to saved frame (for review queue) |
| `prev_hash` | `TEXT` | `NOT NULL` | Previous event's `sha256_hash` (`0000...` for genesis) |
| `sha256_hash` | `TEXT` | `NOT NULL UNIQUE` | `SHA-256(prev_hash + "\|" + canonical_event_json)` |

### 3.2 `detection_items`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `event_id TEXT NOT NULL REFERENCES inspection_events(id) ON DELETE CASCADE`
- `label TEXT NOT NULL CHECK(label IN ('li_ion_cell','pouch_battery','vape_device','powerbank','pet_bottle','metal_can','paper_cardboard'))`
- `conf REAL NOT NULL`, `x1 REAL NOT NULL`, `y1 REAL NOT NULL`, `x2 REAL NOT NULL`, `y2 REAL NOT NULL` (normalized `[0, 1]` coordinates).

### 3.3 `quarantine_reviews`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `event_id TEXT NOT NULL UNIQUE REFERENCES inspection_events(id) ON DELETE CASCADE`
- `operator_label TEXT NOT NULL CHECK(operator_label IN ('confirm_hazard','mark_safe','uncertain'))`
- `ground_truth_class TEXT NULL`
- `notes TEXT NULL`
- `reviewed_at_utc TEXT NOT NULL`

### 3.4 `devices`, `device_commands`, `device_telemetry`
- `devices`: `device_id TEXT PRIMARY KEY`, `hardware_type TEXT NOT NULL`, `firmware_version TEXT NOT NULL`, `last_seen_utc TEXT NOT NULL`.
- `device_commands`: `seq INTEGER PRIMARY KEY AUTOINCREMENT`, `device_id TEXT NOT NULL`, `cmd TEXT NOT NULL CHECK(cmd IN ('Q','R','H','E','X','P'))`, `servo_deg INTEGER NOT NULL`, `reason TEXT NOT NULL`, `origin_mode TEXT NOT NULL`, `issued_at_ms INTEGER NOT NULL`, `ttl_ms INTEGER NOT NULL DEFAULT 2000`, `acked INTEGER NOT NULL DEFAULT 0`.
- `device_telemetry`: `id INTEGER PRIMARY KEY AUTOINCREMENT`, `device_id TEXT NOT NULL`, `source_mode TEXT NOT NULL CHECK(source_mode IN ('WOKWI_SIMULATION','PHYSICAL_HARDWARE','DIGITAL_TWIN'))`, `distance_cm REAL NOT NULL`, `servo_deg INTEGER NOT NULL`, `safety_state TEXT NOT NULL`, `estop_active INTEGER NOT NULL`, `watchdog_ok INTEGER NOT NULL`, `last_cmd_seq INTEGER NOT NULL`, `received_at_utc TEXT NOT NULL`.

---

## 4. Indexes & Query Optimization

- `idx_events_created_at ON inspection_events(created_at_utc DESC)` — fast paginated `/events`.
- `idx_events_decision ON inspection_events(decision)` — fast `/review` filtering & `/metrics` aggregation.
- `idx_detections_event ON detection_items(event_id)` — fast join for bounding-box inspection & JSONL export.
- `idx_telemetry_device_time ON device_telemetry(device_id, id DESC)` — instant latest hardware status lookup.

---

## 5. Data Integrity & Actual Guarantees of SHA-256 Event Hashing

**Honest Cryptographic Boundary (Important):**
Each row in `inspection_events` stores `sha256_hash = SHA256(prev_hash + "|" + canonical_json_fields)`.
- **What this guarantees:** It provides **tamper-evident hash-chaining** within the application audit log. If an operator or external verifier exports the ledger and runs chain verification, any silent edit or deletion of an intermediate record breaks all subsequent `sha256_hash` links.
- **What this does NOT guarantee:** A local SQLite file with SHA-256 hashes is **not** cryptographically immutable or tamper-proof against an attacker with root/filesystem write access to the server—because an attacker who controls the OS could rewrite SQLite rows and recompute the entire hash chain from genesis. True immutability requires periodic external anchoring (e.g., shipping checkpoints to append-only object storage with Object Lock / WORM or external signed transparency logs), which is documented as a Phase 2 enterprise enhancement.

---

## 6. Migration, Retention, Backup & Recovery

- **Schema Initialization & Migrations:** Versioned SQL scripts in `backend/app/db/migrations/` (`001_initial.sql`) executed idempotently at FastAPI startup with a `schema_migrations` table.
- **Bounded Storage Retention:** Cap stored thumbnail frames in `FRAME_DIR` (e.g., max 500 latest frames, oldest non-quarantined frames pruned automatically) so free-tier container disks never fill up during judge testing.
- **Backup:** Daily or pre-demo `sqlite3` `.backup` snapshot command documented in `DEPLOYMENT.md`.

## 7. Implemented Virtual Lab records

Inspection payloads add the optional `hardware_mode`, `controller_boot_id` and `command_id`. Local Virtual Lab events also retain `controller_result` for the simulated acknowledgement. These keys are included in the hash chain only on the applicable records. The connected ESP32 acknowledges through its volatile authenticated status channel. The local `virtual_controller_events` table stores boot ID, UTC timestamp, fixed source `LOCAL_VIRTUAL_LAB`, elapsed milliseconds and the serial event text. It preserves controller transitions separately from the inspection chain. Starting a new lab boot clears live controller state and retains historical SQLite rows.

## V0.5 guided controller executions

`inspection_executions` keys records by inspection ID and hardware mode and also uniquely indexes the command identifier. The execution payload identifies the original inspection, controller session, command sequence, issuance time and target angle. A nullable receipt stores the matched acknowledgement with its telemetry snapshot and received time. An outstanding lease can survive a process restart as an unconfirmed record. The inspection payload and SHA-256 chain stay immutable. The source-specific execution receipts live alongside that chain.
