from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main
from app.main import create_app
from app.services import device
from test_device import BASE, OPERATOR_AUTH, demo, poll, report


def inspection(client, scenario):
    event = client.post("/api/v1/scenarios", json={"scenario": scenario}).json()
    return event, "/api/v1/events/" + event["event_id"]


def test_automatic_connected_receipt_survives_restart(demo, tmp_path):
    event, route = inspection(demo, "hazard")
    assert demo.get(route).json()["executions"] == []
    assert demo.get("/api/v1/events/" + str(uuid4())).status_code == 404
    assert report(demo).status_code == 200
    assert demo.post(route + "/sorting", headers={"X-Operator-Token": "bad"}, json={}).status_code == 401
    assert demo.get(route).json()["executions"] == []
    first = demo.post(route + "/sorting", headers=OPERATOR_AUTH, json={}).json()[0]
    assert first["hardware_mode"] == "WOKWI_SIMULATION"
    assert first["receipt"] is None
    command = poll(demo).json()
    assert command["event_id"] == event["event_id"]
    assert (command["command_id"], command["seq"], command["servo_deg"]) == (
        first["command_id"], first["command_seq"], 0)
    assert poll(demo).json()["has_new_command"] is False
    ack = {"command_id": command["command_id"], "seq": command["seq"], "result": "ACCEPTED"}
    mismatched = {**ack, "command_id": "b" * 32}
    assert report(demo, sample_seq=2, acknowledgement=mismatched).status_code == 200
    assert demo.get(route).json()["executions"][0]["receipt"] is None
    assert report(demo, sample_seq=3, acknowledgement=ack, last_cmd_seq=command["seq"],
                  servo_deg=0, safety_state="DIVERT_QUARANTINE").status_code == 200
    saved = demo.get(route).json()
    assert saved["inspection"] == event
    assert saved["executions"][0]["receipt"]["servo_deg"] == 0
    assert saved["executions"][0]["receipt"]["command_id"] == command["command_id"]
    assert demo.post(route + "/sorting", json={"mode": "virtual"}).json() == saved["executions"]
    assert demo.get("/api/v1/metrics").json()["total_scanned"] == 1
    with TestClient(create_app(tmp_path / "demo.sqlite")) as restarted:
        assert restarted.get(route).json() == saved
        assert restarted.get(BASE + "/status").json()["command"] is None


def test_lost_connected_receipt_requires_explicit_separate_simulation(demo, monkeypatch):
    now = 10.0
    monkeypatch.setattr(device, "monotonic", lambda: now)
    _, route = inspection(demo, "clean")
    assert demo.post(route + "/sorting", headers=OPERATOR_AUTH, json={"mode": "connected"}).status_code == 409
    assert report(demo).status_code == 200
    connected = demo.post(route + "/sorting", headers=OPERATOR_AUTH, json={}).json()[0]
    assert poll(demo).json()["has_new_command"] is True
    fallback = {"mode": "virtual", "separate_simulation": True}
    assert demo.post(route + "/sorting", json=fallback).status_code == 409
    assert demo.post("/api/v1/virtual/session").status_code == 409

    class Later(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(seconds=6)

    now += 6.0
    monkeypatch.setattr(main, "datetime", Later)
    assert demo.post(route + "/sorting", json={"mode": "virtual"}).json() == [connected]
    executions = demo.post(route + "/sorting", json=fallback).json()
    assert len(executions) == 2 and executions[0] == connected
    virtual = executions[1]
    assert virtual["hardware_mode"] == "LOCAL_VIRTUAL_LAB"
    assert virtual["receipt"]["servo_deg"] == 180
    assert virtual["command_id"] != connected["command_id"]
    assert virtual["controller_boot_id"] != connected["controller_boot_id"]
    assert demo.post(route + "/sorting", json=fallback).json() == executions


def test_concurrent_sorting_has_one_virtual_execution(demo):
    _, route = inspection(demo, "blur")
    with ThreadPoolExecutor(max_workers=4) as pool:
        replies = list(pool.map(lambda _: demo.post(route + "/sorting", json={}), range(4)))
    assert all(reply.status_code == 200 for reply in replies)
    executions = replies[0].json()
    assert all(reply.json() == executions for reply in replies)
    assert len(executions) == 1
    assert executions[0]["receipt"]["servo_deg"] == 90


def test_virtual_preference_wins_with_a_ready_connected_controller(demo):
    _, route = inspection(demo, "hazard")
    assert report(demo).status_code == 200
    execution = demo.post(route + "/sorting", headers=OPERATOR_AUTH, json={"mode": "virtual"}).json()[0]
    assert execution["hardware_mode"] == "LOCAL_VIRTUAL_LAB"
    assert execution["receipt"]["servo_deg"] == 0
    assert poll(demo).json()["has_new_command"] is False
    assert demo.get(BASE + "/status").json()["telemetry"]["servo_deg"] == 90


def test_sequential_connected_inspections_ready_after_two_second_lease(demo, monkeypatch):
    now = 10.0
    monkeypatch.setattr(device, "monotonic", lambda: now)
    _, first_route = inspection(demo, "hazard")
    _, second_route = inspection(demo, "blur")
    assert report(demo).status_code == 200
    first_exec = demo.post(first_route + "/sorting", headers=OPERATOR_AUTH, json={"mode": "connected"}).json()[0]
    cmd = poll(demo).json()
    ack = {"command_id": cmd["command_id"], "seq": cmd["seq"], "result": "ACCEPTED"}
    assert report(demo, sample_seq=2, last_cmd_seq=cmd["seq"], servo_deg=0,
                  safety_state="DIVERT_QUARANTINE", acknowledgement=ack).status_code == 200
    assert demo.post(second_route + "/sorting", headers=OPERATOR_AUTH, json={"mode": "connected"}).status_code == 409
    now += 2.0
    assert demo.get(BASE + "/status").json()["command"]["delivery"] == "expired"
    assert report(demo, sample_seq=3, last_cmd_seq=cmd["seq"], servo_deg=90, safety_state="RESCAN_HOLD").status_code == 200
    second_exec = demo.post(second_route + "/sorting", headers=OPERATOR_AUTH, json={"mode": "connected"}).json()[0]
    assert second_exec["command_id"] != first_exec["command_id"]
    assert poll(demo).json()["cmd"] == "H"
