# Technology Stack Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


Every selected technology is justified against free-tier deployment limits, CPU-only inference, team skill fit, and open-source licensing.

---

## Current implementation

The installed frontend uses React 19, TypeScript, Vite, Tailwind and Lucide. The backend uses FastAPI, OpenCV, ONNX Runtime and SQLite. Firmware uses Arduino ESP32 C++. The comparisons below retain proposed dependencies and hosting alternatives; adoption recommendations are not an inventory of installed packages.

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Frontend Stack

| Technology | Version Target | Purpose | Reason for Selection | Alternatives Considered | Pros / Cons | Cost & License | Final Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **React** | `^19.0.0` | Component UI framework | Matches team skill profile; rich ecosystem; strict TypeScript support. | Vue 3, Svelte | Pro: Fast UI iteration. Con: Slightly heavier bundle than Svelte. | Free, `MIT` | **ADOPT** |
| **TypeScript** | `^5.6.0` | Static type safety | Prevents API/DTO mismatches across inspection & telemetry payloads. | Plain JS | Pro: Catches contract bugs early. Con: Minor setup overhead. | Free, `Apache-2.0` | **ADOPT** |
| **Vite** | `^6.0.0` | Build tool & dev server | Instant HMR and lean production static bundle for Vercel. | Next.js | Pro: Zero SSR server overhead. Con: Client-side SPA only (acceptable here). | Free, `MIT` | **ADOPT** |
| **Tailwind CSS** | `^3.4.0` (or `^4.0.0`) | Utility styling | Rapid implementation of Wise-inspired sage/lime/ink tokens and `24px` pill geometry without CSS bloat. | MUI, Chakra | Pro: Full visual control. Con: Verbose class lists. | Free, `MIT` | **ADOPT** |
| **Inter + Manrope + JetBrains Mono** | Self-hosted / Google Fonts | Display (`900`), UI (`400`/`600`), Monospace telemetry | Open-source geometric substitute for proprietary `Wise Sans` (`Inter 900`/`Manrope 800`), paired with `Inter` + `JetBrains Mono` (`tabular-nums`). | Proprietary `Wise Sans` (rejected — unlicensed) | Pro: Zero font licensing risk; crisp numeric alignment. Con: Minor font asset weight (~120 KB woff2). | Free, `OFL-1.1` | **ADOPT** |
| **Recharts** | `^2.13.0` | Risk & telemetry charts | Team familiarity; clean responsive SVG charts. | Chart.js, ECharts | Pro: React-native declarative API. Con: Slower at 10k+ points (keep window <= 100 pts). | Free, `MIT` | **ADOPT** |
| **Lucide React** | `^0.460.0` | Industrial UI icons | Crisp SVG icons for status badges and alerts (replaces emojis). | Heroicons | Pro: Tree-shakeable. Con: None. | Free, `ISC` | **ADOPT** |

---

## 2. Backend & AI Runtime Stack

| Technology | Version Target | Purpose | Reason for Selection | Alternatives Considered | Pros / Cons | Cost & License | Final Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Python** | `3.12` (or `3.11`) | Backend & ML runtime | Unified language for FastAPI, OpenCV, ONNX Runtime, and training scripts. | Node.js Express + Python microservice | Pro: Eliminates 2-process IPC latency vs. `EcoLoop` Express+Python split. Con: Single-process GIL (mitigated via threadpool for ONNX). | Free, `PSF` | **ADOPT** |
| **FastAPI + Uvicorn** | `FastAPI >=0.115`, `Uvicorn >=0.32` | Async REST API server | Native Pydantic v2 validation, OpenAPI docs, fast multipart upload, `/healthz`. | Flask, Express 5 | Pro: Auto-validation + clean async/threadpool. Con: Requires `python-multipart`. | Free, `MIT` | **ADOPT** |
| **ONNX Runtime** | `onnxruntime >=1.19` | CPU inference engine | Fast quantized/FP32 CPU execution without bundling heavy PyTorch (~2 GB) in Docker. | PyTorch runtime, TF Lite | Pro: Small container (<450 MB), <=150 ms CPU target. Con: Export step needed after training. | Free, `MIT` | **ADOPT** |
| **OpenCV Headless** | `opencv-python-headless >=4.10` | Laplacian blur check & image resize/letterbox | Fast deterministic image quality gate (`cv2.Laplacian`) without X11 GUI libs. | Pillow + SciPy | Pro: Industry standard, lightweight headless wheel. Con: Minor image decode caveats (validate bytes). | Free, `Apache-2.0` | **ADOPT** |
| **Detector Architecture (`YOLOv8n` vs `YOLOX-nano`)** | `ultralytics >=8.3` OR `YOLOX/LibreYOLO` | 7-class object detection training & ONNX export | `YOLOv8n` has best community tooling & fast convergence; **HOWEVER `ultralytics` is `AGPL-3.0`** (viral network copyleft, including ONNX exports per `SRC-015`). `YOLOX-nano` / `RT-DETR` are `Apache-2.0`. | EfficientNetB0 (`MINC` texture model — rejected, no bboxes) | Pro (`YOLOv8n`): Fastest 22-day training. Con: Repo must be `AGPL-3.0` OR switch to `YOLOX-nano` for `MIT` repo (`ADR-007`). | Free; `AGPL-3.0` (`YOLOv8n`) vs `Apache-2.0` (`YOLOX`) | **ADOPT WITH LICENSE ALIGNMENT (`ADR-007`)** |
| **SQLite (`sqlite3`)** | Built-in (`WAL` mode) | Audit ledger, review labels, telemetry persistence | Zero external DB cost, embedded in container, ACID transactions, easy local dev. | PostgreSQL, Firebase Firestore | Pro: Zero latency & zero credentials. Con: Ephemeral on stateless free-tier hosts unless disk volume attached (`DEPLOYMENT.md`). | Public Domain | **ADOPT** |
| **pytest + httpx** | `pytest >=8.3`, `httpx >=0.27` | Automated backend & API test suite | Fast unit + FastAPI `TestClient` integration tests. | unittest | Pro: Concise fixtures & CI integration. Con: None. | Free, `MIT` | **ADOPT** |

