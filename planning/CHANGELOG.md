# Planning & Engineering Changelog — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Final A-to-Z audit · 2026-11-28

- Fixed Connected Wokwi command lease expiry reporting (`TTL_MS / 1000` in `DeviceBroker.status()`), bounded remaining `POST /api/v1/*` JSON payloads, improved frontend error/stale-session recovery, and removed unused frontend exports and legacy CSS rules.
- Verified backend, ML, Virtual Hardware Lab, Playwright E2E across all three model profiles, standalone firmware build, native C++ policy tests, Wokwi lint, and Markdown link integrity. [Checkpoint](PROTOTYPE_STATUS.md#final-a-to-z-audit-and-reliability-fixes--2026-11-28)


## V0.5 — 2026-11-28

- Added product storytelling, guided inspection, dedicated history and technical exploration.
- Added persisted guided controller executions and matched receipts for both virtual and connected modes.
- Verified offline use, real ONNX inference and partial live Wokwi coverage. [Checkpoint](PROTOTYPE_STATUS.md#v05-guided-demonstration--2026-11-28)


All significant planning, requirement, architectural, and compliance updates are recorded chronologically below.

## Focused three-class demonstration · 2026-11-28

- Adopted a cylindrical cell, pouch battery and metal can MVP scope. Preserved the full seven-class research graph and made the distinction visible in health and the console.
- Verified the frozen graph's parity and ran challenge uploads with the existing fail-safe policy. The dedicated training dataset and fresh independent qualification remain open. [Checkpoint](PROTOTYPE_STATUS.md#focused-three-class-demonstration--2026-11-28)

## V0.4 demonstration preview · 2026-11-28

- Added offline startup after initial dependency setup and recent inspection CSV export.
- Verified the local judge workflow with fixture fallback, genuine ONNX uploads, virtual controller feedback and persistent inspection history. Detector qualification remains separate. [Demo checkpoint](PROTOTYPE_STATUS.md#v04-demonstration-preview--2026-11-28)

## Release qualification · 2026-11-28

- Verified connected ESP32 reboot with authenticated telemetry, safe hold, retired-boot rejection and a fresh acknowledgement after recovery.
- Verified the experimental model and frozen data evidence. Documented attribution and material gaps and the fresh evaluation protocol. Dataset acquisition and redistribution approval remain open. [Release qualification checkpoint](PROTOTYPE_STATUS.md#v02-and-v03-release-qualification--2026-11-28)

## Integrated demonstration · 2026-11-28

- Preserved Run 1 and completed bounded balanced fine-tuning. Froze, exported and scored the experimental seven-class detector. Documented its provenance and release blockers.
- Verified genuine photo uploads through the authenticated Wokwi ESP32, including the servo, acknowledgement, SQLite correlation, E-stop, watchdog and API restart.
- Verified the offline Virtual Hardware Lab from a fresh checkout and documented the proposed inert physical bench. See the current [prototype checkpoint](PROTOTYPE_STATUS.md).

## V0.3 hardware development · 2026-11-28

- Added an authenticated fixture broker, device-only ingress, connected ESP32 build, and console telemetry panel under ADR-014.
- Verified both firmware builds, standalone routes, and connected-mode fail-closed behavior. Wokwi's public gateway failure blocked the live command and telemetry loop.

## V0.2 development · 2026-11-28

- Compiled the relocated standalone ESP32 sketch and verified the controller test and Wokwi lint.
- Selected Apache-2.0 YOLOX-nano for local training under ADR-007.
- Verified PyTorch CUDA operations on the RTX 5060 and pinned the Windows ML dependencies.
- Acquired RecyBat24 originals, validated its detection annotations, and documented specimen leakage and the remaining seven-class data blockers.
- Built specimen-separated COCO splits, trained and resumed the experimental battery pipeline, and evaluated a compatible ONNX export. Verified live 0° and 90° upload routes in the browser. Held-out recall missed the target in E0.
- Isolated gradient clipping in a controlled learning diagnostic and verified an unclipped candidate at 96.66% validation recall and 22.83 ms CPU P95.
- Froze E2 and evaluated historical and external cohorts. Recorded an end-on localization failure, packaging nuisance quarantine, and the seven-class data intake contract.

---

## Prototype V0.1 · 2026-11-28

- Verified the local inspection API, deterministic gate, persistent ledger, and browser Digital Twin.
- Implemented and exercised the standalone ESP32 Wokwi project under `wokwi/PyroGate/`.
- Documented local API extensions and deferred integrations in ADR-010. Recorded test scope in [PROTOTYPE_STATUS.md](PROTOTYPE_STATUS.md).

---

## [1.1.0] — 2026-11-28 — Scandinavian Industrial Editorial Design System Upgrade (`ADR-009`)

### Changed
- Upgraded [DESIGN.md](./DESIGN.md) from generic dark-slate styling to a Wise-inspired light-first **Scandinavian Industrial Editorial** design system (`#e8ebe6` sage canvas, `#ffffff` `24px`-rounded cards, `#0e0f0c` warm olive-black ink, `#9fe870` lime primary CTAs, polarity-flipped `#0e0f0c` Hardware Simulation dark band).
- Enforced strict **Brand-vs-Safety Color Firewall** separating `#9fe870` CTA lime from `#2ead4b` / `#054d28` `ALLOW_RECYCLE`, `#ffd11a` / `#4a3b1c` `RESCAN_HOLD`, and `#d03238` / `#320707` `DIVERT_QUARANTINE` states.
- Replaced proprietary `Wise Sans` reference with open-source `Inter` (`900`/`600`/`400`) / `Manrope` (`800`) + `JetBrains Mono` (`tabular-nums`) for millisecond telemetry and SHA-256 hashes; synced updates across [FRONTEND.md](./FRONTEND.md), [TECH_STACK.md](./TECH_STACK.md), [DEMO.md](./DEMO.md), and [DECISION_LOG.md](./DECISION_LOG.md).

---

## [1.0.0] — 2026-11-28 — Initial Complete Planning Knowledge Base (42 Documents)

### Added
- Created complete `planning/` directory containing all 42 engineering, product, hackathon compliance, architecture, UI/UX, AI/ML, dataset, hardware, Wokwi simulation, firmware, safety, testing, deployment, business, demo, and governance documents.
- Integrated **Mandatory Wokwi ESP32 Hardware Simulation** (`WOKWI_SIMULATION.md`, `FIRMWARE.md`, `SIMULATION_TESTING.md`) covering 8 required scenarios, shared C++ core (`simulation/shared_core/`), `wokwi-cli` YAML scenario testing, and Dashboard Hardware Simulation telemetry panel.

### Changed / Corrected From `PyroGate.pdf` Baseline
- **ADR-001 (Deadline Timezone):** Corrected `PyroGate.pdf` error pairing `9:00 PM PST` with `23:59 UTC`; documented verified `Dec 20, 2026 9:00 PM PST` (`Dec 21 05:00 UTC` / `10:30 AM IST`) and flagged Devpost Theme rubric sum discrepancy (`105%`) in `OPEN_QUESTIONS.md`.
- **ADR-002 (Safety Gate Logic):** Fixed detection iteration order so hazards always override recyclables, eliminated undocumented `[0.65, 0.70)` deadzone via `SUBTHRESHOLD_RECYCLE`, standardized blur `< 80.0` to return `RESCAN_HOLD (90°)` JSON cleanly, and integrated 3-frame temporal voting.
- **ADR-003 (Taxonomy):** Standardized `vape` vs `vape_device` to `vape_device` across all 7 classes.
- **ADR-004 & ADR-005 (MCU & Protocol):** Upgraded primary hardware target from Arduino Uno (Web Serial only) to **ESP32 DevKitC v4** (`Wokwi-GUEST` outbound HTTPS polling + Serial fallback + safe GPIOs avoiding SPI flash `GPIO 6–11`).
- **ADR-006 (Watchdog):** Unified watchdog timeout at `2500 ms` with complete LED/servo safe reset.
- **ADR-007 (Model Licensing):** Documented Ultralytics `YOLOv8n` (`AGPL-3.0`) vs. `YOLOX-nano`/`RT-DETR` (`Apache-2.0`) conflict against MIT repository claims so licensing is legally consistent before coding begins.
- **ADR-008 (Container & Hosting):** Replaced heavyweight runtime assumptions with slim `FastAPI + onnxruntime + opencv-python-headless` Docker container targeting HF Spaces / Deployxa alongside Vercel frontend.
