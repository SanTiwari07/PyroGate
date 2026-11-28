# PyroGate

**Team** — Sanskar Tiwari, Kanishka Salgude, and Shambhavi Patil.

PyroGate is an educational recycling-intake prototype for the Arbiter Hacks V1 Rethinking Waste track. Lithium-ion cells and battery-containing products can be damaged during recycling and ignite. PyroGate tests a workflow that holds or diverts an incoming object before it reaches ordinary recycling.

The guided application takes visitors through an image upload or diagnostic fixture, analysis, a deterministic decision, sorting and a final report. FastAPI stores the inspection in SQLite and dispatches only after an explicit sorting action. The local Virtual Hardware Lab runs a backend-owned controller. Connected Wokwi runs the actual ESP32 firmware in simulation.

[Launch Interactive Wokwi Simulation](https://wokwi.com/projects/481904698586963969) · Open the shared project and press **Start the simulation**. The ESP32 circuit runs independently of the dashboard.

## Current project status

**Focused MVP demonstration.** Cylindrical lithium-ion cells and pouch batteries are quarantine targets. Metal cans are recycling candidates. The local demonstration uses the frozen experimental seven-class YOLOX-Nano graph when an authorized copy is available. PET bottles, paper/cardboard, vape devices and powerbanks are deferred from MVP qualification. Vape and powerbank detections remain visible and can trigger quarantine. The focused dataset and fresh independent benchmark are incomplete, so the release is a source-only prerelease. [Download the prerelease](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.4.0-focused-demo.1) · [Architecture decision](planning/DECISION_LOG.md#adr-019--focused-three-class-demonstration-and-qualification) · [Qualification results](ml/INDEPENDENT_EVALUATION.md#focused-mvp-qualification-follow-up--2026-11-28)

The repository history is consolidated on `main`, while each milestone remains tracked against its acceptance criteria:

- **V0.1 — Published functional prototype (`v0.1.0`):** Complete and verified with labeled fixtures, FastAPI safety gate, SQLite ledger, browser Digital Twin, one-command startup (`.\start.ps1`), and standalone Wokwi ESP32 simulation.
- **V0.2 — Experimental seven-class AI.** Local YOLOX-nano training and ONNX inference support the seven canonical labels. Minority hazard accuracy, PET material provenance and distribution rights remain release gates. The historical battery-only E2 experiment stays available as a separate local profile. [Experiments](ml/EXPERIMENT_RESULTS.md) · [Provenance](ml/SEVEN_CLASS_DATA_READINESS.md)
- **V0.3 — Connected Wokwi.** Verified real ONNX upload decisions at 0° and 90° with matching ESP32 acknowledgement and SQLite event IDs. Fixtures cover 180° recycling, E-stop, watchdog and recovery. A connected ESP32 reboot held at 90°, rejected the retired boot and acknowledged a fresh fixture. [Connected evidence](wokwi/PyroGate/evidence/connected-verification.md)
- **Virtual Hardware Lab.** Run the local controller with adjustable ultrasonic distance, a servo schematic, I/O status, simulated acknowledgements, E-stop, watchdog and recovery. The source-only preview uses the local backend and SQLite after setup. [Preview release](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.1.1-virtual-lab)
- **V0.5 — Guided UI prerelease.** Start on the landing page, inspect an image or preset, view the deterministic decision, and see the controller response in the report. [Source-only prerelease](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.5.0-ui.1) · [Acceptance evidence](wokwi/PyroGate/evidence/v05-guided-verification.md)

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

Open the [PyroGate application](http://127.0.0.1:5173) or [FastAPI docs](http://127.0.0.1:8000/docs). Vite proxies API requests to port 8000. For a production-bundle smoke test, run `npm.cmd --prefix frontend run build` then `npm.cmd --prefix frontend run preview`. Optional database and Vite settings are in [the environment example](.env.example).

## Experimental ONNX detectors

`.\start.ps1` and `.\start.ps1 -Offline` automatically load the frozen local seven-class export when installed. The launcher checks `-ModelDir`, then `PYROGATE_MODEL_DIR`, then `.tools\seven-class-run2-best-onnx`, then `.tools\models\pyrogate-seven-e3-7445578a`. Place the authorized frozen `model.onnx` and matching `metadata.json` together in one of the automatic locations. An explicit or existing selection that fails validation stays unavailable so you can correct that selection. Relative paths are resolved from the repository root. Use `-FixtureOnly` for an intentional diagnostic-only session.

The launcher reports model readiness after a CPU inference self-check. The analysis page shows the model version, boxes, labels, confidence and measured inference time. Technology → Models shows the focused classes, active output roster and historical results. Both experimental model profiles can quarantine or hold. Diagnostic fixtures exercise all three routes. Unsupported hazards can produce high-confidence can predictions. [Training and export instructions](ml/README.md)

## Judge demonstration

Follow the [guided judge walkthrough](planning/DEMO.md#v05-guided-demonstration). Start from the landing page and choose an image upload or a labeled scenario. Use **History** to reopen the report or download up to 1,000 recent inspections as CSV.

## Run an inspection

1. Select **Get Started**, then choose **Upload an image** or **Run a test scenario**. Uploads accept JPEG, PNG or WebP up to 5 MiB and 4096 px per edge. The browser keeps the most recent uploaded preview. SQLite stores the inspection result and controller evidence.
2. Review the analysis and the safety decision. The Clean PET bottle scenario permits 180° recycling. Lithium-ion cell and Ambiguous power bank exercise different 0° quarantine rules. Blurry frame demonstrates 90° hold.
3. Select **View sorting process**, then **Run sorting process**. Automatic mode prefers authenticated, ready Wokwi when an operator token is present. Otherwise it uses the local Virtual Hardware Lab. You can select either controller explicitly.
4. Open the report to see the actual command result. Refreshing or revisiting results makes no sorting requests. A connected command that expires without a receipt remains unconfirmed. A separate local simulation requires a second explicit action after the connected dwell window.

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

With the authorized frozen export and the local cylindrical diagnostic image installed, run `.\.venv\Scripts\python.exe -m pytest -q backend/tests/launcher_integration.py` from the repository root to verify automatic discovery, overrides, genuine inference and SQLite restart.

The [Wokwi guide](wokwi/PyroGate/README.md) covers eight manual scenarios, local firmware compilation, and optional CLI testing. The [prototype checkpoint](planning/PROTOTYPE_STATUS.md) records the application and simulator test results.

## Prototype limits

Without an available ONNX model, sharp uploads hold at 90° and record `MODEL_NOT_READY`. The experimental models remain restricted to quarantine and hold. Virtual Lab telemetry comes from the local behavioral controller. Connected Wokwi telemetry reports simulated ESP32 firmware output. The inspection ledger chains events with SHA-256 and has no external anchor. The project is an educational demonstration for inert objects.

See the [prototype checkpoint](planning/PROTOTYPE_STATUS.md), [API contract](planning/API_SPECIFICATION.md), [safety policy](planning/SAFETY_AND_SECURITY.md), and [architecture decisions](planning/DECISION_LOG.md).
