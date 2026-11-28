from collections import deque
from copy import copy
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from time import monotonic
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import HTTPException
from pydantic import Field

from .device import DevicePayload, TTL_MS, utc
from .safety_gate import Outcome

DEVICE_ID = "virtual-esp32-01"
SOURCE_MODE = "LOCAL_VIRTUAL_LAB"
WATCHDOG_MS = 2500
ROUTES = {"Q": ("DIVERT_QUARANTINE", 0), "R": ("ALLOW_RECYCLE", 180), "H": ("RESCAN_HOLD", 90)}


class VirtualInput(DevicePayload):
    action: Literal["heartbeat", "connect", "disconnect", "distance", "press", "release", "reset"]
    distance_cm: Annotated[float, Field(ge=2, le=400, allow_inf_nan=False)] | None = None


@dataclass
class VirtualPolicy:
    """Behavioral counterpart of the connected firmware policy."""

    state: str = "IDLE"
    sequence: int = 0
    last_contact: int = 0
    lease_end: int = 0

    def update(self, now, pressed, sensor_ok, object_present):
        if pressed:
            self.state = "EMERGENCY_STOP"
        if self.state == "EMERGENCY_STOP":
            return
        if now - self.last_contact >= WATCHDOG_MS:
            self.state = "COMM_FAULT_SAFE"
        elif not sensor_ok:
            self.state = "SENSOR_FAULT"
        elif self.state == "SENSOR_FAULT":
            self.state = "IDLE"
        elif self.state in {"ALLOW_RECYCLE", "DIVERT_QUARANTINE"} and (not object_present or now >= self.lease_end):
            self.state = "RESCAN_HOLD"

    def heartbeat(self, now, sensor_ok):
        self.last_contact = now
        if self.state == "COMM_FAULT_SAFE":
            self.state = "IDLE" if sensor_ok else "SENSOR_FAULT"

    def reset(self, now, pressed):
        if pressed or self.state != "EMERGENCY_STOP":
            return False
        self.state = "IDLE"
        self.last_contact = now
        return True

    def apply(self, outcome, seq, now, age, ttl, sensor_ok, object_present):
        if seq <= 0 or ROUTES.get(outcome.cmd) != (outcome.decision, outcome.servo_deg) or not 0 < ttl <= TTL_MS:
            result = "INVALID_CMD"
        elif age >= ttl:
            result = "EXPIRED_CMD"
        elif seq <= self.sequence:
            result = "STALE_SEQ"
        elif self.state == "EMERGENCY_STOP":
            return "ESTOP_ACTIVE_REJECTED"
        elif outcome.cmd == "R" and not sensor_ok:
            result = "SENSOR_FAULT_REJECTED"
        elif outcome.cmd == "R" and not object_present:
            result = "NO_OBJECT_REJECTED"
        else:
            self.state = outcome.decision
            self.sequence = seq
            self.last_contact = now
            self.lease_end = now + ttl - age
            return "ACCEPTED"
        if self.state == "ALLOW_RECYCLE":
            self.state = "RESCAN_HOLD"
        return result