---

## 3. Embedded Firmware & Wokwi Simulation Stack

| Technology | Version Target | Purpose | Reason for Selection | Alternatives Considered | Pros / Cons | Cost & License | Final Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ESP32 DevKitC v4** (`board-esp32-devkit-c-v4`) | Arduino-ESP32 core `>=2.0.14` / `3.x` | Primary MCU for Wokwi & optional physical rig | Built-in `Wokwi-GUEST` Wi-Fi enables live HTTPS sync with deployed backend remotely; dual-core 240 MHz (`ADR-004`). | Arduino Uno (`ATmega328P`) | Pro: Remote Wi-Fi sync + ample GPIOs + I2C OLED. Con: 3.3V logic requires divider on physical HC-SR04 ECHO. | \$0 Wokwi / ~\$6–\$12 HW, `LGPL-2.1` | **ADOPT PRIMARY** (keep Uno pinout appendix) |
| **Wokwi Simulator & `wokwi-cli`** | Web + `wokwi-cli` latest | Interactive public simulation & CI scenario testing | Runs real compiled ESP32 firmware in browser; supports YAML scenarios (`--scenario`). | TinkerCAD Circuits | Pro: Native ESP32 Wi-Fi (`Wokwi-GUEST`), CLI automation, SSD1306/HC-SR04/Servo parts. Con: 50 free CI min/30d (`SRC-018`). | Free Community Tier | **ADOPT (MANDATORY)** |
| **ESP32Servo, ArduinoJson, Adafruit SSD1306** | Latest stable in `libraries.txt` | Servo PWM, JSON serial/HTTP parsing, OLED status | Standard Wokwi-supported libraries (`ADR-005`). | Raw LEDC PWM + string parsing | Pro: Clean, reliable abstractions. Con: Small flash footprint increase (trivial on 4 MB ESP32). | `LGPL` / `MIT` / `BSD` | **ADOPT** |
| **PlatformIO / Arduino CLI** | `arduino-cli` or `PlatformIO` | Reproducible firmware compilation (`firmware.bin` + `.elf`) | Needed by `wokwi-cli` and CI builds. | Arduino IDE GUI only | Pro: Scriptable builds. Con: Initial toolchain download (~500 MB). | `Apache-2.0` / `GPL-3.0` | **ADOPT** |

---

## 4. Infrastructure & Deployment Stack

| Technology | Purpose | Alternatives | Cost & Constraint Notes | Recommendation |
| :--- | :--- | :--- | :--- | :--- |
| **Docker** | Reproducible backend containerization | Bare-metal `venv` | Required for Deployxa / Render / HF Spaces 1-click container deployment. | **ADOPT** |
| **Vercel** | Frontend SPA hosting | Netlify, Cloudflare Pages | Free hobby tier, instant GitHub previews, global HTTPS CDN. | **ADOPT** |
| **Render / HF Spaces / Deployxa** | Backend container hosting | Railway, Fly.io | Must watch free-tier cold starts (Render 15-min sleep) and RAM (512 MB on Render free vs. 16 GB CPU on HF Spaces free Docker!). | **ADOPT (HF Spaces or Deployxa primary; Render fallback)** |
