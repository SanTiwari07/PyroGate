import pytest
from fastapi.testclient import TestClient

from app import device_ingress
from app.main import create_app
from app.services import device

BASE = "/api/v1/device"
DEVICE = {"device_id": device.DEVICE_ID}
BOOT = "a" * 32
DEVICE_AUTH = {"X-Device-Token": "d" * 40}
OPERATOR_AUTH = {"X-Operator-Token": "o" * 40}


@pytest.fixture
def demo(monkeypatch, tmp_path):
    monkeypatch.setenv("PYROGATE_DEVICE_TOKEN", DEVICE_AUTH["X-Device-Token"])
    monkeypatch.setenv("PYROGATE_OPERATOR_TOKEN", OPERATOR_AUTH["X-Operator-Token"])
    with TestClient(create_app(tmp_path / "demo.sqlite")) as client:
        yield client


def report(client, **updates):
    payload = {
        **DEVICE, "boot_id": BOOT, "sample_seq": 1,
        "source_mode": "WOKWI_SIMULATION", "distance_cm": 10.0, "servo_deg": 90,
        "safety_state": "IDLE", "estop_active": False, "watchdog_ok": True, "last_cmd_seq": 0,
        **updates,
    }
    return client.post(BASE + "/telemetry", headers=DEVICE_AUTH, json=payload)


def poll(client, **updates):
    return client.get(BASE + "/command", headers=DEVICE_AUTH,
                      params={**DEVICE, "boot_id": BOOT, **updates})


def send(client, scenario="clean"):
    return client.post(BASE + "/command", headers=OPERATOR_AUTH,
                       json={**DEVICE, "scenario": scenario})


@pytest.mark.parametrize("scenario,angle,cmd,state", [
    ("clean", 180, "R", "ALLOW_RECYCLE"),
    ("hazard", 0, "Q", "DIVERT_QUARANTINE"),
    ("blur", 90, "H", "RESCAN_HOLD"),
])
def test_fixture_command_and_ack(demo, scenario, angle, cmd, state):
    assert send(demo, scenario).status_code == 409
    assert report(demo).status_code == 200
    assert poll(demo).json()["has_new_command"] is False
    event = send(demo, scenario).json()
    command = poll(demo).json()
    assert command["event_id"] == event["event_id"]
    assert command["seq"] == event["command_seq"]
    assert (command["servo_deg"], command["cmd"], command["safety_state"]) == (angle, cmd, state)
    assert command["decision_source"] == "SAMPLE_PRESET"
    assert poll(demo).json()["has_new_command"] is False
    ack = {"seq": command["seq"], "command_id": command["command_id"], "result": "ACCEPTED"}
    assert report(demo, sample_seq=2, last_cmd_seq=command["seq"], servo_deg=angle,
                  safety_state=state, acknowledgement=ack).status_code == 200
    status = demo.get(BASE + "/status").json()
    assert status["connection"] == "connected"
    assert status["telemetry"]["servo_deg"] == angle
    assert status["acknowledgement"]["command_id"] == command["command_id"]
    assert demo.get("/api/v1/events").json()["items"][0]["command_seq"] == command["seq"]


def test_authentication_and_validation(demo):
    assert demo.get(BASE + "/command", params={**DEVICE, "boot_id": BOOT}).status_code == 401
    assert demo.post(BASE + "/command", headers=DEVICE_AUTH,
                     json={**DEVICE, "scenario": "clean"}).status_code == 401
    assert demo.post(BASE + "/command", headers=OPERATOR_AUTH,
                     json={**DEVICE, "cmd": "R"}).status_code == 422
    assert report(demo, source_mode="PHYSICAL").status_code == 422
    assert report(demo, servo_deg=180).status_code == 422
    assert report(demo, sample_seq=True).status_code == 422
    assert report(demo).status_code == 200
    assert demo.post("/api/v1/scenarios", json={"scenario": "clean"}).json()["command_seq"] is None
    assert poll(demo).json()["has_new_command"] is False
    assert report(demo).status_code == 409
    assert report(demo, sample_seq=3).status_code == 200
    assert report(demo, sample_seq=2).status_code == 409


def test_expiry_disconnect_and_restart(demo, monkeypatch, tmp_path):
    clock = iter([10.0] * 30)
    monkeypatch.setattr(device, "monotonic", lambda: next(clock))
    report(demo)
    send(demo)
    monkeypatch.setattr(device, "monotonic", lambda: 12.0)
    assert poll(demo).json()["has_new_command"] is False
    monkeypatch.setattr(device, "monotonic", lambda: 16.0)
    assert demo.get(BASE + "/status").json()["connection"] == "disconnected"
    assert poll(demo).status_code == 409
    assert report(demo, sample_seq=2).status_code == 200
    seq = send(demo).json()["command_seq"]
    boot = "b" * 32
    assert report(demo, boot_id=boot).status_code == 200
    assert report(demo, sample_seq=3).status_code == 409
    assert poll(demo).status_code == 409
    assert poll(demo, boot_id=boot).json()["has_new_command"] is False
    with TestClient(create_app(tmp_path / "demo.sqlite")) as restarted:
        assert restarted.get(BASE + "/status").json()["telemetry"] is None
        assert poll(restarted, boot_id=boot).status_code == 409
        assert report(restarted, boot_id=boot, last_cmd_seq=seq).status_code == 200
        assert poll(restarted, boot_id=boot).json()["has_new_command"] is False
        assert send(restarted).json()["command_seq"] > seq


def test_tunnel_ingress_is_device_only(monkeypatch):
    requests = []

    def forward(*args):
        requests.append(args)
        return device_ingress.Response(status_code=204)

    monkeypatch.setattr(device_ingress, "forward", forward)
    client = TestClient(device_ingress.app)
    assert client.get("/docs").status_code == 404
    assert client.get(BASE + "/status").status_code == 404
    assert client.post(BASE + "/command", headers=OPERATOR_AUTH).status_code == 405
    assert client.post("/api/v1/inspect").status_code == 404
    assert client.get(BASE + "/command").status_code == 401
    assert client.post(BASE + "/telemetry", headers=DEVICE_AUTH, content=b"x" * 1025).status_code == 413
    assert requests == []
    assert poll(client).status_code == 204
    assert requests[0][0] == "GET"
