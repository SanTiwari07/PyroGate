# PyroGate V0.1

PyroGate is an educational recycling-intake prototype for the Arbiter Hacks V1 Rethinking Waste track. Lithium-ion cells and battery-containing products can be damaged during recycling and ignite. PyroGate tests a workflow that holds or diverts an incoming object before it reaches ordinary recycling.

The operator console supports labeled test scenarios and image uploads. FastAPI validates the input, applies the deterministic safety gate, and commits the decision to a local SQLite audit ledger. The SVG chute animates the backend command. A second, standalone Wokwi ESP32 simulation demonstrates the embedded sensor and actuator controls.

| Path | Contents |
| --- | --- |
| `backend/` | FastAPI, OpenCV quality check, detector interface, deterministic policy, SQLite ledger, and pytest |
| `frontend/` | React 19, TypeScript, Vite, Tailwind CSS, SVG twin, and Playwright tests |
| `wokwi/PyroGate/` | Arduino ESP32 C++ firmware, Wokwi circuit, standalone scenario, and browser evidence |
| `ml/` | Detector integration notes |
| `planning/` | Engineering contracts, backlog, and verification checkpoint |

[Desktop console](docs/screenshots/console-desktop.png) · [Mobile console](docs/screenshots/console-mobile.png)

## Run locally on Windows

Use Python 3.12, Node.js 22 or newer, npm, and PowerShell. Install once from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
```

Start the API in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Start the frontend in another:

```powershell
npm.cmd --prefix frontend run dev
```

Open the [operator console](http://127.0.0.1:5173) or [FastAPI docs](http://127.0.0.1:8000/docs). Vite proxies API requests to port 8000. For a production-bundle smoke test, run `npm.cmd --prefix frontend run build` then `npm.cmd --prefix frontend run preview`. Optional database and Vite settings are in [the environment example](.env.example).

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

Install the documented Arduino CLI core and libraries, then run `pwsh -NoProfile -File .\wokwi\PyroGate\build.ps1`. Open the Wokwi ESP32 editor, paste the circuit, and run the compiled ELF using the editor's upload command. The [Wokwi guide](wokwi/PyroGate/README.md) covers the full procedure, eight manual scenarios, and optional CLI testing.

## Prototype limits

V0.1 uses fixtures to verify policy behavior and supports an unavailable detector on the upload path. Real model inference, streaming votes, review and export APIs, and Wokwi synchronization remain later work. The local audit ledger chains events with SHA-256 and has no external anchor. This prototype supports inert demonstrations and requires separate verification before any physical or production safety use.

See the [prototype checkpoint](planning/PROTOTYPE_STATUS.md), [API contract](planning/API_SPECIFICATION.md), [safety policy](planning/SAFETY_AND_SECURITY.md), and [architecture decisions](planning/DECISION_LOG.md).
