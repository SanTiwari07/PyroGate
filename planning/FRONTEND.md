# Frontend Engineering Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Current implementation

The current application uses `frontend/src/main.tsx` with landing, get-started, upload/scenario, analysis, decision, sorting, report, history and technology routes. Styling in `journey.css` uses warm paper `#f7f5ef`, graphite `#1b211e` and rust `#a4371f`. The component tree and sage/lime design below describe an earlier proposal, not the current interface.

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Framework & Build Configuration

- **Framework:** React 19 + TypeScript + Vite (`frontend/`), styled with Tailwind CSS using the **Scandinavian Industrial Editorial** design tokens (`#e8ebe6` sage canvas, `#ffffff` 24px cards, `#9fe870` lime primary CTAs, `#0e0f0c` warm olive-black ink, `#2ead4b` / `#ffd11a` / `#d03238` semantic safety palette) and open-source Google/self-hosted fonts (`Inter` 400/600/900 + `Manrope` 800 + `JetBrains Mono` 500/600).
- **Environment Variable:** `VITE_API_BASE_URL` (defaults to empty relative path when served via unified proxy, or explicit HTTPS Render/HF/Deployxa backend URL on Vercel). Zero `localhost` fallbacks in production builds.
- **Public Simulation Link:** `VITE_WOKWI_PROJECT_URL` pointing to the verified public Wokwi ESP32 project.

---

## 2. Page Hierarchy & Routing Structure

Single-page operational console with clean URL-hash or client-side tab routing (zero login gate):

- `/` — **Command Center** (Optical Inspection + Safety Gate + SVG Digital Twin + KPI Cards)
- `/simulation` (or Tab: **Hardware Simulation**) — Dedicated Wokwi ESP32 Simulation & Web Serial Hardware Console
- `/ledger` (or Tab: **Audit Ledger**) — Paginated SHA-256 Inspection History, Risk Chart & CSV Export
- `/review` (or Tab: **Quarantine Queue**, P2) — Operator Labeling & AdaptionLabs YOLO/JSONL Export

---

## 3. Component Hierarchy (Historical Proposal)

```mermaid
flowchart TD
    App[App] --> TopStatusBar[TopStatusBar: HealthzBadge, ModeDisclosurePills, NavTabs]
    App --> Workspace[InspectionWorkspace]
    App --> MetricsRow[MetricsRow: ScannedCount, HazardsInterdicted, PurityPct, P95Latency]
    App --> HardwarePanel[HardwareSimulationPanel]
    App --> Ledger[AuditLedgerSection: RiskTimelineChart, PaginatedEventTable, CSVExport]
    App --> Review[QuarantineReviewQueue: P2 Labeling and JSONL Export]

    Workspace --> InputSel[InputSourceSelector: Presets, Upload, Webcam]
    Workspace --> BBox[DetectionCanvasOverlay: Image, BBox Canvas, BlurMeter]
    Workspace --> Banner[SafetyGateBanner: Decision, ServoDeg, PolicyReason]
    Workspace --> Twin[ChuteDigitalTwinSVG: 0 / 90 / 180 deg Baffle]

    HardwarePanel --> Disclosure[SourceDisclosureHeader]
    HardwarePanel --> WokwiCard[WokwiLaunchCard]
    HardwarePanel --> Telemetry[DeviceTelemetryGrid]
    HardwarePanel --> ManualBar[ManualTestCommandBar]
    HardwarePanel --> SerialCard[WebSerialBridgeCard]
```

---

## 4. State Management

- **Server State:** Lightweight custom hooks (`useHealthz`, `useMetrics`, `useEvents`, `useDeviceTelemetry`) with `AbortController` cleanup and explicit polling intervals (`1500 ms` for device telemetry when Hardware Simulation tab is active; `10000 ms` for `/healthz`).
- **Local UI State (`React Context` or `useReducer`):**
  - `activeHardwareMode`: `'DIGITAL_TWIN' | 'WOKWI_SIMULATION' | 'PHYSICAL_HARDWARE'`
  - `latestInspection`: last `/api/v1/inspect` response
  - `temporalBuffer`: last 3 live webcam frame decisions for client-side live status display (authoritative 3-frame vote lives on backend session/stateless window or explicit sequence; see `BACKEND.md`)
  - `serialConnection`: `{ connected: boolean, portName?: string, error?: string }`

---

## 5. API Integration & Camera / Upload Flows

### 5.1 Image Upload & Sample Presets
- Validates file size `<= 5 MB` and extension/MIME (`jpg`, `png`, `webp`) client-side before `POST /api/v1/inspect` (`FormData` with `image`, `source_mode`, optional `thermal_delta_c`, `is_simulated_thermal`).
- Bundled static sample assets (`frontend/public/samples/`) allow 1-click testing of clean bottle, 18650 battery, blurred frame, and uncertain frame—fetched as `Blob` and submitted to the **real** `/api/v1/inspect` backend (never mocked!).

