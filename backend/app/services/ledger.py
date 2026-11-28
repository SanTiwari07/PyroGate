import csv
import hashlib
import io
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .safety_gate import Decision

GENESIS = "0" * 64
EXPORT_FIELDS = (
    "event_id", "created_at_utc", "source_mode", "scenario",
    "decision", "servo_deg", "reason", "top_class", "top_conf",
    "model_version", "inference_ms", "hardware_mode", "command_id",
    "prev_hash", "sha256_hash", "command_outcome", "acknowledged_servo_deg",
)


def encode(event: dict) -> str:
    return json.dumps(event, sort_keys=True, separators=(",", ":"), allow_nan=False)


def event_hash(previous: str, event_json: str) -> str:
    return hashlib.sha256(f"{previous}|{event_json}".encode()).hexdigest()


class Ledger:
    def __init__(self, path: Path):
        self.path = path

    def connect(self):
        return closing(sqlite3.connect(self.path, timeout=5))

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db, db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS inspection_events (
                    id TEXT PRIMARY KEY,
                    created_at_utc TEXT NOT NULL,
                    source_mode TEXT NOT NULL CHECK(source_mode IN
                        ('SAMPLE_PRESET','LIVE_AI_UPLOAD','LIVE_AI_WEBCAM')),
                    decision TEXT NOT NULL CHECK(decision IN
                        ('ALLOW_RECYCLE','DIVERT_QUARANTINE','RESCAN_HOLD')),
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    sha256_hash TEXT NOT NULL UNIQUE
                );
                CREATE INDEX IF NOT EXISTS events_decision ON inspection_events(decision);
                CREATE TABLE IF NOT EXISTS virtual_controller_events (
                    id INTEGER PRIMARY KEY,
                    boot_id TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    source_mode TEXT NOT NULL CHECK(source_mode = 'LOCAL_VIRTUAL_LAB'),
                    elapsed_ms INTEGER NOT NULL,
                    event TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS inspection_executions (
                    inspection_id TEXT NOT NULL REFERENCES inspection_events(id),
                    hardware_mode TEXT NOT NULL,
                    command_id TEXT NOT NULL UNIQUE,
                    payload_json TEXT NOT NULL,
                    receipt_json TEXT,
                    PRIMARY KEY (inspection_id, hardware_mode)
                );
            """)

    def ready(self) -> bool:
        try:
            with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=1)) as db:
                db.execute("SELECT 1 FROM inspection_events LIMIT 1")
            return True
        except sqlite3.Error:
            return False

    def append(self, event: dict) -> dict:
        payload = encode(event)
        with self.connect() as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT sha256_hash FROM inspection_events ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            previous_hash = previous[0] if previous else GENESIS
            digest = event_hash(previous_hash, payload)
            db.execute(
                "INSERT INTO inspection_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (event["event_id"], event["created_at_utc"], event["source_mode"],
                 event["decision"], payload, previous_hash, digest),
            )
        return {**event, "prev_hash": previous_hash, "sha256_hash": digest}

    def inspection(self, event_id: str):
        with self.connect() as db:
            row = db.execute("SELECT payload_json, prev_hash, sha256_hash FROM inspection_events WHERE id = ?",
                             (event_id,)).fetchone()
        if row is None:
            return None
        payload, previous, digest = row
        return {**json.loads(payload), "prev_hash": previous, "sha256_hash": digest}

    def executions(self, event_id: str):
        with self.connect() as db:
            rows = db.execute("SELECT payload_json, receipt_json FROM inspection_executions "
                              "WHERE inspection_id = ? ORDER BY rowid", (event_id,)).fetchall()
        return [{**json.loads(payload), "receipt": json.loads(receipt) if receipt else None}
                for payload, receipt in rows]

    def append_execution(self, execution, receipt):
        with self.connect() as db, db:
            db.execute("INSERT INTO inspection_executions VALUES (?, ?, ?, ?, ?)",
                       (execution["event_id"], execution["hardware_mode"], execution["command_id"],
                        encode(execution), encode(receipt) if receipt else None))

    def acknowledge_execution(self, command_id, receipt):
        with self.connect() as db, db:
            db.execute("UPDATE inspection_executions SET receipt_json = ? WHERE command_id = ? AND receipt_json IS NULL",
                       (encode(receipt), command_id))

    def recent(self, limit: int, offset: int, decision: Decision | None, *, include_executions=False) -> dict:
        condition = " WHERE decision = ?" if decision else ""
        args = (decision,) if decision else ()
        with self.connect() as db, db:
            db.execute("BEGIN")
            total = db.execute(f"SELECT COUNT(*) FROM inspection_events{condition}", args).fetchone()[0]
            rows = db.execute(
                f"""SELECT payload_json, prev_hash, sha256_hash FROM inspection_events{condition}
                    ORDER BY rowid DESC LIMIT ? OFFSET ?""", (*args, limit, offset),
            ).fetchall()
        items = [
            {**json.loads(payload), "prev_hash": previous, "sha256_hash": digest}
            for payload, previous, digest in rows
        ]
        if include_executions and items:
            placeholders = ",".join("?" for _ in items)
            by_id = {item["event_id"]: item for item in items}
            for item in items:
                item["executions"] = []
            with self.connect() as db:
                for key, payload, receipt in db.execute(
                    f"SELECT inspection_id, payload_json, receipt_json FROM inspection_executions "
                    f"WHERE inspection_id IN ({placeholders}) ORDER BY rowid", tuple(by_id)
                ):
                    by_id[key]["executions"].append({**json.loads(payload), "receipt": json.loads(receipt) if receipt else None})
        return {"total": total, "limit": limit, "offset": offset, "items": items}

    def recent_csv(self, limit: int) -> str:
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(EXPORT_FIELDS)
        for event in self.recent(limit, 0, None, include_executions=True)["items"]:
            if event["executions"]:
                first = event["executions"][0]
                receipt = first["receipt"] or {}
                event.update(hardware_mode=first["hardware_mode"], command_id=first["command_id"],
                             command_outcome=receipt.get("result", "UNCONFIRMED"),
                             acknowledged_servo_deg=receipt.get("servo_deg"))
            elif event.get("hardware_mode"):
                event["command_outcome"] = event.get("controller_result", "UNCONFIRMED")
            values = []
            for field in EXPORT_FIELDS:
                value = event.get(field)
                if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@"))
                                               or value.startswith(("\t", "\r", "\n"))):
                    value = "'" + value
                values.append(value)
            writer.writerow(values)
        return output.getvalue()

    def append_virtual_event(self, boot_id, timestamp, elapsed_ms, event):
        with self.connect() as db, db:
            db.execute("INSERT INTO virtual_controller_events (boot_id, created_at_utc, source_mode, elapsed_ms, event)"
                       " VALUES (?, ?, 'LOCAL_VIRTUAL_LAB', ?, ?)", (boot_id, timestamp, elapsed_ms, event))

    def metrics(self) -> dict:
        with self.connect() as db:
            total, quarantine, recycle, hold, tests = db.execute("""
                SELECT COUNT(*), COUNT(CASE WHEN decision = 'DIVERT_QUARANTINE' THEN 1 END),
                    COUNT(CASE WHEN decision = 'ALLOW_RECYCLE' THEN 1 END),
                    COUNT(CASE WHEN decision = 'RESCAN_HOLD' THEN 1 END),
                    COUNT(CASE WHEN source_mode = 'SAMPLE_PRESET' THEN 1 END)
                FROM inspection_events
            """).fetchone()
        return dict(total_scanned=total, quarantined_count=quarantine, recycled_count=recycle,
                    rescan_hold_count=hold, test_events=tests, upload_events=total - tests)
