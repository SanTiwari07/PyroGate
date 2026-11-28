import csv
import io
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import create_app
from app.services.ledger import GENESIS, encode, event_hash
from app.services.safety_gate import Detection


def image_bytes(sharp=True):
    image = Image.new("L", (64, 64), 0)
    if sharp:
        image.paste(255, (20, 20, 45, 45))
    stream = io.BytesIO()
    image.save(stream, "PNG")
    return stream.getvalue()


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "events.sqlite3")) as client:
        yield client


def run(client, scenario):
    response = client.post("/api/v1/scenarios", json={"scenario": scenario})
    assert response.status_code == 200, response.text
    return response.json()


def upload(client, content, **data):
    return client.post("/api/v1/inspect", files={"image": ("frame.png", content, "image/png")}, data=data)


def test_health_and_docs(client):
    response = client.get("/healthz")
    assert response.status_code == 503
    assert response.json()["onnx_ready"] is False
    assert client.get("/livez").json()["db_ready"] is True
    assert client.get("/docs").status_code == 200


@pytest.mark.parametrize(("scenario", "cmd", "reason"), [
    ("clean", "R", "VERIFIED_CLEAN"), ("hazard", "Q", "HAZARD:li_ion_cell"),
    ("uncertain", "Q", "UNCERTAIN_FAIL_SAFE"), ("blur", "H", "BLUR_QUALITY_FAIL"),
    ("empty", "H", "NO_OBJECT_DETECTED"), ("mixed", "Q", "HAZARD:li_ion_cell"),
    ("low_confidence", "H", "SUBTHRESHOLD_RECYCLE"),
])
def test_scenario_endpoint(client, scenario, cmd, reason):
    event = run(client, scenario)
    assert (event["source_mode"], event["cmd"], event["reason"]) == ("SAMPLE_PRESET", cmd, reason)
    assert event["safety_state"] == event["decision"]
    assert all("bbox" not in d for d in event["detections"])


def test_safe_uploads(client):
    event = upload(client, image_bytes()).json()
    assert (event["source_mode"], event["reason"], event["cmd"]) == ("LIVE_AI_UPLOAD", "MODEL_NOT_READY", "H")
    assert event["detections"] == []
    assert upload(client, image_bytes(False)).json()["reason"] == "BLUR_QUALITY_FAIL"
    event = upload(client, image_bytes(), thermal_delta_c=18, is_simulated_thermal="true").json()
    assert (event["cmd"], event["reason"], event["is_simulated_thermal"]) == ("Q", "THERMAL_ANOMALY", True)
    assert client.get("/api/v1/metrics").json()["upload_events"] == 3


def test_invalid_requests(client):
    for data, status, code in [(b"", 400, "EMPTY_FILE"), (b"PDF", 422, "INVALID_IMAGE_FORMAT"),
                               (b"x" * (6 * 1024 * 1024), 413, "PAYLOAD_TOO_LARGE")]:
        response = upload(client, data)
        assert response.status_code == status
        assert response.json()["error"]["code"] == code
    assert upload(client, image_bytes(), thermal_delta_c="nan").status_code == 422
    assert upload(client, image_bytes(), thermal_delta_c=18).status_code == 422
    assert upload(client, image_bytes(), source_mode="SAMPLE_PRESET").status_code == 422
    assert upload(client, image_bytes(), stream_mode="true", session_id="abc").status_code == 422
    assert client.post("/api/v1/scenarios", json={"scenario": "clean", "servo_deg": 180}).status_code == 422
    assert client.post("/api/v1/scenarios", json={"scenario": "unknown"}).status_code == 422
    assert client.get("/api/v1/events", params={"decision": "' OR 1=1"}).status_code == 422
    assert client.get("/api/v1/events?limit=0").status_code == 422
    assert client.get("/api/v1/events").json()["total"] == 0


@pytest.mark.parametrize("failure", ["exception", "invalid", "valid"])
def test_adapter_boundary(tmp_path, failure):
    class Detector:
        version = "unit-test-adapter"

        def detect(self, rgb):
            if failure == "exception":
                raise RuntimeError("Test crash")
            if failure == "invalid":
                return [Detection.model_construct(label="unknown", conf=.99)]
            return [Detection(label="pet_bottle", conf=.99)]

    with TestClient(create_app(tmp_path / "events.sqlite3", Detector())) as client:
        response = upload(client, image_bytes())
        assert response.status_code == 200
        assert response.json()["reason"] == ("VERIFIED_CLEAN" if failure == "valid" else "DETECTOR_FAILURE")


def test_restart_pagination_metrics_and_concurrent_hashes(tmp_path):
    path = tmp_path / "events.sqlite3"
    with TestClient(create_app(path)) as client, ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda scenario: run(client, scenario), ["clean", "mixed", "empty", "hazard"]))
    with TestClient(create_app(path)) as client:
        assert client.get("/api/v1/metrics").json() == {
            "total_scanned": 4, "quarantined_count": 2, "recycled_count": 1,
            "rescan_hold_count": 1, "test_events": 4, "upload_events": 0,
        }
        page = client.get("/api/v1/events?limit=1&offset=1&decision=DIVERT_QUARANTINE").json()
        assert page["total"] == 2 and len(page["items"]) == 1
        previous = GENESIS
        for event in reversed(client.get("/api/v1/events").json()["items"]):
            assert event.pop("prev_hash") == previous
            digest = event.pop("sha256_hash")
            assert digest == event_hash(previous, encode(event))
            previous = digest