### 5.2 Live Webcam Integration
- Uses `navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480, facingMode: 'environment' } })`.
- Captures JPEG frame (`quality = 0.85`) onto hidden `<canvas>` every `500 ms` (max 2 FPS client-side throttle while awaiting previous request completion—preventing request pileups!).
- Handles `NotAllowedError` / `NotFoundError` gracefully with fallback prompt to Upload or Sample Presets.

---

## 6. Web Serial Integration (Optional P1)

- Feature-detected via `'serial' in navigator`.
- Connects at `115200` baud; reads newline-delimited JSON events (`DROP_DETECTED`) and writes single-byte commands (`Q\n`, `R\n`, `H\n`).
- All `reader.read()` / `writer.write()` calls wrapped in `try/catch`; on `NetworkError` / USB unplug, immediately sets `serialConnection.connected = false`, raises non-blocking toast, and falls back to `DIGITAL_TWIN`.

---

## 7. Digital Twin & Wokwi Dashboard Integration

- **Digital Twin SVG:** Driven purely by `latestInspection.servo_deg` (or live Wokwi telemetry `servo_deg` when polling Wokwi mode, clearly labeled!).
- **Wokwi Integration:** Displays public link `"Open Interactive Hardware Simulation"` (`target="_blank" rel="noopener noreferrer"`). Does **not** rely on `<iframe>` embedding unless verified during implementation (`DEPLOYMENT.md`).
- **Strict Label Separation:** Never mixes `DIGITAL TWIN` target angle with `WOKWI SIMULATION` reported telemetry or `PHYSICAL HARDWARE` sensor values in the same unlabelled field.

---

## 8. Browser Compatibility, Performance & Directory Structure

- **Browser Support:** Chrome/Edge 110+ (all features); Firefox/Safari (all features except Web Serial, which displays `"Web Serial requires Chromium; Digital Twin & Wokwi Simulation active"`).
- **Performance:** Lazy-load `Recharts` panel or keep telemetry series capped at last 50 inspections; revoke `URL.createObjectURL` blobs after render to prevent memory leaks.

### Current implemented directory structure (`frontend/`)

- `frontend/src/main.tsx` — Application shell, routing and guided inspection coordinator.
- `frontend/src/Landing.tsx` — Landing hero, problem framing and interactive sorting gate preview.
- `frontend/src/Intake.tsx` — Inspection method selector, image upload with client validation and diagnostic scenario selection.
- `frontend/src/InspectionPages.tsx` — Analysis, safety decision and saved report views.
- `frontend/src/Sorting.tsx` — Sorting execution stage connecting inspections to Virtual Hardware Lab or Connected Wokwi.
- `frontend/src/VirtualHardwareLab.tsx` — Local behavioral controller UI, ultrasonic slider, E-stop, latch reset and virtual serial log.
- `frontend/src/ConnectedWokwi.tsx` — Connected ESP32 telemetry panel and operator token controls.
- `frontend/src/DigitalTwin.tsx` — Interactive SVG chute twin (`0°`, `90°`, `180°`).
- `frontend/src/History.tsx` — Paginated inspection ledger table and CSV export.
- `frontend/src/Technology.tsx` — Model performance, hardware lab, system architecture and local startup views.
- `frontend/src/api.ts`, `frontend/src/inspection.ts`, `frontend/src/navigation.tsx`, `frontend/src/previewStore.ts` — API client, label helpers, navigation and browser preview storage.
- `frontend/tests/` — Playwright E2E specs (`battery.spec.ts`, `console.spec.ts`, `device.spec.ts`, `virtual.spec.ts`).

### Historical proposed layout (superseded)

- `frontend/public/samples/` — Proposed static sample assets.
- `frontend/src/api/client.ts` — Proposed API wrapper module.
- `frontend/src/components/` — Proposed single-page `TopStatusBar`, `InspectionStage`, `DetectionCanvas`, `ChuteDigitalTwin`, `HardwareSimulationPanel`, `MetricsCards`, `RiskChart`, `AuditLedgerTable`, `QuarantineQueue`.
- `frontend/src/hooks/` — Proposed `useWebcamCapture`, `useWebSerial`, `useDeviceTelemetry`.
- `frontend/src/types/contracts.ts` — Proposed TypeScript API contract mirrors.

---

## 9. Frontend Testing Requirements

- Component unit tests (`Vitest` + React Testing Library) verifying:
  - Mode disclosure badges render accurately (`LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `MANUAL TEST INPUT`).
  - Digital Twin updates SVG rotation attribute for `0°`, `90°`, `180°`.
  - Web Serial disconnect error triggers fallback state cleanly without crashing.
  - Non-Chromium mock (`navigator.serial === undefined`) degrades gracefully.
