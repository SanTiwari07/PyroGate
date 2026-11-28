# PyroGate

PyroGate is a local educational prototype for deterministic routing of potential battery hazards at recycling intake.

- Read [PROTOTYPE_STATUS.md](planning/PROTOTYPE_STATUS.md) first. Use the source hierarchy in [planning/README.md](planning/README.md), then read the relevant ADRs and technical contracts for the subsystem being changed.
- `backend/` contains FastAPI, detector boundary, policy, SQLite, and pytest. `frontend/` contains the React console, SVG twin, and browser tests. `wokwi/PyroGate/` is the canonical ESP32 standalone circuit and sketch.
- ADR-002 controls decision precedence. Invalid, unavailable, blurred, and empty inputs cannot open recycling. Quarantine, hold, and recycle map to 0°, 90°, and 180°. The twin follows API decisions and closes on disconnect. Firmware requires a valid command and object presence for recycling. Release and explicit reset clear the E-stop latch.
- Keep test fixtures, live uploads, Wokwi, and physical telemetry visibly distinct. Use inert demonstration objects. Follow ADR-007 before adding model or dataset artifacts.
- From the repository root, start the API with `.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000` and Vite with `npm.cmd --prefix frontend run dev`.
- Run backend tests with `Push-Location backend; ..\.venv\Scripts\python.exe -m pytest -q; Pop-Location`. Run `npm.cmd --prefix frontend run build` and `npm.cmd --prefix frontend run test:e2e -- --workers=1`. See the [Wokwi README](wokwi/PyroGate/README.md) for the build and simulator.
- Work one milestone at a time. Reuse the existing checkout, preserve local changes and planning history, and keep reads and tests focused. Record verified results in the checkpoint. Commit verified changes locally with short natural messages. Push only with authorization.
