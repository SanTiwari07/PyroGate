import logging
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, File, Form, Header, Query, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from starlette.exceptions import HTTPException

from .services.detector import Detector, ModelUnavailable, UnavailableDetector
from .services.device import DEVICE_ID, DeviceBroker, device_routes
from .services.image_quality import MAX_BYTES, decode
from .services.onnx_detector import ModelLoadError, OnnxBatteryDetector
from .services.ledger import Ledger
from .services.safety_gate import Decision, Detection, Outcome, Source, evaluate, hold
from .services.scenarios import SCENARIOS, ScenarioName
from .services.virtual_lab import VirtualInput, VirtualLab
from .services.yolox import DEFERRED_CLASSES, MVP_CLASSES

POLICY_VERSION = "fsm-v1.0"
DETECTIONS = TypeAdapter(list[Detection])
log = logging.getLogger(__name__)


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: ScenarioName


class DeviceScenarioRequest(ScenarioRequest):
    device_id: str


class SortingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["automatic", "connected", "virtual"] = "automatic"
    virtual_boot: Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")] | None = None
    separate_simulation: bool = False


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, "detail": None}}, status)


class RequestLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        limits = {
            "/api/v1/inspect": MAX_BYTES + 65536, "/api/v1/scenarios": 4096,
            "/api/v1/device/command": 1024, "/api/v1/device/telemetry": 1024,
        }
        limit = limits.get(scope["path"]) if scope["type"] == "http" and scope["method"] == "POST" else None
        if limit is None and scope["type"] == "http" and scope["method"] == "POST" and scope["path"].startswith("/api/v1/"):
            limit = 4096
        if not limit:
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > limit:
                await error(413, "PAYLOAD_TOO_LARGE", "The request exceeds the upload limit.")(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body"):
                break

        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body)}

        await self.app(scope, replay, send)