class VirtualLab:
    def __init__(self, log_event):
        self.log_event = log_event
        self.lock = Lock()
        self.boot_id = None
        self.policy = VirtualPolicy()
        self.link = False
        self.distance = 30.0
        self.pressed = False
        self.next_sequence = 0
        self.generation = 0
        self.command = None
        self.ack = None
        self.log = deque(maxlen=24)

    @staticmethod
    def clock():
        return int(monotonic() * 1000)

    @property
    def object_present(self):
        return self.distance is not None and self.distance < 15

    def append(self, now, message):
        elapsed = now - self.started
        self.log.appendleft({"ms": elapsed, "event": message})
        self.log_event(self.boot_id, utc(datetime.now(timezone.utc)), elapsed, message)

    def advance(self, now):
        previous = self.policy.state
        self.policy.update(now, self.pressed, self.distance is not None, self.object_present)
        if now - self.policy.last_contact >= WATCHDOG_MS:
            if self.link:
                self.generation += 1
            self.link = False
        if previous != self.policy.state:
            self.append(now, "WATCHDOG_TIMEOUT" if self.policy.state == "COMM_FAULT_SAFE" else self.policy.state)

    def require_boot(self, boot_id):
        if boot_id != self.boot_id:
            raise HTTPException(409, "Open a current Virtual Hardware Lab session.")

    def active(self):
        with self.lock:
            if not self.boot_id:
                return False
            self.advance(self.clock())
            return self.link or self.policy.state in {"ALLOW_RECYCLE", "DIVERT_QUARANTINE"}

    def start(self):
        with self.lock:
            now = self.clock()
            if self.boot_id:
                self.advance(now)
                if self.link:
                    raise HTTPException(409, "A Virtual Hardware Lab session is already open.")
            self.boot_id = uuid4().hex
            self.started = now
            self.policy = VirtualPolicy(last_contact=now)
            self.link = True
            self.distance = 30.0
            self.pressed = False
            self.next_sequence = 0
            self.generation = 0
            self.command = self.ack = None
            self.log.clear()
            self.append(now, "VIRTUAL_BOOT")
            return self.snapshot()

    def close(self, boot_id):
        with self.lock:
            if boot_id == self.boot_id:
                self.boot_id = None
                self.link = False

    def control(self, boot_id, request):
        with self.lock:
            self.require_boot(boot_id)
            now = self.clock()
            self.advance(now)
            action = request.action
            if action == "distance":
                present = self.object_present
                self.distance = request.distance_cm
                if not present and self.object_present:
                    self.append(now, "DROP_DETECTED")
            elif action == "press":
                self.pressed = True
            elif action == "release":
                self.pressed = False
                self.append(now, "ESTOP_RELEASED")
            elif action == "reset":
                if not self.policy.reset(now, self.pressed):
                    raise HTTPException(409, "Release the emergency stop before resetting its latch.")
                self.append(now, "ESTOP_RESET")
            elif action == "disconnect":
                self.link = False
                self.generation += 1
                self.append(now, "LINK_DISABLED")
            elif action == "connect":
                self.link = True
                self.generation += 1
                self.append(now, "LINK_RESTORED")
            if self.link:
                self.policy.heartbeat(now, self.distance is not None)
            self.advance(now)
            return self.snapshot()

    def begin_upload(self, boot_id):
        with self.lock:
            self.require_boot(boot_id)
            now = self.clock()
            self.advance(now)
            if not self.link:
                raise HTTPException(409, "Reconnect the virtual controller before sending a command.")
            return now, self.generation

    def dispatch(self, boot_id, outcome: Outcome, record, *, source, started=None, guided=False):
        with self.lock:
            self.require_boot(boot_id)
            now = self.clock()
            self.advance(now)
            if not self.link:
                raise HTTPException(409, "Reconnect the virtual controller before sending a command.")
            if started is not None:
                began, generation = started
                if generation != self.generation or now - began >= TTL_MS or self.command and self.issued > began:
                    raise HTTPException(409, "The virtual inspection is stale. Inspect again.")
            if source == "LIVE_AI_UPLOAD" and outcome.cmd == "R":
                raise HTTPException(409, "Experimental image inspections cannot command recycling.")
            seq = self.next_sequence + 1
            command_id = uuid4().hex
            policy = copy(self.policy)
            result = policy.apply(outcome, seq, now, 0, TTL_MS, self.distance is not None, self.object_present)
            receipt = {
                "command_id": command_id, "seq": seq, "result": result,
                "servo_deg": {"ALLOW_RECYCLE": 180, "DIVERT_QUARANTINE": 0}.get(policy.state, 90),
                "safety_state": policy.state, "distance_cm": self.distance,
                "estop_active": policy.state == "EMERGENCY_STOP", "watchdog_ok": policy.state != "COMM_FAULT_SAFE",
                "received_at_utc": utc(datetime.now(timezone.utc)),
            } if guided else None
            event = record(seq, {
                "hardware_mode": SOURCE_MODE, "controller_boot_id": boot_id,
                "command_id": command_id, "controller_result": result,
                **({"receipt": receipt} if guided else {}),
            })
            self.policy = policy
            self.next_sequence = seq
            self.issued = now
            self.command = {"event_id": event["event_id"], "command_id": command_id, "seq": seq,
                            "servo_deg": outcome.servo_deg, "decision_source": source}
            self.ack = {"command_id": command_id, "seq": seq, "result": result, "source_mode": SOURCE_MODE}
            self.append(now, result)
            self.advance(self.clock())
            return event

    def snapshot(self):
        state = self.policy.state
        red = state in {"DIVERT_QUARANTINE", "EMERGENCY_STOP"}
        green = state == "ALLOW_RECYCLE"
        return {
            "device_id": DEVICE_ID, "boot_id": self.boot_id, "source_mode": SOURCE_MODE,
            "connected": self.link, "distance_cm": self.distance, "object_present": self.object_present,
            "servo_deg": 0 if state == "DIVERT_QUARANTINE" else 180 if green else 90,
            "safety_state": state, "estop_pressed": self.pressed, "estop_active": state == "EMERGENCY_STOP",
            "watchdog_ok": state != "COMM_FAULT_SAFE", "red": red, "green": green,
            "yellow": not red and not green and state != "IDLE", "buzzer": red,
            "command": self.command, "acknowledgement": self.ack, "log": list(self.log),
        }