@pytest.mark.parametrize(("label", "confidence", "expected", "reason"), [
    (None, 0, "H", "NO_OBJECT_DETECTED"),
    ("li_ion_cell", 0.4, "Q", "UNCERTAIN_FAIL_SAFE"),
    ("li_ion_cell", 0.33, "H", "EXPERIMENTAL_HOLD"),
    ("pouch_battery", 0.6, "Q", "HAZARD:pouch_battery"),
    ("pet_bottle", 0.99, "H", "DETECTOR_FAILURE"),
])
def test_experimental_detector_never_recycles(tmp_path, label, confidence, expected, reason):
    class Detector:
        version = "policy-test"
        mode = "experimental_battery"
        supported_classes = ("li_ion_cell", "pouch_battery")

        def detect(self, rgb):
            return [Detection(label=label, conf=confidence)] if label else []

    with TestClient(create_app(tmp_path / "event.sqlite3", Detector())) as client:
        assert client.get("/healthz").json()["supported_classes"] == list(Detector.supported_classes)
        result = upload(client, image_bytes()).json()
        assert (result["cmd"], result["reason"]) == (expected, reason)
        assert result["model_mode"] == "experimental_battery"
        assert run(client, "clean")["cmd"] == "R"


def test_corrupt_experimental_metadata_stays_on_hold(tmp_path, monkeypatch):
    (tmp_path / "metadata.json").write_text("broken", encoding="utf-8")
    monkeypatch.setenv("PYROGATE_MODEL_DIR", str(tmp_path))
    with TestClient(create_app(tmp_path / "event.sqlite3")) as client:
        health = client.get("/healthz")
        live = client.get("/livez")
        assert (health.status_code, live.status_code) == (503, 200)
        assert "metadata.json is invalid" in health.json()["model_status_reason"]
        assert live.json()["model_status_reason"] == health.json()["model_status_reason"]
        assert upload(client, image_bytes()).json()["cmd"] == "H"


@pytest.mark.parametrize(("label", "confidence", "expected", "reason"), [
    ("pet_bottle", 0.85, "H", "EXPERIMENTAL_HOLD"),
    ("metal_can", 0.72, "H", "EXPERIMENTAL_HOLD"),
    ("paper_cardboard", 0.68, "H", "EXPERIMENTAL_HOLD"),
    ("vape_device", 0.60, "Q", "HAZARD:vape_device"),
    ("powerbank", 0.90, "Q", "HAZARD:powerbank"),
    ("powerbank", 0.42, "Q", "UNCERTAIN_FAIL_SAFE"),
    (None, 0.0, "H", "NO_OBJECT_DETECTED"),
])
def test_seven_class_detector_routing(tmp_path, label, confidence, expected, reason):
    from app.services.yolox import CANONICAL_CLASSES

    class SevenDetector:
        version = "seven-class-test"
        mode = "seven_class"
        supported_classes = CANONICAL_CLASSES

        def detect(self, rgb):
            return [Detection(label=label, conf=confidence)] if label else []

    with TestClient(create_app(tmp_path / "event.sqlite3", SevenDetector())) as client:
        health = client.get("/healthz").json()
        assert health["model_mode"] == "seven_class"
        assert health["supported_classes"] == list(CANONICAL_CLASSES)
        assert health["mvp_classes"] == ["li_ion_cell", "pouch_battery", "metal_can"]
        assert set(health["deferred_classes"]) == {"pet_bottle", "paper_cardboard", "vape_device", "powerbank"}
        assert not health["live_recycle_authorized"]
        result = upload(client, image_bytes()).json()
        assert (result["cmd"], result["reason"]) == (expected, reason)
        assert result["model_mode"] == "seven_class"
        assert [d["label"] for d in result["detections"]] == ([label] if label else [])


def test_csv_export_preserves_source_and_hashes(client):
    header_only = client.get("/api/v1/export/csv")
    assert list(csv.DictReader(io.StringIO(header_only.text))) == []
    fixture = run(client, "clean")
    live = upload(client, image_bytes()).json()
    response = client.get("/api/v1/export/csv")
    assert response.headers["content-disposition"] == 'attachment; filename="pyrogate_audit.csv"'
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert len(rows) == 2
    for row, event in zip(rows, [live, fixture]):
        for field in ("event_id", "source_mode", "prev_hash", "sha256_hash"):
            assert row[field] == event[field]
    limited = client.get("/api/v1/export/csv?limit=1")
    assert [row["event_id"] for row in csv.DictReader(io.StringIO(limited.text))] == [live["event_id"]]
    assert client.get("/api/v1/export/csv?limit=1001").status_code == 422
