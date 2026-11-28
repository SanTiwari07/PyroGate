# Architecture Decision Records (DECISION_LOG) — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## ADR-020 · Guided inspection and durable controller receipts

- **Accepted** · 2026-11-28. Present detection, safety decision, sorting and report as separate steps. Save the inspection before enabling an explicit sorting action.
- Add read-only inspection detail and a sorting endpoint that retrieves the immutable event and sends its permitted command through the existing controller. Upload recycling and simulated thermal dispatch remain outside the guided profile.
- Prefer fresh authenticated Wokwi telemetry when the operator credential is configured and the controller is ready. The Virtual Hardware Lab owns the local simulation. A locally active lab must be ended before connected dispatch.
- Persist one execution per inspection and controller mode. Permit an explicitly requested separate virtual run after a connected lease and maximum dwell end if the original command remains unconfirmed. Match receipts by command identifier, controller boot and sequence. Refresh and history reads issue no commands.
- Store controller receipts separately from the existing hash-linked inspection payload. Preserve legacy inspection, transport, export and firmware behavior. [API contract](API_SPECIFICATION.md#9-guided-inspection)



All major architectural choices and resolutions of contradictions found in `PyroGate.pdf` are formally recorded here.

## ADR-019 · Focused three-class demonstration and qualification

**Date** 2026-11-28 · **Status** Accepted for MVP scope. Model qualification remains open.

Focus the hackathon MVP on `li_ion_cell`, `pouch_battery` and `metal_can`. The prior seven-class experiment showed weak vape and powerbank recall and unresolved recyclable provenance. Retain YOLOX-Nano for local inference. Grounding DINO and OWLv2 remain research benchmarks. The fastest measured hybrid operating point took 2,674.75 ms CPU P95 against a 150 ms budget. [Benchmark](../ml/PRETRAINED_BENCHMARK.md)

Keep the existing full seven-class graph as the experimental baseline under a restricted demonstration capability. Preserve the actual output class order and report all detections. `pet_bottle`, `paper_cardboard`, `vape_device` and `powerbank` are deferred from MVP qualification. Existing vape and powerbank detections continue to trigger ADR-002 when applicable. Uncertain detections may quarantine, and a can prediction or an empty result cannot authorize live recycling.

Quarantine supported battery detections meeting the safety threshold at 0° and hold unresolved uploads at 90° unless the uncertainty rule requires quarantine. Keep live uploads restricted to quarantine or hold while unsupported hazards can be missed or mistaken for cans. Explicit diagnostic fixtures retain their labeled 180° path. A dedicated three-class head requires its own training, validation, export parity and fresh independent evaluation. Use random initialization while the previous weight lineage remains unresolved.

Require at least 80% localization recall for each battery class and for both combined, at most 15% can false quarantine and at most 150 ms warmed CPU P95. Measure class precision, artifact size and routing on documented hard negatives, unsupported hazards and genuine mixed and occluded scenes before considering live recycling. Freeze physical specimen and capture-session evaluation reservations before fitting or selecting a successor. Weight distribution requires its own rights review under ADR-007. [Evaluation history](../ml/INDEPENDENT_EVALUATION.md)

## ADR-018 · Source-only demonstration preview

**Date** 2026-11-28 · **Status** Accepted for the V0.4 demonstration milestone.

Advance operator and demonstration reliability independently of the detector release gates. Install dependencies once, then support offline restart with the existing launcher. Use the Virtual Hardware Lab for the offline hardware demonstration and explicit diagnostic fixtures for recycling. Preserve the connected ESP32's transport and device policy.

Allow operators to download up to 1,000 recent inspection events as local audit CSV with the recorded source, decision, hardware context and stored hashes. Keep the SQLite event JSON as the authoritative ledger. Model distribution and V0.2/V0.3 stable qualification remain separate. Live experimental inference continues to quarantine or hold under ADR-015.

## ADR-017 · Offline Virtual Hardware Lab

**Date** 2026-11-28 · **Status** Accepted for the local demonstration.

Use a backend-owned controller with a distinct boot, device ID and telemetry source. Mirror the connected firmware's command lease, state mapping, sensor bounds, watchdog, E-stop and reset, and compare deterministic traces against the native C++ controller. Browser controls provide distance and simulated connectivity. Inspection decisions and simulated acknowledgements share the inspection hash chain. Store virtual controller transitions in a separate local table. Opening or reconnecting a virtual session parks the Wokwi command slot, and an outstanding delivered Wokwi lease must expire before the lab takes over.

## ADR-016 · Trusted connected image dispatch

**Date** 2026-11-28 · **Status** Accepted for experimental Wokwi verification.

Extend ADR-014 with opt-in operator-authenticated image dispatch. Resolve the command from a new inspection and immutable safety outcome within the current Wokwi boot. The uploader may request delivery but the backend assigns the command source and fields. The public relay keeps its device-only allowlist. Backend and firmware independently restrict experimental uploads to quarantine or hold. Standalone serial and diagnostic fixture routes retain their original contract.

## ADR-015 · Experimental seven-class model

**Date** 2026-11-28 · **Status** Accepted for local experimental use.

Support the canonical seven-class head and metadata profile. A checksum and compatible graph establish load readiness. Automated recycling stays gated pending representative hazard performance, PET material provenance, and authorized distribution. Live uploads using either experimental detector remain quarantine-or-hold only. ADR-002 thresholds and diagnostic fixture routes remain in force.

---

## ADR-014 · Connected Wokwi development profile

**Date** 2026-11-28 · **Status** Accepted for development. Live verification is blocked in the test environment.

Use outbound, certificate-verified HTTPS over `Wokwi-GUEST`, as selected in ADR-005. For local development, a temporary public HTTPS URL points to a loopback relay that exposes only device polling and telemetry. The operator dashboard, fixture submission, image uploads, ledger and status stay on loopback. A separate operator credential queues named fixtures through the same deterministic safety gate used by the console.

Use one opt-in connected firmware build and one preconfigured simulator identity. The broker assigns a 2-second lease and binds each command to the current device boot. Acknowledgements refer to the command ID and sequence. Restarts clear the in-memory slot. The controller owns GPIO and processing of E-stop, sensor, lease, and 2.5-second watchdog independently of the networking task.

This profile supersedes ADR-005's automatic mode switch after failed boot attempts. Link loss in the connected build leads to hold, with local E-stop and explicit reset still available. The separate standalone build retains the trusted Serial Monitor controls. HTTP polling provides the existing command and telemetry semantics without an MQTT broker. Browser Web Serial remains outside this pathway.

[API profile](API_SPECIFICATION.md#7-connected-wokwi-development-profile) · [Runbook](../wokwi/PyroGate/README.md#connected-wokwi-development)

---

## `ADR-001`: Authoritative Submission Deadline & Timezone Correction
- **Date:** 2026-11-28 | **Status:** `PROPOSED` (Pending Devpost Portal Timer Check `OQ-001`)
- **Context / Problem:** `PyroGate.pdf` (pp. 1, 3) states `"Dec 20, 2026 at 9:00 PM PST (23:59 UTC)"`. Mathematically, `9:00 PM PST (UTC-8)` is `05:00 UTC` on **Dec 21** (`10:30 AM IST`), whereas `23:59 UTC` on Dec 20 is `3:59 PM PST` (`05:29 AM IST` Dec 21) — a 5-hour discrepancy. Indexed Devpost search (`SRC-001`) reports `December 20, 2026, at 9:00 PM PST`.
- **Selected Approach:** Treat **Dec 20, 2026 at 9:00 PM PST (Dec 21 05:00 UTC / 10:30 AM IST)** as the primary external deadline, verify the live countdown in the Devpost portal on Day 1, and enforce a conservative **internal submission cutoff of Dec 19, 2026 at 23:59 IST**.
- **Consequences:** Eliminates timezone submission mistakes with ~34.5 hours of buffer.
- **Documents Affected:** `README.md`, `HACKATHON_CONDITIONS.md`, `HACKATHON_COMPLIANCE.md`, `ROADMAP.md`, `SUBMISSION_CHECKLIST.md`.

---

## `ADR-002`: Deterministic Safety Gate Precedence, Deadzone & Blur Response Resolution
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** `PyroGate.pdf` (pp. 11–12) contained three safety ambiguities: (1) linear loop iteration over `detections` could allow arbitrary order dependencies, (2) recyclables scoring in `[0.65, 0.70)` fell through an undocumented gap, (3) blur `< 80` was described as HTTP `422` in the API table but `RESCAN_HOLD (90°)` JSON in the code & test matrix, and (4) diagram showed 3-frame voting while code was stateless single-frame.
- **Alternatives Considered:** Keep single-loop PDF snippet; reject blur with HTTP 422.
- **Selected Approach:**
  1. Multi-pass priority evaluation across **all** detections: Thermal guard (`>= 18.0°C`) → Any `HAZARD_CLASSES >= 0.55` → Any detection in `[0.35, 0.65)` (`UNCERTAIN_FAIL_SAFE`) → Empty (`NO_OBJECT_DETECTED`) → `RECYCLABLE_CLASSES >= 0.70` (`ALLOW_RECYCLE`) → Explicit `RESCAN_HOLD` for `[0.65, 0.70)` (`SUBTHRESHOLD_RECYCLE`).
  2. Valid decoded images with `blur_var < 80.0` return HTTP `200` with `decision="RESCAN_HOLD"`, `servo_deg=90`, `reason="BLUR_QUALITY_FAIL"` and are logged in the ledger; HTTP `422` is reserved for corrupt/non-image payloads.
  3. Add explicit `TemporalVoteTracker` (`2/3` clean required for `stream_mode=true`, `1` hazard frame triggers immediate quarantine).
- **Documents Affected:** `SAFETY_AND_SECURITY.md`, `BACKEND.md`, `API_SPECIFICATION.md`, `AI_ML.md`, `TESTING.md`.

---

## `ADR-003`: Canonical 7-Class Object Taxonomy
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** `PyroGate.pdf` used `vape` in code (p.12), `vape_device` in dataset table (p.14), and title-case labels in diagrams (p.11).
- **Selected Approach:** Standardize on exact snake_case IDs everywhere: `li_ion_cell` (0), `pouch_battery` (1), `vape_device` (2), `powerbank` (3), `pet_bottle` (4), `metal_can` (5), `paper_cardboard` (6). Enforce startup assertion checking `models/metadata.json` against these 7 keys.
- **Documents Affected:** `AI_ML.md`, `DATASET.md`, `DATABASE.md`, `BACKEND.md`, `API_SPECIFICATION.md`.

---

## `ADR-004`: Microcontroller Selection — ESP32 DevKitC v4 Over Arduino Uno for Wokwi & Live Sync
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** `PyroGate.pdf` targeted Arduino Uno + Chrome Web Serial (`SmartDustBin` pins 6, 7, 9, 11, 12). However, Wokwi browser simulations run in WebAssembly and **cannot** bridge to browser Web Serial (`navigator.serial`), making Arduino Uno silent/isolated for remote judges unless they manually type serial commands. Additionally, Uno pins `6–11` conflict with ESP32 internal SPI flash!
- **Alternatives Considered:** Arduino Uno (serial-only Wokwi), ESP32 MQTT broker, ESP32 HTTPS polling.
- **Selected Approach:** Select **ESP32 DevKitC v4** (`board-esp32-devkit-c-v4`) as primary MCU with safe GPIO remapping (`TRIG=4`, `ECHO=5`, `SERVO=18`, `RED=25`, `GREEN=26`, `YELLOW=27`, `BUZZER=14`, `ESTOP=33`, `SDA=21`, `SCL=22`), using `Wokwi-GUEST` Wi-Fi outbound HTTPS polling (`/api/v1/device/command` & `/telemetry`) plus full Serial fallback (`115200` baud). Keep Uno pinout solely as an optional P1 physical benchtop compatibility note.
- **Trade-offs:** Physical ESP32 `HC-SR04 ECHO` requires a `1k/2k` 5V-to-3.3V resistor divider; gains full remote judge Wokwi connectivity and I2C OLED display.
- **Documents Affected:** `WOKWI_SIMULATION.md`, `FIRMWARE.md`, `HARDWARE.md`, `ARCHITECTURE.md`, `TECH_STACK.md`.

---

## `ADR-005`: Wokwi-to-Backend Communication Protocol (HTTPS Polling + Standalone Fallback)
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** Public Wokwi browser sessions cannot accept inbound HTTP requests or reach `localhost` without a paid Private Gateway (`SRC-017`). MQTT requires an external public broker (`test.mosquitto.org`/`broker.hivemq.com`) adding another external point of failure.
- **Selected Approach:** Direct outbound HTTPS polling from Wokwi ESP32 to the deployed PyroGate FastAPI backend (`/api/v1/device/command` every `500 ms` + `/telemetry`), with automatic fallback to `STANDALONE` mode (Serial + HC-SR04 + E-Stop) if backend is unreachable after 3 boot retries. Never fake synchronization.
- **Documents Affected:** `WOKWI_SIMULATION.md`, `FIRMWARE.md`, `API_SPECIFICATION.md`, `DEPLOYMENT.md`.

---

## `ADR-006`: Firmware Watchdog Timeout & Safe-State Reset Alignment
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** `PyroGate.pdf` p.13 prose specified a `2-second` watchdog while code checked `> 2500` ms, initialized `lastCmdMs = 0`, and never turned off `LED_RED`/`LED_GREEN` on timeout.
- **Selected Approach:** Standardize watchdog timeout at **`2500 ms`**, initialize `lastValidCommMs = millis()` in `setup()`, and on timeout transition cleanly once to `COMM_FAULT_SAFE` (`90°` Servo, `LED_YELLOW = HIGH`, `LED_RED = LOW`, `LED_GREEN = LOW`, `BUZZER = OFF`).
- **Documents Affected:** `FIRMWARE.md`, `WOKWI_SIMULATION.md`, `SAFETY_AND_SECURITY.md`, `SIMULATION_TESTING.md`.

---

## `ADR-007`: Object Detector Architecture & Open-Source License Alignment
- **Date:** 2026-11-28 | **Status:** `ACCEPTED` for the V0.2 detector
- **Context / Problem:** `PyroGate.pdf` p.5 proposes `"Publish clean MIT-licensed repo"` while p.14 specifies `YOLOv8n` (`ultralytics`), which is licensed under **AGPL-3.0**. Per `SRC-015`, exporting `YOLOv8n` to `.onnx` does not detach AGPL-3.0 network obligations.
- **Options:**
  - **Option A (`YOLOv8n` + `AGPL-3.0` Repo License):** Fastest 22-day training turnaround; licensing the public GitHub repo under `AGPL-3.0` satisfies network disclosure requirements cleanly for a public hackathon submission.
  - **Option B (`YOLOX-nano` / `RT-DETR` + `MIT`/`Apache-2.0` Repo License):** Preserves full permissive MIT/Apache-2.0 commercial compatibility with slightly more training setup work.
- **Consequences:** Prevents accidental license contradiction regardless of which option is chosen on Day 1.
- **V0.2 selection:** Use YOLOX-nano from Megvii's [Apache-2.0 source at `6ddff48`](https://github.com/Megvii-BaseDetection/YOLOX/blob/6ddff4824372906469a7fae2dc3206c7aa4bbaee/LICENSE). Start with random initialization so the first run has no third-party checkpoint dependency. Require a separate rights and provenance review before using any pretrained weights or distributing PyroGate weights. Preserve upstream attribution where required. The detector decision does not assign a repository-wide license.
- **Integration contract:** Benchmark nano at the project’s 640×640 input size. YOLOX needs its own output decoding and score calculation (objectness × class probability). Verify preprocessing and export parity before integrating an ONNX model. ADR-002 and the seven-class mapping in ADR-003 govern routing.
- **Documents Affected:** `TECH_STACK.md`, `AI_ML.md`, `HACKATHON_COMPLIANCE.md`, `BUSINESS_MODEL.md`.

---

## `ADR-008`: Single-Container Backend vs. Node+Python Split & Production Runtime Slimming
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** `EcoLoop` used Express 5 + separate local Ollama/Python models (`localhost`). Bundling PyTorch inside Docker balloons image size (>2 GB) and breaks free-tier RAM limits (`512 MB` on Render).
- **Selected Approach:** Consolidate into a single `FastAPI` + `onnxruntime` + `opencv-python-headless` Docker container (`< 450 MB`), running training separately offline/Colab. Target **Hugging Face Spaces (Docker SDK, 16 GB RAM)** or **Deployxa** as primary backend host with Render as secondary backup.
- **Documents Affected:** `TECH_STACK.md`, `BACKEND.md`, `DEPLOYMENT.md`.

---

## `ADR-009`: Wise-Inspired Scandinavian Industrial Editorial Design System & Open-Source Font Substitution
- **Date:** 2026-11-28 | **Status:** `ACCEPTED`
- **Context / Problem:** User provided a Wise-inspired design specification (`#e8ebe6` sage canvas, `#ffffff` `24px`-rounded cards, `#0e0f0c` warm olive-black ink, `#9fe870` lime primary CTA, weight-`900` `Wise Sans` + `Inter 600`/`400`, surface-contrast elevation, and polarity-flipped dark hero/promotional bands) and requested taking inspiration from it to build an elevated PyroGate UI. Two technical risks existed: (1) `Wise Sans` is proprietary/unlicensed for open-source use, and (2) using `#9fe870` lime as both CTA and "clean recycle" indicator could blur action vs. safety status.
- **Selected Approach:**
  1. Adopt the light-first `#e8ebe6` sage canvas, `#ffffff` `24px` (`rounded-xl`) cards, `#0e0f0c` olive-black ink, and `#0e0f0c` polarity-flipped dark Hardware Simulation command band.
  2. Enforce a strict **Brand-vs-Safety Color Firewall**: `#9fe870` lime is reserved exclusively for primary CTAs and dark-band accents; `ALLOW_RECYCLE (180°)` uses semantic forest green (`#2ead4b` / `#054d28` on `#e2f6d5`), `RESCAN_HOLD` uses `#ffd11a`/`#4a3b1c`, and `DIVERT_QUARANTINE` / `EMERGENCY_STOP` uses `#d03238`/`#320707`.
  3. Substitute proprietary `Wise Sans` with open-source `Inter` (`900` Black) / `Manrope` (`800` ExtraBold) under `OFL-1.1`, and add `JetBrains Mono` (`tabular-nums`) for telemetry/hashes.
  4. Replace Wise's `currency-converter-card` with PyroGate's split-hero `ChuteInspectorCard` (live AI + SVG Digital Twin) and add `1px solid #d4d9d1` structural hairlines inside dense operational tables.
- **Documents Affected:** `DESIGN.md`, `FRONTEND.md`, `TECH_STACK.md`, `DEMO.md`, `CHANGELOG.md`.

---

## `ADR-010`: Local V0.1 contracts and standalone ESP32

- **Date** 2026-11-28. **Status** Accepted for V0.1.
- The existing `wokwi/PyroGate/` export is canonical. It contains the ESP32 sketch, header-only policy, circuit, and build script. The simulator uses serial controls. HTTPS polling, remote telemetry, and public hosting follow later.
- `POST /api/v1/scenarios` supplies labeled fixtures through the same decision policy and ledger as uploads. `GET /livez` reports local service availability while `GET /healthz` retains the model-readiness contract.
- The V0.1 ledger stores canonical event JSON and SHA-256 links with indexed decision metadata. Review and device tables, CSV and JSONL exports, stream voting, and metrics that require ground truth or cost assumptions remain deferred. See the [V0.1 API profile](API_SPECIFICATION.md#5-v01-local-prototype-profile).

## ADR-011 · Experimental battery-only detector

- **Date** 2026-11-28. **Status** Accepted for the V0.2 experiment.
- Keep ADR-003 and its seven canonical classes. The experimental export supports only li_ion_cell and pouch_battery. Its model metadata identifies the exact class order and battery-only scope.
- Use YOLOX native BGR float32 0–255 input with top-left aspect-preserving resize and padding value 114 for this experiment. Use a static 640 × 640 input and decoded center boxes, objectness and class probabilities. Match these settings during export, evaluation and serving.
- Apply ADR-002 to reported hazards and uncertainty. An empty result or unsupported object remains on hold. Reject outputs outside the declared classes and enforce hold if a live battery-only decision would otherwise permit recycling. Labeled manual fixtures continue to exercise all three actuator positions independently.
- Evaluate the experiment on a specimen-separated RecyBat24 subset. The source setup does not measure performance on a mixed recycling stream.

## ADR-012 · Recovery experiments and pretrained weights

- Retain random initialization for E2. An upstream license declaration for the exact official YOLOX-Nano checkpoint and derived weights remains unresolved, so E3 is deferred.
- Preserve the original training plan and historical holdout. E2 starts in a separate run and changes gradient clipping alone. Validation determines checkpoint selection and diagnostic thresholds. ADR-002, the production operating threshold and the battery-only scope remain in force.

## ADR-013 · Independent evidence for the experimental model

- Freeze E2 and evaluate at confidence 0.55 and IoU 0.50. Keep historical RecyBat24 test and fresh external evidence distinct. No model or threshold selection uses either test cohort.
- Use 80% per supported class as a proposed additional experimental prerelease review gate alongside the canonical aggregate recall and CPU latency targets. Keep ADR-002 and ADR-011 routing and ADR-003 canonical classes.
