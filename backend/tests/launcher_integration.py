"""Run explicitly with pytest after setting up the authorized local export."""

import os
import shutil
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / ".tools" / "seven-class-run2-best-onnx"
IMAGE = ROOT / ".tools" / "datasets" / "seven-class-train-mix" / "val2017" / "0000001.jpg"
VERSION = "pyrogate-seven-e3-7445578a"


@contextmanager
def launch(tmp_path, profile, *args, model_dir=None):
    with socket.socket() as first, socket.socket() as second:
        for listener in (first, second):
            listener.bind(("127.0.0.1", 0))
        backend, frontend = (listener.getsockname()[1] for listener in (first, second))

    env = os.environ.copy()
    env.pop("PYROGATE_MODEL_DIR", None)
    env.update(PYROGATE_DB_PATH=str(tmp_path / "inspections.sqlite3"), PIP_NO_INDEX="1", npm_config_offline="true")
    if model_dir is not None:
        env["PYROGATE_MODEL_DIR"] = str(model_dir)
    log = tmp_path / f"{profile}.log"
    with log.open("w") as output, httpx.Client(base_url=f"http://127.0.0.1:{frontend}", trust_env=False) as client:
        process = subprocess.Popen(
            [shutil.which("pwsh") or "powershell", "-NoProfile", "-File", str(ROOT / "start.ps1"),
             "-BackendPort", str(backend), "-FrontendPort", str(frontend), *args],
            cwd=tmp_path, env=env, stdout=output, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        try:
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    if client.get("/livez", timeout=1).status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.2)
            else:
                raise AssertionError(log.read_text(errors="replace"))
            yield client
        finally:
            subprocess.run(
                ["taskkill.exe", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False,
            )
            process.wait(timeout=10)


def assert_genuine_inference(client):
    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json()["model_version"] == VERSION
    response = client.post("/api/v1/inspect", files={"image": (IMAGE.name, IMAGE.read_bytes(), "image/jpeg")})
    response.raise_for_status()
    event = response.json()
    assert event["source_mode"] == "LIVE_AI_UPLOAD"
    assert event["model_version"] == VERSION
    assert event["inference_ms"] > 0
    assert event["cmd"] == "Q"
    assert any(d["label"] == "li_ion_cell" and d["conf"] >= 0.55 and d["bbox"] for d in event["detections"])
    return event


def test_default_and_offline_discovery_retain_history(tmp_path):
    with launch(tmp_path, "normal") as client:
        first = assert_genuine_inference(client)
    with launch(tmp_path, "offline", "-Offline") as client:
        saved = client.get(f"/api/v1/events/{first['event_id']}").json()["inspection"]
        assert saved["sha256_hash"] == first["sha256_hash"]
        assert assert_genuine_inference(client)["event_id"] != first["event_id"]


def test_explicit_relative_path_overrides_environment(tmp_path):
    missing = tmp_path / "nonexistent configured model"
    with launch(tmp_path, "environment", "-Offline", model_dir=missing) as client:
        health = client.get("/healthz")
        assert health.status_code == 503
        assert "selected model directory is missing" in health.json()["model_status_reason"]
    with launch(tmp_path, "explicit", "-Offline", "-ModelDir", str(EXPORT.relative_to(ROOT)), model_dir=missing) as client:
        assert_genuine_inference(client)
    spaced = tmp_path / "authorized model with spaces"
    spaced.mkdir()
    for name in ("metadata.json", "model.onnx"):
        shutil.copyfile(EXPORT / name, spaced / name)
    with launch(tmp_path, "absolute", "-Offline", model_dir=spaced) as client:
        assert_genuine_inference(client)
