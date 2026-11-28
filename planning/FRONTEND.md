# Frontend Engineering Specification — PyroGate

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

## 3. Component Hierarchy

```text
App
├── TopStatusBar (HealthzBadge, ModeDisclosurePills, NavTabs)
├── InspectionWorkspace
│   ├── InputSourceSelector (Presets | Upload | Webcam | SimThermalToggle[P3])
│   ├── DetectionCanvasOverlay (Image/Video + BBox Canvas + BlurMeter)
│   ├── SafetyGateBanner (Decision, ServoDeg, PolicyReason, TemporalVoteStatus)
│   └── ChuteDigitalTwinSVG (Interactive 0/90/180 Baffle, Bin Zones, Virtual LEDs)
├── MetricsRow (ScannedCount, HazardsInterdicted, PurityPct, P95Latency, AvoidedRiskRange)
├── HardwareSimulationPanel
│   ├── SourceDisclosureHeader (LIVE AI / WOKWI / DIGITAL TWIN / PHYSICAL / MANUAL)
│   ├── WokwiLaunchCard ("Open Interactive Hardware Simulation" + Test Guide)
│   ├── DeviceTelemetryGrid (Distance, Servo, State, LEDs, LastCmd, Watchdog, EStop)
│   ├── ManualTestCommandBar (Queue Q / R / H / E-Stop / Reset — labeled MANUAL TEST INPUT)
│   └── WebSerialBridgeCard (Optional P1 Chromium USB Connect/Disconnect)
├── AuditLedgerSection (RiskTimelineChart [Recharts], PaginatedEventTable, CSVExportButton)
└── QuarantineReviewQueue (P2: FilteredFrames, ConfirmHazard/MarkSafeButtons, JSONLExportButton)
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

```text
frontend/
├── public/samples/           # Inert test images for 1-click judge evaluation
├── src/
│   ├── api/client.ts         # Typed fetch wrappers for API-001..API-010
│   ├── components/
│   │   ├── TopStatusBar.tsx
│   │   ├── InspectionStage.tsx
│   │   ├── DetectionCanvas.tsx
│   │   ├── ChuteDigitalTwin.tsx
│   │   ├── HardwareSimulationPanel.tsx
│   │   ├── MetricsCards.tsx
│   │   ├── RiskChart.tsx
│   │   ├── AuditLedgerTable.tsx
│   │   └── QuarantineQueue.tsx
│   ├── hooks/
│   │   ├── useWebcamCapture.ts
│   │   ├── useWebSerial.ts
│   │   └── useDeviceTelemetry.ts
│   ├── types/contracts.ts    # Strict TypeScript mirrors of API schemas
│   ├── App.tsx
│   └── main.tsx
├── index.html
├── package.json
└── vite.config.ts
```

---

## 9. Frontend Testing Requirements

- Component unit tests (`Vitest` + React Testing Library) verifying:
  - Mode disclosure badges render accurately (`LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `MANUAL TEST INPUT`).
  - Digital Twin updates SVG rotation attribute for `0°`, `90°`, `180°`.
  - Web Serial disconnect error triggers fallback state cleanly without crashing.
  - Non-Chromium mock (`navigator.serial === undefined`) degrades gracefully.
