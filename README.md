# PyroGate

**Team** — Sanskar Tiwari, Kanishka Salgude, and Shambhavi Patil.

PyroGate is an educational recycling-intake prototype for the Arbiter Hacks V1 Rethinking Waste track. Lithium-ion cells and battery-containing products can be damaged during recycling and ignite. PyroGate tests a workflow that holds or diverts an incoming object before it reaches ordinary recycling.

The operator console supports labeled test scenarios and image uploads. FastAPI validates the input, applies the deterministic safety gate, and commits the decision to a local SQLite audit ledger. The Digital Twin displays the backend decision. The Virtual Hardware Lab runs a local behavioral controller. Wokwi runs the ESP32 firmware in a separate simulator.

[Launch Interactive Wokwi Simulation](https://wokwi.com/projects/481904698586963969) · Open the shared project and press **Start the simulation**. The ESP32 circuit runs independently of the dashboard.

## Current project status

**Focused MVP demonstration.** Cylindrical lithium-ion cells and pouch batteries are quarantine targets. Metal cans are recycling candidates. The local demonstration uses the frozen experimental seven-class YOLOX-Nano graph when an authorized copy is available. PET bottles, paper/cardboard, vape devices and powerbanks are deferred from MVP qualification. Vape and powerbank detections remain visible and can trigger quarantine. The focused dataset and fresh independent benchmark are incomplete, so the release is a source-only prerelease. [Download the prerelease](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.4.0-focused-demo.1) · [Architecture decision](planning/DECISION_LOG.md#adr-019--focused-three-class-demonstration-and-qualification) · [Qualification results](ml/INDEPENDENT_EVALUATION.md#focused-mvp-qualification-follow-up--2026-11-28)

The repository history is consolidated on `main`, while each milestone remains tracked against its acceptance criteria:

- **V0.1 — Published functional prototype (`v0.1.0`):** Complete and verified with labeled fixtures, FastAPI safety gate, SQLite ledger, browser Digital Twin, one-command startup (`.\start.ps1`), and standalone Wokwi ESP32 simulation.
- **V0.2 — Experimental seven-class AI.** Local YOLOX-nano training and ONNX inference support the seven canonical labels. Minority hazard accuracy, PET material provenance and distribution rights remain release gates. The historical battery-only E2 experiment stays available as a separate local profile. [Experiments](ml/EXPERIMENT_RESULTS.md) · [Provenance](ml/SEVEN_CLASS_DATA_READINESS.md)
- **V0.3 — Connected Wokwi.** Verified real ONNX upload decisions at 0° and 90° with matching ESP32 acknowledgement and SQLite event IDs. Fixtures cover 180° recycling, E-stop, watchdog and recovery. A connected ESP32 reboot held at 90°, rejected the retired boot and acknowledged a fresh fixture. [Connected evidence](wokwi/PyroGate/evidence/connected-verification.md)
- **Virtual Hardware Lab.** Run the local controller with adjustable ultrasonic distance, a servo schematic, I/O status, simulated acknowledgements, E-stop, watchdog and recovery. The source-only preview uses the local backend and SQLite after setup. [Preview release](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.1.1-virtual-lab)
- **V0.4 — Demo preview.** Use offline startup after setup, review experimental model results in the console and export recent audit records. The pretrained detector benchmark runs separately from the application. [Judge walkthrough](planning/DEMO.md#current-judge-walkthrough) · [Benchmark](ml/PRETRAINED_BENCHMARK.md)

Releases `v0.2.0` and `v0.3.0` will not be tagged until their respective acceptance criteria genuinely pass.

| Path | Contents |
| --- | --- |
| `backend/` | FastAPI, OpenCV quality check, detector interface, deterministic policy, SQLite ledger, and pytest |
| `frontend/` | React 19, TypeScript, Vite, Tailwind CSS, SVG twin, and Playwright tests |
| `wokwi/PyroGate/` | Arduino ESP32 C++ firmware, Wokwi circuit, standalone scenario, and browser evidence |
| `ml/` | Dataset preparation, experimental training, evaluation, and ONNX export |
| `planning/` | Engineering contracts, backlog, and verification checkpoint |

[Desktop console](docs/screenshots/console-desktop.png) · [Mobile console](docs/screenshots/console-mobile.png) · [Virtual Lab desktop](docs/screenshots/virtual-lab-desktop.png) · [Virtual Lab mobile](docs/screenshots/virtual-lab-mobile.png)

## Run locally on Windows

Use Python 3.12, Node.js 22 or newer, npm, and PowerShell. From the repository root, run:

```powershell
.\start.ps1
```

The launcher creates or reuses `.venv`, installs dependencies, and starts FastAPI and Vite. Press Ctrl+C to stop both servers. Startup logs are in `.tools/startup/`. Wokwi launches independently using the simulation guide below.

After the initial setup, run `.\start.ps1 -Offline` to start the same local services with the installed dependencies and no package downloads. A local ONNX export is optional.

If a port is occupied, the launcher reports the owner when available. Start another instance on free ports with `.\start.ps1 -BackendPort 8180 -FrontendPort 5183`. Set `$env:PYROGATE_DB_PATH` to a separate database path for independent test runs.

Open the [operator console](http://127.0.0.1:5173) or [FastAPI docs](http://127.0.0.1:8000/docs). Vite proxies API requests to port 8000. For a production-bundle smoke test, run `npm.cmd --prefix frontend run build` then `npm.cmd --prefix frontend run preview`. Optional database and Vite settings are in [the environment example](.env.example).

## Experimental ONNX detectors

Set `$env:PYROGATE_MODEL_DIR` to the absolute path of a compatible local export directory containing `model.onnx` and `metadata.json`, then run `.\start.ps1`. The upload panel reports the focused classes, active model output classes, experimental outputs, version, detections, boxes, confidence and measured inference time. Both experimental model profiles can quarantine or hold. Diagnostic fixtures exercise all three routes. Unsupported hazards can produce high-confidence can predictions. [Training and export instructions](ml/README.md)

## Judge demonstration

Start with the [offline-first judge walkthrough](planning/DEMO.md#current-judge-walkthrough). With an authorized local ONNX export, upload a rights-cleared photo and show the actual boxes, confidence, inference time and safety decision. With a missing model, use the named test fixtures for the three routes. In either case the Virtual Hardware Lab runs on loopback, including E-stop, watchdog and acknowledgements. Use **Export CSV** in the event log to download up to 1,000 recent inspection records.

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

Without an available ONNX model, sharp uploads hold at 90° and record `MODEL_NOT_READY`. The experimental models remain restricted to quarantine and hold. Virtual Lab telemetry comes from the local behavioral controller. Connected Wokwi telemetry reports simulated ESP32 firmware output. The inspection ledger chains events with SHA-256 and has no external anchor. The project is an educational demonstration for inert objects.

See the [prototype checkpoint](planning/PROTOTYPE_STATUS.md), [API contract](planning/API_SPECIFICATION.md), [safety policy](planning/SAFETY_AND_SECURITY.md), and [architecture decisions](planning/DECISION_LOG.md).
