# PyroGate

**Team** — Sanskar Tiwari, Kanishka Salgude, and Shambhavi Patil.

PyroGate is an educational recycling-intake prototype for the Arbiter Hacks V1 Rethinking Waste track. Lithium-ion cells and battery-containing products can be damaged during recycling and ignite. PyroGate tests a workflow that holds or diverts an incoming object before it reaches ordinary recycling.

The operator console supports labeled test scenarios and image uploads. FastAPI validates the input, applies the deterministic safety gate, and commits the decision to a local SQLite audit ledger. The SVG chute animates the backend command. A second, standalone Wokwi ESP32 simulation demonstrates the embedded sensor and actuator controls.

[Launch Interactive Wokwi Simulation](https://wokwi.com/projects/481904698586963969) · Open the shared project and press **Start the simulation**. The ESP32 circuit runs independently of the dashboard.

## Current project status

The repository history is consolidated on `main`, while each milestone remains tracked against its acceptance criteria:

- **V0.1 — Published functional prototype (`v0.1.0`):** Complete and verified with labeled fixtures, FastAPI safety gate, SQLite ledger, browser Digital Twin, one-command startup (`.\start.ps1`), and standalone Wokwi ESP32 simulation.
- **V0.2 — Experimental AI pipeline (incomplete):** Includes YOLOX-nano training/export scripts, ONNX inference integration, the frozen experimental two-class E2 model (`pyrogate-battery-alpha-e8-bf988d7f`), and the seven-class COCO importer. Dataset acquisition, seven-class training, and independent model validation remain incomplete. E2 measured 89.24% localization recall on the historical RecyBat24 test (50.67% cylindrical class recall), 0% localization across 42 independent CERBEA terminal-view cylinders, and 20/20 false quarantines on RealWaste negative packaging controls; it failed the prerelease gate.
- **V0.3 — Connected hardware implementation (live Wokwi routes verified; AI integration pending):** Includes the authenticated fixture command broker, device-only HTTPS ingress, opt-in connected ESP32 transport, and **Connected Wokwi** dashboard panel. Live Wokwi gateway communication (`wss://netwi.wokwi.com/?u=anonymous&p=481904698586963969`) is now verified end-to-end across 180° recycle, 0° quarantine, 90° hold, virtual E-stop latch/rejection, Serial `X` recovery, and relay disconnect/reconnect recovery. Integration with real seven-class AI inference remains pending before tagging `v0.3.0`. See [the connected run evidence](wokwi/PyroGate/evidence/connected-verification.md) and [the Wokwi guide](wokwi/PyroGate/README.md#connected-wokwi-development).

Releases `v0.2.0` and `v0.3.0` will not be tagged until their respective acceptance criteria genuinely pass.

| Path | Contents |
| --- | --- |
| `backend/` | FastAPI, OpenCV quality check, detector interface, deterministic policy, SQLite ledger, and pytest |
| `frontend/` | React 19, TypeScript, Vite, Tailwind CSS, SVG twin, and Playwright tests |
| `wokwi/PyroGate/` | Arduino ESP32 C++ firmware, Wokwi circuit, standalone scenario, and browser evidence |
| `ml/` | Dataset preparation, experimental training, evaluation, and ONNX export |
| `planning/` | Engineering contracts, backlog, and verification checkpoint |

[Desktop console](docs/screenshots/console-desktop.png) · [Mobile console](docs/screenshots/console-mobile.png)

## Run locally on Windows

Use Python 3.12, Node.js 22 or newer, npm, and PowerShell. From the repository root, run:

```powershell
.\start.ps1
```

The launcher creates or reuses `.venv`, installs dependencies, and starts FastAPI and Vite. Press Ctrl+C to stop both servers. Startup logs are in `.tools/startup/`. Wokwi launches independently using the simulation guide below.

If a port is occupied, the launcher reports the owner when available. Start another instance on free ports with `.\start.ps1 -BackendPort 8180 -FrontendPort 5183`. Set `$env:PYROGATE_DB_PATH` to a separate database path for independent test runs.

Open the [operator console](http://127.0.0.1:5173) or [FastAPI docs](http://127.0.0.1:8000/docs). Vite proxies API requests to port 8000. For a production-bundle smoke test, run `npm.cmd --prefix frontend run build` then `npm.cmd --prefix frontend run preview`. Optional database and Vite settings are in [the environment example](.env.example).

## Experimental battery detector

Set `$env:PYROGATE_MODEL_DIR` to the absolute path of a verified export directory containing `model.onnx` and `metadata.json`, then run `.\start.ps1`. The console reports the model version, classes, bounding boxes, confidence, and measured inference time. Battery-only upload decisions can quarantine or hold. Test scenarios continue to demonstrate all three routes separately. [Training and export instructions](ml/README.md)

## Run an inspection

1. Choose **Test scenarios** and run **Clean PET bottle**. The gate allows recycling at 180°.
2. Run **Lithium-ion cell** or **Ambiguous power bank**. Both route to 0° quarantine under separate rules.
3. Run **Blurry frame**. The gate holds at 90°. The audit ledger shows each source, decision, and reason.
4. Upload a JPEG, PNG, or WebP up to 5 MiB. A readable frame undergoes a blur check. A sharp upload with the unavailable detector holds at 90° and records `MODEL_NOT_READY`. Upload bytes are discarded after inspection.
5. Stop the API to observe the console close the simulated flap. Restart the API to recover access to existing records. A new inspection is required to actuate again.

The test endpoint is `POST /api/v1/scenarios` with a named fixture such as `{"scenario":"mixed"}`. Uploads use `POST /api/v1/inspect` and the multipart `image` field. Metrics and paginated history come from `GET /api/v1/metrics` and `GET /api/v1/events`. `/livez` reports API and ledger availability. `/healthz` follows the model-readiness contract and returns 503 until a detector is ready.

## Test and simulate

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q
Pop-Location
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e -- --workers=1
```

The browser suite uses installed Microsoft Edge and both local servers. It writes test inspection events. Set `$env:PYROGATE_DB_PATH` to a separate SQLite path before launching the API for tests if your local ledger contains other work.

The [Wokwi guide](wokwi/PyroGate/README.md) covers eight manual scenarios, local firmware compilation, and optional CLI testing. The [prototype checkpoint](planning/PROTOTYPE_STATUS.md) records the application and simulator test results.

## Prototype limits

V0.1 demonstrates sorting decisions through labeled fixtures (`v0.1.0`). When no verified ONNX model is loaded, sharp image uploads hold at 90° and record `MODEL_NOT_READY`. When the experimental two-class E2 model is loaded, it may quarantine or hold only and cannot authorize recycling; it remains gated due to 0% CERBEA external terminal localization and 20/20 RealWaste packaging false-positive quarantine. Connected Wokwi mode has verified live ESP32-to-backend communication, 180°/0°/90° fixture actuation, E-stop latch/reset, and disconnect recovery over a temporary HTTPS tunnel, while real AI-to-Wokwi command routing remains pending. The local audit ledger chains events with SHA-256 and has no external anchor. This prototype supports inert demonstrations and requires separate verification before any physical or production safety use.

See the [prototype checkpoint](planning/PROTOTYPE_STATUS.md), [API contract](planning/API_SPECIFICATION.md), [safety policy](planning/SAFETY_AND_SECURITY.md), and [architecture decisions](planning/DECISION_LOG.md).
