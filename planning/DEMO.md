# Judge Demonstration Plan & Video Script — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## V0.5 guided demonstration

1. Open PyroGate and use **How It Works** or try the illustrated chute. Select **Get Started**.
2. Choose **Upload an image** with an authorized local model and image, or **Run a test scenario** for a labeled fixture. Use Lithium-ion cell, Blurry frame and Clean PET bottle to show quarantine, hold and diagnostic recycling.
3. Review the **Inspection analysis**, then **See safety decision**. The analysis records observed objects and the decision explains why the safety policy permitted its route.
4. Select **View sorting process** and **Run sorting process**. Automatic prefers a ready connected ESP32 with a valid operator token. Otherwise it uses the local Virtual Hardware Lab. Its startup places a simulated item in the hopper. Use the E-stop to close the gate and release and reset the latch before commanding again.
5. Open the **Inspection report**. Compare the permitted route with the controller acknowledgement and observed angle. Use **View history** to reopen records or export CSV. A separate local simulation is an explicit action after an unconfirmed Wokwi command expires and its maximum dwell has ended.

Run `.\start.ps1 -Offline` after dependencies and any authorized model are installed. The most recent uploaded preview is stored in this browser. SQLite keeps the inspection and execution data. Wokwi can be opened independently via the public standalone link or configured as a separate authenticated connected simulator.

| View | Actual screenshots |
| --- | --- |
| Before | [Desktop console](../docs/screenshots/archive/console-desktop.png) · [Mobile console](../docs/screenshots/archive/console-mobile.png) |
| Discover and choose | [Landing](../docs/screenshots/archive/v05-landing.png) · [Get Started](../docs/screenshots/archive/v05-get-started.png) · [Mobile landing](../docs/screenshots/archive/v05-mobile-landing.png) |
| Inspect | [Upload](../docs/screenshots/archive/v05-upload.png) · [Scenarios](../docs/screenshots/archive/v05-scenario.png) · [Analysis](../docs/screenshots/archive/v05-analysis.png) · [Mobile analysis](../docs/screenshots/archive/v05-mobile-analysis.png) · [Decision](../docs/screenshots/archive/v05-decision.png) |
| Review | [Virtual sorting](../docs/screenshots/archive/v05-virtual-sorting.png) · [Connected sorting](../docs/screenshots/archive/v05-connected.png) · [Report](../docs/screenshots/archive/v05-report.png) · [Mobile report](../docs/screenshots/archive/v05-mobile-report.png) · [History](../docs/screenshots/archive/v05-history.png) · [Technology](../docs/screenshots/archive/v05-technology.png) |

