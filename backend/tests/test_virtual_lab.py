import shutil
import sqlite3
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services import virtual_lab
from app.services.safety_gate import Outcome
from test_device import demo, report, poll, send

SESSION = "/api/v1/virtual/session"


def test_modes_sensor_routes_estop_and_watchdog(demo, monkeypatch, tmp_path):
    now = 10
    monkeypatch.setattr(virtual_lab, "monotonic", lambda: now)
    assert report(demo).status_code == 200
    assert send(demo).status_code == 200
    boot = demo.post(SESSION).json()["boot_id"]
    route = SESSION + "/" + boot

    def control(action, **fields):
        result = demo.post(route + "/control", json={"action": action, **fields})
        assert result.status_code == 200
        return result.json()

    def fixture(scenario):
        result = demo.post(route + "/scenarios", json={"scenario": scenario})
        assert result.status_code == 200
        return result.json()

    assert poll(demo).json()["has_new_command"] is False
    assert send(demo).status_code == 409
    assert demo.get("/api/v1/device/status").json()["telemetry"]["servo_deg"] == 90
    rejected = fixture("clean")
    assert (rejected["command_seq"], rejected["controller_result"]) == (1, "NO_OBJECT_REJECTED")
    assert not control("distance", distance_cm=15)["object_present"]
    assert control("distance", distance_cm=14)["object_present"]
    recycled = fixture("clean")
    state = control("heartbeat")
    assert (state["servo_deg"], state["green"], state["command"]["event_id"]) == (180, True, recycled["event_id"])
    assert state["acknowledgement"]["command_id"] == recycled["command_id"]
    assert state["acknowledgement"]["source_mode"] == "LOCAL_VIRTUAL_LAB"
    assert fixture("hazard")["controller_result"] == "ACCEPTED"
    assert control("heartbeat")["buzzer"]
    assert fixture("blur")["controller_result"] == "ACCEPTED"
    assert control("heartbeat")["servo_deg"] == 90
    assert control("distance", distance_cm=None)["safety_state"] == "SENSOR_FAULT"
    assert fixture("clean")["controller_result"] == "SENSOR_FAULT_REJECTED"
    control("distance", distance_cm=10)
    assert fixture("clean")["controller_result"] == "ACCEPTED"
    state = control("press")
    assert (state["servo_deg"], state["estop_active"], state["buzzer"]) == (90, True, True)
    assert fixture("hazard")["controller_result"] == "ESTOP_ACTIVE_REJECTED"
    assert control("release")["estop_active"]
    assert control("reset")["safety_state"] == "IDLE"
    fixture("clean")
    control("disconnect")
    now = 12.25
    state = control("heartbeat")
    assert state["servo_deg"] == 90 and state["watchdog_ok"]
    now = 12.5
    state = control("heartbeat")
    assert not state["watchdog_ok"] and not state["connected"]
    assert control("connect")["safety_state"] == "IDLE"
    assert demo.delete(route).status_code == 200
    assert demo.post(route + "/scenarios", json={"scenario": "clean"}).status_code == 409
    assert send(demo).status_code == 200
    rows = demo.get("/api/v1/events").json()["items"]
    assert next(row for row in rows if row["event_id"] == recycled["event_id"])["hardware_mode"] == "LOCAL_VIRTUAL_LAB"
    with sqlite3.connect(tmp_path / "demo.sqlite") as db:
        sources = db.execute("SELECT DISTINCT source_mode, boot_id FROM virtual_controller_events").fetchall()
        events = {row[0] for row in db.execute("SELECT event FROM virtual_controller_events")}
    assert sources == [("LOCAL_VIRTUAL_LAB", boot)]
    assert {"DROP_DETECTED", "EMERGENCY_STOP", "WATCHDOG_TIMEOUT", "LINK_RESTORED"} <= events
    with TestClient(create_app(tmp_path / "demo.sqlite")) as restarted:
        assert restarted.post(route + "/scenarios", json={"scenario": "clean"}).status_code == 409
        assert restarted.delete(route).status_code == 200
        assert restarted.post(SESSION).json()["boot_id"] != boot
        assert any(row["event_id"] == recycled["event_id"] for row in restarted.get("/api/v1/events").json()["items"])


def test_virtual_policy_matches_native_connected_trace(tmp_path):
    compiler = shutil.which("g++")
    if not compiler:
        pytest.skip("Install g++ to compile the native firmware comparison trace.")
    source = Path(__file__).resolve().parents[2] / "wokwi/PyroGate/tests/policy_trace.cpp"
    binary = tmp_path / "controller-trace.exe"
    subprocess.run([compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", str(source), "-o", str(binary)], check=True)
    native = subprocess.check_output([str(binary)], text=True).splitlines()
    policy = virtual_lab.VirtualPolicy()
    trace = []
    recycle = Outcome("ALLOW_RECYCLE", "R", 180, "fixture")
    quarantine = Outcome("DIVERT_QUARANTINE", "Q", 0, "fixture")

    def sample(result="ACCEPTED"):
        angle = {"ALLOW_RECYCLE": 180, "DIVERT_QUARANTINE": 0}.get(policy.state, 90)
        trace.append(f"{policy.state} {angle} {policy.sequence} {result}")

    sample(policy.apply(recycle, 1, 100, 0, 2000, True, False))
    sample(policy.apply(recycle, 2, 200, 500, 2000, True, True))
    policy.heartbeat(800, True)
    policy.update(1699, False, True, True)
    sample()
    policy.update(1700, False, True, True)
    sample()
    sample(policy.apply(recycle, 2, 1701, 0, 2000, True, True))
    sample(policy.apply(recycle, 3, 1701, 2000, 2000, True, True))
    policy.update(3300, False, True, True)
    sample()
    policy.heartbeat(3400, True)
    policy.update(3500, True, True, True)
    sample(policy.apply(quarantine, 4, 3501, 0, 2000, True, True))
    assert policy.reset(3600, False)
    sample()
    policy.heartbeat(3600, True)
    policy.update(3700, False, False, False)
    sample(policy.apply(recycle, 4, 3701, 0, 2000, False, False))
    policy.update(3800, False, True, False)
    sample(policy.apply(quarantine, 5, 3801, 0, 2000, True, True))
    assert trace == native
