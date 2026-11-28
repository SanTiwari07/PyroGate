# PyroGate V0.1 checkpoint

**Date** 2026-11-28 · **Branch** `codex/pyrogate-v0.1` · **Milestone** Local intake workflow and standalone ESP32 demonstrated.

## Implemented and verified

- FastAPI with multipart validation, OpenCV blur check, detector interface, labeled fixtures, deterministic decisions, and fail-closed model behavior.
- SQLite WAL event ledger with SHA-256 links, source-aware history, and recorded counts. A clean, hazard, and blur run persisted through termination and restart of the Uvicorn process. All three event IDs and counts matched after restart.
- React/Vite console with image preview, scenario controls, history, metrics, and an SVG chute using actual API responses. A lost connection clears the prior route and holds at 90°. Verified in Edge at desktop and 375 px widths. [Desktop evidence](../docs/screenshots/console-desktop.png) · [Mobile evidence](../docs/screenshots/console-mobile.png)
- ESP32 circuit and policy in `wokwi/PyroGate/`. Arduino CLI 1.6.0 with ESP32 cores 3.3.0 and 3.3.12 compiled successfully. The 3.3.12 ELF also passed a browser rerun of boot, detection, recycle, watchdog, and quarantine. The simulator exercised eight standalone scenarios. Wokwi CLI 0.29.1 lint passed with an informational note for the DevKitC v4 part. [Wokwi evidence](../wokwi/PyroGate/evidence/browser-verification.md)
- 31 backend tests passed. Four Playwright tests passed. TypeScript and Vite production build passed. The native C++ policy test passed with warnings treated as errors, including the exact watchdog boundary and millisecond counter rollover.

## Run and resume

Run from the repository root after the [README setup](../README.md). Use separate terminals for the servers.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
npm.cmd --prefix frontend run dev
```

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q
Pop-Location
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e -- --workers=1
pwsh -NoProfile -File .\wokwi\PyroGate\build.ps1
```

Open the Wokwi ESP32 template, paste `diagram.json`, then use **F1 → Upload Firmware and Start Simulation…** with `build/sketch.ino.elf`. The [Wokwi guide](../wokwi/PyroGate/README.md) lists the Arduino CLI dependencies, manual inputs, and CLI scenario.

Architecture and paths are recorded in [ADR-010](DECISION_LOG.md#adr-010-local-v01-contracts-and-standalone-esp32). Use `git log -5 --oneline` for the verified milestone commits. Latest implementation commit `888ddbf` covers firmware and Wokwi. The API, integrated console, and mobile history commits are `4c6c3d2`, `2b84784`, and `ba9b80a`.

## Open and deferred

- No blocking browser or API defect identified in the executed suite. The Python test runner emitted a Starlette/AnyIO alias deprecation warning. ESP32 core/library compilation emitted third-party warnings.
- Automated Wokwi scenario execution requires `WOKWI_CLI_TOKEN`. Audible buzzer output was not independently measured. Public hosting and ESP32/dashboard synchronization are deferred.
- Repository/model licensing selection, AI inference and measured recall, live camera and temporal voting, review/export, and cloud deployment remain open.
- The public Devpost rules resolved the Theme Track rubric weights. Wokwi-only eligibility, account registration, and sponsor conditions still require confirmation. [Official Devpost rules](https://arbiter-hacks-v1.devpost.com/rules)

**Next milestone** Resolve ADR-007 and integrate a licensed seven-class ONNX detector with held-out hazard recall and latency measurements.
