![PyroGate: Intelligent Waste Inspection and Battery Hazard Detection](docs/brand/banner.svg)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![React 19](https://img.shields.io/badge/React-19-149ECA) ![ONNX Runtime](https://img.shields.io/badge/Inference-ONNX_Runtime-555555) ![ESP32 Wokwi](https://img.shields.io/badge/Controller-ESP32_Wokwi-2B6CB0) ![Experimental prototype](https://img.shields.io/badge/Status-experimental-a4371f)

[The problem](#before-the-compactor) | [Walkthrough](#walk-through-an-inspection) | [Architecture](#system-architecture) | [Results](#what-the-evidence-shows) | [Run locally](#run-locally-on-windows) | [Documentation](docs/README.md)

## Before the compactor

A discarded lithium-ion cell, pouch battery, vape or powerbank can look like an ordinary object in a dry recycling stream. Basic moisture or weight gates miss dry batteries, while crushing or puncturing a cell inside a collection truck or Material Recovery Facility compactor can trigger thermal runaway and facility fires. Industrial robotic sorters address this at high capital cost; smaller intake chutes need a simpler upstream guard.

An intake inspection creates an opportunity to separate a visible hazard before compaction, but a camera prediction alone cannot establish that an item is safe or directly drive mechanical actuators. PyroGate explores that boundary: inspect a photograph with local CPU inference, apply deterministic hazard-first routing rules, require explicit controller leases, and record what the controller actually acknowledged. It is a local educational prototype for inert demonstration objects, not a certified industrial safety system.

## What PyroGate does

The application guides an operator from an image or labeled test scenario to a saved inspection report. It combines real CPU inference, explicit safety decisions and a simulated sorting controller.

- Inspect JPEG, PNG and WebP images with an authorized local ONNX model; see boxes, class confidence and measured inference time.
- Apply image-quality checks and hazard-first policy across all detections.
- Run an explicit sorting action through the Virtual Hardware Lab or configured connected Wokwi firmware.
- Review immutable inspection results, controller receipts and source-aware history; export up to 1,000 records as CSV.
- Restart locally without package downloads after dependencies are installed.

**Live uploads can only quarantine or hold.** Recycling remains a labeled diagnostic-fixture capability. The focused demonstration covers cylindrical cells, pouch batteries and metal cans; the actual frozen detector still has seven outputs. No dedicated three-class model has been qualified.

## Walk through an inspection

These are fresh captures of the running application on 28 November 2026. The image inspection used `pyrogate-seven-e3-7445578a`; controller output came from the local Virtual Hardware Lab. These screens do not claim a physical connection or an independent accuracy benchmark.

![Current desktop landing page](docs/screenshots/current/landing.png)

*Start with the purpose of the inspection and the three gate positions.*

| Choose an input | Exercise a diagnostic scenario |
| --- | --- |
| ![Inspection method selection](docs/screenshots/current/selection.png) | ![Labeled diagnostic scenario selection](docs/screenshots/current/scenario.png) |
| Upload a photograph for genuine inference. | Fixtures test policy paths without pretending to be model predictions. |

![Image upload with local detector readiness and selected preview](docs/screenshots/current/upload.png)

*The upload screen confirms local detector readiness (`pyrogate-seven-e3-7445578a`) and previews the selected photograph before inspection.*

![Real ONNX analysis with battery bounding box and measured inference](docs/screenshots/current/analysis.png)

*The model found a cylindrical cell at 95.6% confidence in this known diagnostic photograph. The displayed 27.59 ms is this request's inference time, not an end-to-end latency guarantee.*

| Safety decision | Local sorting controller |
| --- | --- |
| ![Quarantine decision for the uploaded battery image](docs/screenshots/current/decision.png) | ![Virtual Hardware Lab sorting receipt](docs/screenshots/current/sorting.png) |
| The decision gives its reason and permitted angle. | Sorting requires an explicit action; simulated acknowledgement is labeled. |

| Inspection report | Inspection history |
| --- | --- |
| ![Saved inspection report](docs/screenshots/current/report.png) | ![Inspection ledger history](docs/screenshots/current/history.png) |
| Review detection, decision and controller evidence together. | Reopening a record does not issue another command. |

| Technology | Model performance | Hardware lab |
| --- | --- | --- |
| ![Technology overview](docs/screenshots/current/technology.png) | ![Experimental model performance page](docs/screenshots/current/models.png) | ![Hardware lab overview](docs/screenshots/current/hardware.png) |
| Explore architecture and controller behavior. | Read historical results alongside known weaknesses. | Inspect Virtual Hardware Lab and Connected Wokwi status. |

| Mobile landing | Mobile analysis | Mobile report |
| --- | --- | --- |
| ![Mobile landing](docs/screenshots/current/mobile-landing.png) | ![Mobile detection analysis](docs/screenshots/current/mobile-analysis.png) | ![Mobile inspection report](docs/screenshots/current/mobile-report.png) |

## System architecture

```mermaid
flowchart LR
  UI[React inspection console] --> API[FastAPI]
  API --> QC[Image quality and ONNX inference]
  QC --> FSM[Deterministic safety policy]
  FSM --> DB[(SQLite inspection ledger)]
  UI -->|Explicit sorting action| Broker[Command broker]
  DB --> Broker
  Broker --> Lab[Local Virtual Hardware Lab]
  Broker --> ESP[Authenticated Wokwi ESP32]
  Lab --> Receipt[Matched controller receipt]
  ESP --> Receipt
  Receipt --> DB
  DB --> UI
```

React 19, TypeScript and Vite implement the guided console and SVG twin. FastAPI owns image validation, OpenCV quality checks, ONNX Runtime CPU inference, policy and SQLite persistence. ESP32 firmware is Arduino C++; the canonical circuit lives in `wokwi/PyroGate/`.

### Inspection workflow

```mermaid
flowchart LR
  Input[Upload or labeled fixture] --> Analysis[Review analysis]
  Analysis --> Decision[Read safety decision]
  Decision --> Action[Explicit sorting request]
  Action --> Report[Report and controller receipt]
  Report --> History[History and CSV]
```

### AI inference

```mermaid
flowchart LR
  Image[Uploaded image] --> Validate[Validate size and decode]
  Validate --> Blur[Image quality gate]
  Blur --> Tensor[YOLOX input preparation]
  Tensor --> ONNX[Local ONNX Runtime CPU]
  ONNX --> Boxes[Decode and filter bounding boxes]
  Boxes --> Policy[Safety policy and capability restriction]
```

The launcher validates model metadata, checksum, class order and tensors and runs a CPU self-check. The frozen graph takes `[1,3,640,640]` and returns `[1,8400,12]`. Its labels are `li_ion_cell`, `pouch_battery`, `vape_device`, `powerbank`, `metal_can`, `pet_bottle` and `paper_cardboard`; metadata defines the actual ordered roster. A failed or missing model does not become a clean inspection. See the [detector guide](ml/README.md) and [model diagnostics](ml/MODEL_DIAGNOSTICS.md).

### Deterministic safety engine

Image quality and model availability are checked before a usable detection result reaches routing. ADR-002 defines priority across all detections; detection iteration order cannot allow a clean object to override a hazard. The live experimental capability further blocks recycling.

```mermaid
flowchart TD
  Start[Inspection] --> Valid{Usable input and detector?}
  Valid -->|No| Hold[Reject invalid payload or hold at 90 degrees]
  Valid -->|Yes| Hazard{Thermal guard or eligible hazard?}
  Hazard -->|Yes| Q[Quarantine at 0 degrees]
  Hazard -->|No| Uncertain{Uncertain detection?}
  Uncertain -->|Yes| Q
  Uncertain -->|No| Clean{Eligible clean diagnostic fixture?}
  Clean -->|Yes| R[Recycle at 180 degrees]
  Clean -->|No| Hold
```

This overview omits threshold detail; the [safety contract](planning/SAFETY_AND_SECURITY.md) and [ADR-002](planning/DECISION_LOG.md) define precedence, empty-input handling, thresholds and stream voting. Invalid, blurred, empty and unavailable inputs never open recycling.

### Hardware routing

```mermaid
flowchart LR
  Command[Valid leased command] --> Controller[Controller checks]
  Presence[Object presence] --> Controller
  Stop[E-stop and watchdog] --> Controller
  Controller --> Q[0 degrees: quarantine]
  Controller --> H[90 degrees: hold]
  Controller --> R[180 degrees: diagnostic recycle]
  Controller --> Ack[Boot and sequence matched receipt]
```

The twin follows API decisions and closes on disconnect. Firmware requires a valid command and object presence for recycling. Releasing the emergency stop and explicitly resetting clears its latch. A command without a matching receipt remains unconfirmed.

| Mode | What it demonstrates |
| --- | --- |
| Diagnostic fixtures | Named policy test cases; no claim of AI recognition |
| Virtual Hardware Lab | Backend-owned behavioral controller with simulated distance, servo, watchdog and E-stop |
| Connected Wokwi | Actual ESP32 firmware executing in a simulator with authenticated transport |
| Physical hardware | Proposed bench work; not established by browser or simulator evidence |

[Open the standalone Wokwi circuit](https://wokwi.com/projects/481904698586963969) and press Start. Standalone simulation does not automatically connect to the dashboard. Follow the [hardware guide](wokwi/PyroGate/README.md) for connected mode. This documentation capture used the local lab because connected credentials were not configured; [earlier connected evidence](wokwi/PyroGate/evidence/connected-verification.md) remains preserved.

## What the evidence shows

| Recorded experiment | Result | Interpretation |
| --- | --- | --- |
| Frozen seven-class internal holdout | 87.78% hazard localization recall; 22.80 ms CPU P95 | Historical internal evaluation, not independent qualification |
| Vape / powerbank recall | 15.79% / 20.00% | Major minority-hazard weaknesses |
| Focused diagnostic requests | 174 quarantines, 173 holds, zero recycle commands | Routing restriction held across 347 requests; not a recognition score |
| Earlier battery-only external cylindrical cohort | Zero localized batteries in 42 specimens | Domain-generalization failure retained in the record |

Read [evaluation methodology and results](ml/INDEPENDENT_EVALUATION.md), [experiment history](ml/EXPERIMENT_RESULTS.md) and [diagnostic evidence](ml/evidence/focused-baseline.json). The frozen graph's SHA-256 is `7445578a73c5abd83ebf86b677d5e6ccdc2e3dac5b3b666bd1e50447dba45729`.

## Limits and qualification

Visible hazards can be missed or mistaken for cans. Occlusion, unfamiliar objects and image quality constrain optical detection. The focused dataset lacks admitted can boxes, hard negatives, genuine mixed scenes and a fresh independent evaluation roster. Dataset provenance, physical specimen independence and model redistribution rights remain unresolved. Model weights and restricted raw datasets are not included.

SQLite records are hash-linked but have no external trust anchor. Simulated telemetry is not physical sensor evidence. Use inert objects for demonstrations; the prototype does not establish industrial fire protection, safe compaction or live recycling qualification.

## Repository map

| Path | Responsibility |
| --- | --- |
| `backend/` | API, inference boundary, safety rules, ledger and pytest |
| `frontend/` | Guided console, SVG twin and browser tests |
| `wokwi/PyroGate/` | Canonical circuit, firmware and simulator evidence |
| `ml/` | Research tools, dataset documentation and retained evaluation evidence |
| `docs/brand/` | Original editable branding |
| `docs/screenshots/current/` | Fresh application walkthrough |
| `docs/screenshots/archive/` | Historical screenshots, retained as dated evidence |
| `docs/archive/` | Original source proposal |
| `planning/` | ADRs, technical contracts, roadmap and historical compliance records |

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


## Configuration and troubleshooting

Use [.env.example](.env.example) for supported settings. `/livez` checks API and ledger availability; `/healthz` returns 503 when the detector is unavailable. Inspect `.tools/startup/` logs if the detector is missing. Confirm the authorized export contains matching `model.onnx` and `metadata.json`; never replace a failed selection with an unverified graph.

For occupied ports, pass `-BackendPort` and `-FrontendPort`. Offline mode requires prior dependency installation. Connected Wokwi additionally needs device/operator credentials and fresh authenticated telemetry; use the local lab when it is unavailable. Never commit tokens or local databases.

## Documentation and roadmap

The [documentation index](docs/README.md) links installation, architecture, API, data, hardware, tests and evidence. The [checkpoint](planning/PROTOTYPE_STATUS.md) distinguishes current verified behavior from planning targets.

Next qualification work is a properly licensed focused dataset, independent specimen reservations, a separately trained and evaluated model, genuine mixed-scene coverage and an inert physical bench. See the [roadmap](planning/ROADMAP.md) and [focused data profile](ml/FOCUSED_DATA_PROFILE.md). These are future requirements, not completed capabilities.

## Authors and licensing

Created by Sanskar Tiwari, Kanishka Salgude and Shambhavi Patil. Historical compliance and provenance records remain in `planning/`. No repository-wide license file is currently present; public source availability does not by itself grant an open-source license. Model and dataset redistribution require separate rights review under ADR-007. Upstream dependencies retain their own licenses.