def create_app(db_path: Path | None = None, detector: Detector | None = None) -> FastAPI:
    default_path = Path(__file__).resolve().parents[1] / "data" / "pyrogate.sqlite3"
    ledger = Ledger(Path(db_path or os.getenv("PYROGATE_DB_PATH") or default_path).resolve())
    detector = detector if detector is not None else UnavailableDetector()
    broker = DeviceBroker(ledger.acknowledge_execution)
    virtual = VirtualLab(ledger.append_virtual_event)
    dispatch_lock = Lock()
    model_status_reason = "No local model directory is configured."

    @asynccontextmanager
    async def lifespan(_app):
        nonlocal detector, model_status_reason
        ledger.initialize()
        model_dir = os.getenv("PYROGATE_MODEL_DIR")
        if isinstance(detector, UnavailableDetector) and model_dir:
            try:
                detector = OnnxBatteryDetector(
                    Path(model_dir), require_frozen=os.getenv("PYROGATE_FROZEN_MODEL") == "1"
                )
            except ModelLoadError as exc:
                model_status_reason = str(exc)
                log.exception("Experimental ONNX model could not be loaded")
            except Exception:
                model_status_reason = "The local model failed to initialize. See the API error log."
                log.exception("Experimental ONNX model could not be loaded")
        yield

    app = FastAPI(title="PyroGate", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(APIError)
    async def api_error(_request, exc):
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, _exc):
        return error(422, "INVALID_INPUT", "Check the fields and values in the request.")

    @app.exception_handler(HTTPException)
    async def http_error(_request, exc):
        return error(exc.status_code, "HTTP_ERROR", str(exc.detail))

    @app.exception_handler(sqlite3.Error)
    async def persistence_error(_request, exc):
        log.error("Inspection ledger operation failed", exc_info=exc)
        return error(503, "LEDGER_UNAVAILABLE", "The inspection ledger is unavailable.")

    @app.exception_handler(Exception)
    async def unexpected_error(_request, exc):
        log.error("Unexpected API error", exc_info=exc)
        return error(500, "INTERNAL_ERROR", "The request could not be completed. Keep the chute on hold.")

    app.add_middleware(RequestLimit)
    app.include_router(device_routes(broker))

    def probe(require_model: bool) -> JSONResponse:
        db_ready = ledger.ready()
        onnx_ready = detector.version is not None
        ready = db_ready and (onnx_ready or not require_model)
        return JSONResponse({
            "status": "ok" if db_ready and onnx_ready else "degraded",
            "onnx_ready": onnx_ready, "db_ready": db_ready, "model_version": detector.version,
            "model_status_reason": None if onnx_ready else model_status_reason,
            "model_mode": getattr(detector, "mode", None),
            "live_recycle_authorized": False,
            "supported_classes": getattr(detector, "supported_classes", ()),
            "mvp_classes": MVP_CLASSES,
            "deferred_classes": DEFERRED_CLASSES,
            "policy_version": POLICY_VERSION, "timestamp_utc": timestamp(),
        }, 200 if ready else 503)

    @app.get("/healthz")
    def health():
        return probe(require_model=True)

    @app.get("/livez")
    def liveness():
        return probe(require_model=False)

    def record(start, source: Source, blur, thermal, simulated, detections, outcome, scenario=None,
               inference_ms=None, command_seq=None, hardware=None):
        top = outcome.detection
        return ledger.append({
            "event_id": str(uuid4()), "created_at_utc": timestamp(),
            "source_mode": source, "scenario": scenario,
            "model_version": detector.version if scenario is None else None,
            "model_mode": getattr(detector, "mode", None) if scenario is None else None,
            "inference_ms": inference_ms,
            "policy_version": POLICY_VERSION,
            "decision": outcome.decision, "safety_state": outcome.decision,
            "servo_deg": outcome.servo_deg, "cmd": outcome.cmd, "reason": outcome.reason,
            "top_class": top.label if top else None, "top_conf": top.conf if top else None,
            "blur_var": blur, "thermal_delta_c": thermal, "is_simulated_thermal": simulated,
            "latency_ms": round((perf_counter() - start) * 1000, 2),
            "detections": [d.model_dump(mode="json", exclude_none=True) for d in detections],
            "command_seq": command_seq,
            **(hardware or {}),
        })

    def fixture(scenario: ScenarioName, connected=False, lab_boot=None):
        start = perf_counter()
        blur, values = SCENARIOS[scenario]
        detections = [Detection(label=label, conf=conf) for label, conf in values]
        outcome = evaluate(detections, blur)

        def record_fixture(seq=None, hardware=None):
            return record(start, "SAMPLE_PRESET", blur, 0.0, False, detections,
                          outcome, scenario, command_seq=seq, hardware=hardware)

        if connected:
            with dispatch_lock:
                require_wokwi_mode()
                return broker.enqueue(outcome, record_fixture)
        if lab_boot:
            return virtual.dispatch(lab_boot, outcome, record_fixture, source="SAMPLE_PRESET")
        return record_fixture()

    def require_wokwi_mode():
        if virtual.active():
            raise HTTPException(409, "Close the Virtual Hardware Lab before dispatching to Connected Wokwi.")

    @app.post("/api/v1/virtual/session")
    def open_virtual():
        with dispatch_lock:
            broker.park()
            return virtual.start()

    @app.delete("/api/v1/virtual/session/{boot_id}")
    def close_virtual(boot_id: str):
        with dispatch_lock:
            virtual.close(boot_id)
            return {"closed": True}

    @app.post("/api/v1/virtual/session/{boot_id}/control")
    def control_virtual(boot_id: str, request: VirtualInput):
        with dispatch_lock:
            if request.action == "connect":
                broker.park()
            return virtual.control(boot_id, request)

    @app.post("/api/v1/virtual/session/{boot_id}/scenarios")
    def run_virtual_scenario(boot_id: str, request: ScenarioRequest):
        return fixture(request.scenario, lab_boot=boot_id)

    @app.post("/api/v1/scenarios")
    def run_scenario(request: ScenarioRequest):
        return fixture(request.scenario)

    @app.post("/api/v1/device/command")
    def run_connected_scenario(
        request: DeviceScenarioRequest,
        token: Annotated[str | None, Header(alias="X-Operator-Token", max_length=128)] = None,
    ):
        broker.authorize(token, operator=True)
        if request.device_id != DEVICE_ID:
            raise APIError(422, "INVALID_DEVICE", "Use the configured Wokwi device identifier.")
        return fixture(request.scenario, connected=True)

    @app.post("/api/v1/inspect")
    def inspect(
        image: Annotated[UploadFile, File()],
        source_mode: Annotated[Source, Form()] = "LIVE_AI_UPLOAD",
        stream_mode: Annotated[bool, Form()] = False,
        session_id: Annotated[str | None, Form(max_length=64)] = None,
        thermal_delta_c: Annotated[float, Form(ge=-20, le=200, allow_inf_nan=False)] = 0.0,
        is_simulated_thermal: Annotated[bool, Form()] = False,
        device_id: Annotated[str, Form(pattern=r"^[a-zA-Z0-9_-]{1,64}$")] = "wokwi-esp32-01",
        send_to_wokwi: Annotated[bool, Form()] = False,
        virtual_session: Annotated[str | None, Form(pattern=r"^[0-9a-f]{32}$")] = None,
        token: Annotated[str | None, Header(alias="X-Operator-Token", max_length=128)] = None,
    ):
        start = perf_counter()
        if source_mode == "SAMPLE_PRESET":
            raise APIError(422, "USE_SCENARIO_ENDPOINT", "Run test fixtures through /api/v1/scenarios.")
        if stream_mode and not session_id:
            raise APIError(422, "SESSION_REQUIRED", "A session ID is required for stream mode.")
        if stream_mode or source_mode == "LIVE_AI_WEBCAM":
            raise APIError(422, "STREAM_UNSUPPORTED", "Camera and stream inspection are deferred.")
        if thermal_delta_c != 0 and not is_simulated_thermal:
            raise APIError(422, "THERMAL_SOURCE_REQUIRED", "Label nonzero thermal input as simulated.")
        upload_session = None
        virtual_started = None
        if send_to_wokwi and virtual_session:
            raise APIError(422, "MULTIPLE_CONTROLLERS", "Select one controller for this inspection.")
        if send_to_wokwi:
            broker.authorize(token, operator=True)
            if device_id != DEVICE_ID:
                raise APIError(422, "INVALID_DEVICE", "Use the configured Wokwi device identifier.")
            with dispatch_lock:
                require_wokwi_mode()
                upload_session = broker.begin_upload()
        if virtual_session:
            virtual_started = virtual.begin_upload(virtual_session)
        if (send_to_wokwi or virtual_session) and (thermal_delta_c or is_simulated_thermal):
            raise APIError(422, "THERMAL_DISPATCH_UNSUPPORTED", "Use actual image observations for controller dispatch.")
        raw = image.file.read(MAX_BYTES + 1)
        if not raw:
            raise APIError(400, "EMPTY_FILE", "Select a non-empty image.")
        if len(raw) > MAX_BYTES:
            raise APIError(413, "PAYLOAD_TOO_LARGE", "The image exceeds 5 MiB.")
        try:
            rgb, blur = decode(raw)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            raise APIError(422, "INVALID_IMAGE_FORMAT", "Use a valid single JPEG, PNG, or WebP up to 4096 px per edge.") from exc

        detections = []
        inference_ms = None
        preliminary = evaluate([], blur, thermal_delta_c)
        if preliminary.reason != "NO_OBJECT_DETECTED":
            outcome = preliminary
        elif detector.version is None:
            outcome = hold("MODEL_NOT_READY")
        else:
            try:
                inference_start = perf_counter()
                raw_detections = detector.detect(rgb)
                inference_ms = round((perf_counter() - inference_start) * 1000, 2)
                if not isinstance(raw_detections, list):
                    raise ValueError("Detector must return a list")
                # Revalidate field values even when an adapter returns Detection instances.
                validated = [d.model_dump() if isinstance(d, Detection) else d for d in raw_detections]
                detections = DETECTIONS.validate_python(validated, strict=True)
                supported = getattr(detector, "supported_classes", None)
                if supported is not None and any(d.label not in supported for d in detections):
                    raise ValueError("Detector reported a class outside its metadata")
                outcome = evaluate(detections, blur, thermal_delta_c)
                if getattr(detector, "mode", None) in {"experimental_battery", "seven_class"} and (
                    outcome.decision == "ALLOW_RECYCLE" or outcome.reason == "SUBTHRESHOLD_RECYCLE"
                ):
                    outcome = hold("EXPERIMENTAL_HOLD", outcome.detection)
            except ModelUnavailable:
                outcome = hold("MODEL_NOT_READY")
            except Exception:
                log.exception("Detector returned invalid data or failed")
                detections = []
                inference_ms = None
                outcome = hold("DETECTOR_FAILURE")
        def record_upload(seq=None, hardware=None):
            return record(start, source_mode, blur, thermal_delta_c, is_simulated_thermal, detections, outcome,
                          inference_ms=inference_ms, command_seq=seq, hardware=hardware)

        if upload_session is not None or virtual_session:
            if outcome.cmd == "Q" and (
                inference_ms is None or getattr(detector, "mode", None) not in {"seven_class", "experimental_battery"}
            ):
                raise APIError(409, "LIVE_MODEL_REQUIRED", "Use a compatible ONNX detector for live controller routing.")
            if virtual_session:
                return virtual.dispatch(virtual_session, outcome, record_upload, source="LIVE_AI_UPLOAD", started=virtual_started)
            with dispatch_lock:
                require_wokwi_mode()
                return broker.enqueue(outcome, record_upload, source="LIVE_AI_UPLOAD", upload=upload_session)
        return record_upload()

    @app.get("/api/v1/events")
    def events(limit: Annotated[int, Query(ge=1, le=100)] = 20,
               offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
               decision: Decision | None = None, include_executions: bool = False):
        return ledger.recent(limit, offset, decision, include_executions=include_executions)

    def saved_inspection(event_id):
        event = ledger.inspection(event_id)
        if event is None:
            raise HTTPException(404, "Inspection not found.")
        return event

    @app.get("/api/v1/events/{event_id}")
    def inspection_detail(event_id: UUID):
        key = str(event_id)
        event = saved_inspection(key)
        return {"inspection": event, "executions": ledger.executions(key)}

    @app.post("/api/v1/events/{event_id}/sorting")
    def execute_sorting(
        event_id: UUID, selection: SortingRequest,
        token: Annotated[str | None, Header(alias="X-Operator-Token", max_length=128)] = None,
    ):
        key = str(event_id)
        with dispatch_lock:
            event = saved_inspection(key)
            executions = ledger.executions(key)
            if event.get("command_id"):
                raise HTTPException(409, "This inspection already has a controller command.")
            if selection.separate_simulation:
                if selection.mode != "virtual" or not executions or executions[0]["hardware_mode"] != "WOKWI_SIMULATION":
                    raise HTTPException(409, "A separate simulation requires a previous connected execution.")
                connected = executions[0]
                if len(executions) > 1:
                    return executions
                eligible_at = datetime.fromisoformat(connected["expires_at_utc"]) + timedelta(seconds=2.5)
                if connected["receipt"] or datetime.now(timezone.utc) < eligible_at:
                    raise HTTPException(409, "Wait for the unconfirmed command to expire and the controller dwell to end.")
            elif executions:
                return executions

            source = event["source_mode"]
            if source != "SAMPLE_PRESET" and (
                source != "LIVE_AI_UPLOAD" or event["cmd"] == "R" or event.get("thermal_delta_c")
                or event.get("is_simulated_thermal") or event["cmd"] == "Q" and (
                    event.get("inference_ms") is None or event.get("model_mode") not in {"seven_class", "experimental_battery"}
                )
            ):
                raise HTTPException(409, "This inspection is outside the supported controller profile.")
            outcome = Outcome(event["decision"], event["cmd"], event["servo_deg"], event["reason"])

            def record_execution(seq, hardware):
                receipt = hardware.pop("receipt", None)
                execution = {**hardware, "event_id": key, "command_seq": seq, "target_servo_deg": outcome.servo_deg,
                             "created_at_utc": timestamp()}
                ledger.append_execution(execution, receipt)
                return execution

            status = broker.status()
            telemetry = status["telemetry"]
            command = status["command"]
            ready = (status["connection"] == "connected" and telemetry and not telemetry.estop_active
                     and telemetry.watchdog_ok and telemetry.distance_cm is not None
                     and (outcome.cmd != "R" or telemetry.distance_cm < 15)
                     and (not command or command["delivery"] == "expired"))
            connected = selection.mode == "connected" or (
                selection.mode == "automatic" and token and ready and not virtual.active()
            )
            if connected:
                broker.authorize(token, operator=True)
                require_wokwi_mode()
                session = broker.begin_upload()
                broker.enqueue(outcome, record_execution, source=source, upload=session, guided=True)
            else:
                boot = selection.virtual_boot
                if not boot:
                    broker.park()
                    if selection.separate_simulation and ledger.executions(key)[0]["receipt"]:
                        raise HTTPException(409, "The connected controller has acknowledged this inspection.")
                    boot = virtual.start()["boot_id"]
                    virtual.control(boot, VirtualInput(action="distance", distance_cm=10.0))
                virtual.dispatch(boot, outcome, record_execution, source=source, guided=True)
            return ledger.executions(key)

    @app.get("/api/v1/metrics")
    def metrics():
        return ledger.metrics()

    @app.get("/api/v1/export/csv", response_class=Response)
    def export_csv(limit: Annotated[int, Query(ge=1, le=1000)] = 1000):
        return Response(ledger.recent_csv(limit), media_type="text/csv", headers={
            "Content-Disposition": 'attachment; filename="pyrogate_audit.csv"',
            "Cache-Control": "no-store",
        })

    return app


app = create_app()
