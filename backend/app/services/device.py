import hmac
import os
from datetime import datetime, timedelta, timezone
from threading import Lock
from time import monotonic, time_ns
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .safety_gate import Outcome

DEVICE_ID = "wokwi-esp32-01"
SOURCE_MODE = "WOKWI_SIMULATION"
TTL_MS = 2000
LIVE_SECONDS = 5
MAX_SEQ = 2**53 - 1
BOOT_PATTERN = "^[0-9a-f]{32}$"
Sequence = Annotated[int, Field(ge=0, le=MAX_SEQ)]
State = Literal[
    "IDLE", "ALLOW_RECYCLE", "DIVERT_QUARANTINE", "RESCAN_HOLD",
    "COMM_FAULT_SAFE", "EMERGENCY_STOP", "SENSOR_FAULT",
]
DeviceToken = Annotated[str | None, Header(alias="X-Device-Token", max_length=128)]
ANGLES = {"ALLOW_RECYCLE": 180, "DIVERT_QUARANTINE": 0}
DecisionSource = Literal["SAMPLE_PRESET", "LIVE_AI_UPLOAD"]


class DevicePayload(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Acknowledgement(DevicePayload):
    command_id: Annotated[str, Field(pattern=BOOT_PATTERN)]
    seq: Sequence
    result: Literal[
        "ACCEPTED", "INVALID_CMD", "EXPIRED_CMD", "STALE_SEQ",
        "ESTOP_ACTIVE_REJECTED", "SENSOR_FAULT_REJECTED", "NO_OBJECT_REJECTED",
    ]


class Telemetry(DevicePayload):
    device_id: Literal["wokwi-esp32-01"]
    source_mode: Literal["WOKWI_SIMULATION"]
    boot_id: Annotated[str, Field(pattern=BOOT_PATTERN)]
    sample_seq: Annotated[int, Field(ge=1, le=MAX_SEQ)]
    distance_cm: Annotated[float, Field(ge=2, le=400, allow_inf_nan=False)] | None
    servo_deg: Literal[0, 90, 180]
    safety_state: State
    estop_active: bool
    watchdog_ok: bool
    last_cmd_seq: Sequence
    acknowledgement: Acknowledgement | None = None

    @model_validator(mode="after")
    def validate_state(self):
        if (self.servo_deg != ANGLES.get(self.safety_state, 90)
                or self.estop_active != (self.safety_state == "EMERGENCY_STOP")
                or self.watchdog_ok != (self.safety_state != "COMM_FAULT_SAFE")
                or self.safety_state == "ALLOW_RECYCLE" and
                (self.distance_cm is None or self.distance_cm >= 15)):
            raise ValueError("Inconsistent device state")
        return self


def utc(now: datetime) -> str:
    return now.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class DeviceBroker:
    """One simulated device and one in-process, short-lived command slot."""

    def __init__(self):
        self.token = os.getenv("PYROGATE_DEVICE_TOKEN", "").encode()
        self.operator_token = os.getenv("PYROGATE_OPERATOR_TOKEN", "").encode()
        self.lock = Lock()
        self.boot_id = None
        self.telemetry = None
        self.telemetry_at = None
        self.telemetry_received = None
        self.heartbeat_at = None
        self.heartbeat = None
        self.command = None
        self.issued = 0.0
        self.served = False
        self.acknowledgement = None
        self.seq = 0
        self.retired_boots = set()
        self.mode_generation = 0

    @property
    def enabled(self):
        return min(len(self.token), len(self.operator_token)) >= 32 and self.token != self.operator_token

    def authorize(self, supplied: str | None, *, operator=False):
        if not self.enabled:
            raise HTTPException(503, "Connected Wokwi is disabled.")
        expected = self.operator_token if operator else self.token
        if not supplied or not hmac.compare_digest(supplied.encode(), expected):
            raise HTTPException(401, "Invalid simulator credential.")

    def connected(self, now: float):
        return (self.heartbeat is not None and self.telemetry_received is not None
                and now - min(self.heartbeat, self.telemetry_received) < LIVE_SECONDS)

    def note_heartbeat(self, now: float):
        self.heartbeat = now
        self.heartbeat_at = utc(datetime.now(timezone.utc))

    def begin_upload(self):
        with self.lock:
            now = monotonic()
            if not self.connected(now):
                raise HTTPException(409, "Wait for authenticated Wokwi telemetry before sending an inspection.")
            return self.boot_id, now, self.mode_generation

    def park(self):
        with self.lock:
            if (self.command and self.served and monotonic() - self.issued < TTL_MS / 1000):
                raise HTTPException(409, "Wait for the current Wokwi command lease to end before switching modes.")
            self.command = self.acknowledgement = None
            self.mode_generation += 1

    def enqueue(self, outcome: Outcome, record, *, source: DecisionSource = "SAMPLE_PRESET", upload=None):
        with self.lock:
            now = monotonic()
            if not self.connected(now):
                raise HTTPException(409, "Wait for authenticated Wokwi telemetry before sending a command.")
            if source == "LIVE_AI_UPLOAD":
                if (upload is None or upload[0] != self.boot_id or upload[2] != self.mode_generation
                        or now - upload[1] >= TTL_MS / 1000 or self.issued > upload[1]):
                    raise HTTPException(409, "The inspection no longer matches the current Wokwi session. Inspect again.")
                if self.telemetry.estop_active:
                    raise HTTPException(409, "Release and reset the Wokwi emergency stop before sending an inspection.")
                if outcome.cmd == "R":
                    raise HTTPException(409, "Experimental image inspections cannot command recycling.")
            self.seq = max(self.seq + 1, self.telemetry.last_cmd_seq + 1, time_ns() // 1_000_000)
            if self.seq > MAX_SEQ:
                raise HTTPException(409, "Simulator sequence exhausted. Restart the demo.")
            command_id = uuid4().hex
            event = record(self.seq, {
                "hardware_mode": SOURCE_MODE, "controller_boot_id": self.boot_id, "command_id": command_id,
            })
            stamp = datetime.now(timezone.utc)
            self.command = dict(
                device_id=DEVICE_ID, boot_id=self.boot_id, command_id=command_id,
                seq=self.seq, cmd=outcome.cmd, safety_state=outcome.decision,
                servo_deg=outcome.servo_deg, reason=outcome.reason, ttl_ms=TTL_MS,
                issued_at_utc=utc(stamp), expires_at_utc=utc(stamp + timedelta(milliseconds=TTL_MS)),
                decision_source=source, event_id=event["event_id"],
            )
            self.issued = monotonic()
            self.served = False
            self.acknowledgement = None
            return event

    def poll(self, boot_id: str, last_seq: int):
        with self.lock:
            now = monotonic()
            if boot_id != self.boot_id or not self.connected(now):
                raise HTTPException(409, "Send a fresh telemetry sample before polling.")
            self.note_heartbeat(now)
            empty = dict(device_id=DEVICE_ID, boot_id=boot_id, has_new_command=False)
            age = int((now - self.issued) * 1000)
            if not self.command or self.served or age >= TTL_MS or last_seq >= self.seq:
                return empty
            self.served = True
            return {**self.command, "has_new_command": True, "age_ms": age, "expired": False}

    def receive(self, sample: Telemetry):
        with self.lock:
            if sample.boot_id != self.boot_id:
                if sample.boot_id in self.retired_boots:
                    raise HTTPException(409, "Retired simulator boot.")
                if self.boot_id is not None:
                    self.retired_boots.add(self.boot_id)
                self.boot_id = sample.boot_id
                self.command = self.telemetry = self.acknowledgement = None
            if self.telemetry and (sample.sample_seq <= self.telemetry.sample_seq
                                   or sample.last_cmd_seq < self.telemetry.last_cmd_seq):
                raise HTTPException(409, "Stale telemetry sample.")
            self.telemetry = sample
            self.telemetry_at = utc(datetime.now(timezone.utc))
            self.telemetry_received = monotonic()
            self.note_heartbeat(self.telemetry_received)
            if (sample.estop_active and self.command and not self.served
                    and self.command["decision_source"] == "LIVE_AI_UPLOAD"):
                self.command = None
            ack = sample.acknowledgement
            if (ack and self.command and self.served and ack.seq == self.seq
                    and ack.command_id == self.command["command_id"]
                    and (ack.result != "ACCEPTED" or sample.last_cmd_seq == ack.seq)
                    and self.acknowledgement is None):
                self.acknowledgement = {**ack.model_dump(), "received_at_utc": self.telemetry_at}
            return {"status": "recorded", "received_at_utc": self.telemetry_at}

    def status(self):
        with self.lock:
            now = monotonic()
            command = None
            if self.command:
                expired = now - self.issued >= TTL_MS
                delivery = "expired" if expired else "delivered" if self.served else "pending"
                command = {**self.command, "delivery": delivery}
            return {
                "device_id": DEVICE_ID, "source_mode": SOURCE_MODE,
                "connection": "connected" if self.connected(now) else "disconnected" if self.enabled else "unavailable",
                "last_heartbeat_at_utc": self.heartbeat_at,
                "last_telemetry_at_utc": self.telemetry_at,
                "telemetry": self.telemetry, "command": command,
                "acknowledgement": self.acknowledgement,
            }


def device_routes(broker: DeviceBroker) -> APIRouter:
    router = APIRouter(prefix="/api/v1/device")

    @router.get("/command")
    def poll(
        response: Response, device_id: Literal["wokwi-esp32-01"],
        boot_id: Annotated[str, Query(pattern=BOOT_PATTERN)],
        last_seq: Annotated[int, Query(ge=0, le=MAX_SEQ)] = 0,
        token: DeviceToken = None,
    ):
        broker.authorize(token)
        response.headers["Cache-Control"] = "no-store"
        return broker.poll(boot_id, last_seq)

    @router.post("/telemetry")
    def telemetry(sample: Telemetry, token: DeviceToken = None):
        broker.authorize(token)
        return broker.receive(sample)

    @router.get("/status")
    def status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        return broker.status()

    return router