The battery image visible in the V0.5 captures is from RecyBat24 v3 by Ximena Carolina Acaro Chacón, Fabrizio Lo Scudo, Gregorio Cappuccino and Carmine Dodaro, under CC BY 4.0. The screenshots scale the source image and show the actual application’s detection overlay where applicable. [Source dataset](https://zenodo.org/records/15232653) · [License](https://creativecommons.org/licenses/by/4.0/)

## Current judge walkthrough

1. Set up `.\start.ps1` once. For the presentation, run `.\start.ps1 -Offline` and open the local console. Prepare a rights-cleared hazard photo if the authorized experimental ONNX export is installed. The model status in the dashboard confirms inference availability.
2. Select **Virtual Hardware Lab**, start it and set ultrasonic distance to **10 cm**. Choose **Upload image** and point out the focused classes and the full experimental graph outputs. Use **Inspect and send to Virtual Lab** and read the detected label, box, confidence, inference time, safety decision and simulated acknowledgement. Open **Evaluation and limitations** for the frozen seven-class model. With a missing model, use **Test scenarios** and identify the input as a named fixture.
3. Run the **Clean PET bottle**, **Lithium-ion cell** and **Blurry frame** fixtures in the Virtual Lab to demonstrate 180°, 0° and 90°. Photographing a recyclable with the experimental model still leaves the route at quarantine or hold.
4. Press E-stop, release it and reset the latch. Disconnect the virtual link, wait for the watchdog to return the servo to 90°, then reconnect and send a fresh command. Read the simulated telemetry and acknowledgement alongside the inspection in the event log. Export the recent event log as CSV.
5. When internet access is available, open the standalone Wokwi project and show the separate ESP32 firmware using serial commands. Optionally use the connected HTTPS runbook to show matching command and ESP32 acknowledgement for a real upload. The local lab covers the control sequence if the external simulator is unavailable. Present the physical bench as a proposed inert-object setup. [Wokwi guide](../wokwi/PyroGate/README.md) · [Physical bench plan](PHYSICAL_HARDWARE_DEPLOYMENT.md)

For the closing summary, describe cylindrical cells and pouch batteries as the focused hazard targets and cans as recycling candidates. Explain that the source prerelease uses an experimental model if locally authorized and that its benchmark evidence leaves live recycling gated. [Qualification follow-up](../ml/INDEPENDENT_EVALUATION.md#focused-mvp-qualification-follow-up--2026-11-28)

## V0.1 demonstration

Start the local dashboard with `.\start.ps1`. Use the labeled PET bottle, lithium-ion cell, ambiguous power bank, and blurry frame fixtures to show all three chute positions and the recorded events.

[Launch Interactive Wokwi Simulation](https://wokwi.com/projects/481904698586963969) from the hardware panel. Set the ultrasonic sensor to 10 cm and use `R`, `Q`, and `H` in Serial Monitor. Press E-stop, release it, and send `X` to reset. The Wokwi circuit runs independently of the browser Digital Twin.

## Earlier submission planning

The outline below describes proposed features beyond the verified V0.1 demonstration.

**Official Video Requirement (`HC-007`):** **2 to 3 minutes maximum** on YouTube or Vimeo (`<= 180 seconds` strictly).  
**Honesty Rule:** Every demonstration clearly labels `LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, or `MANUAL TEST INPUT`. All performance numbers spoken/shown must match actual measured results from `TASK-016`.

---

## 1. Pitches

### 30-Second Elevator Pitch
> "Misplaced lithium-ion batteries, vapes, and powerbanks burn down recycling trucks and Material Recovery Facilities—adding \$8 to \$40 per ton in facility fire insurance. Existing moisture smart bins treat dry batteries like harmless cardboard, while industrial robotic sorters cost over \$100,000. Meet **PyroGate**: a sub-\$50 edge-AI optical chute gate. Our CPU ONNX detector identifies battery hazards in real time, routes every decision through a deterministic fail-safe state machine—never letting AI touch hardware pins directly—slams the diverter to fire-safe quarantine, logs a SHA-256 audit event, and runs live in both a browser Digital Twin and an interactive Wokwi ESP32 simulation."

### 60-Second Pitch
Adds the three-tier proof: (1) Real 7-class ONNX detection on clean bottles (`180°` Recycle) vs. 18650 cells/vapes (`0°` Quarantine); (2) Deterministic safety invariants (blur rejection → `90°` Hold, `[0.35, 0.65)` uncertainty → Quarantine, `2500 ms` Wokwi ESP32 watchdog & Emergency Stop); (3) Operational impact (avoided insurance exposure model, SHA-256 ledger, and AdaptionLabs-aligned JSONL active-learning export).

---

## 2. Full 2m45s Demo Video Script & Shot List (`165 Seconds`)

| Timecode | Segment | Visual / Screen Shot | Spoken Voiceover Summary & Disclosure |
| :--- | :--- | :--- | :--- |
| `0:00–0:22` | **Opening Hook & Problem** | PyroGate sage-canvas split hero (`#e8ebe6`) + chunky `900`-weight headline & MRF fire cost callout (`+$8–$40/t` National Academies stat). Quick contrast showing why moisture/ultrasonic bins miss dry 18650 cells. | Explain the \$8–\$40/t MRF fire crisis and why moisture probes fail on dry lithium batteries. |
| `0:22–0:45` | **Clean Recyclable Scenario** | Live deployed Vercel URL (incognito). Present inert PET bottle to webcam/upload inside the white `ChuteInspectorCard` → `LIVE AI INFERENCE` badge → positive green bbox (`#2ead4b`, `pet_bottle`) → Digital Twin smoothly opens `180° RECYCLE`. | Show real CPU ONNX inference, measured latency readout, and deterministic `ALLOW_RECYCLE` state. |
| `0:45–1:12` | **Battery Hazard Scenario** | Present inert 18650 cell / intact powerbank → crimson bbox (`#d03238`, `li_ion_cell` / `powerbank`) → maroon quarantine banner (`#320707`) + Digital Twin slams `0° QUARANTINE` → avoided-risk & incident counter increment (optional P1 physical servo clip side-by-side if filmed). | Emphasize pre-compaction diversion and strict AI-to-safety separation. |
| `1:12–1:42` | **Safety Edge Cases (Blur + Uncertainty)** | (1) Fast-shaken blurred frame → Laplacian Gate triggers amber `RESCAN_HOLD (90°)`; (2) Partially occluded item scoring inside `[0.35, 0.65)` → deterministic `UNCERTAIN_FAIL_SAFE` Quarantine (`0°`). | Prove ambiguous or blurred frames **never** default to clean recycling. |
| `1:42–2:15` | **Wokwi ESP32 Hardware Simulation** | Scroll to the polarity-flipped dark `#0e0f0c` Hardware Simulation band, click lime `#9fe870` **"Open Interactive Hardware Simulation"** → live Wokwi ESP32 circuit: slide HC-SR04 `< 15 cm`, trigger `Q` (Red LED + Buzzer + `0°` Servo + OLED), press `btn_estop` (E-Stop locks out `R`), demonstrate `2500 ms` watchdog recovery. | Explicitly state: *"Here is our live Wokwi ESP32 hardware simulation running our compiled C++ safety firmware—testable remotely by every judge."* |
| `2:15–2:35` | **Audit Trail, Metrics & Active Learning** | Scroll to SHA-256 Audit Ledger table, Recharts metrics, and Quarantine Review Queue → click `Mark Safe` on a flagged can → click lime `Export YOLO/JSONL`. | Highlight rock-solid data auditability and AdaptionLabs continuous dataset export. |
| `2:35–2:45` | **Closing & Scope Honesty** | Summary slide: `<$50 BOM`, measured Recall & P95 ms, transparent note on open-chute RGB boundary, live Devpost URL & GitHub link. | *"PyroGate: sub-\$50 upstream fire prevention, verifiable live in your browser today."* |

---

## 3. Live / Judge Self-Serve 8-Step Sequence & Backup Plan

- **8 Scenarios Demonstrated:** (1) Clean recyclable (`180°`), (2) Battery hazard (`0°`), (3) Uncertain `[0.35, 0.65)` (`0°`), (4) Blurred frame (`90°`), (5) Wokwi communication watchdog (`90°`), (6) Wokwi Emergency Stop lockout & reset, (7) Browser Digital Twin standalone fallback, (8) SHA-256 audit ledger + JSONL export.
- **Backup Plan:** If cloud host experiences cold start during live recording, warm `/healthz` 5 minutes prior; if `Wokwi-GUEST` HTTPS lags during live walkthrough, switch Wokwi explicitly to `STANDALONE` mode and demonstrate identical `Q`/`R`/`H`/`E`/`X` firmware logic cleanly with full disclosure.
