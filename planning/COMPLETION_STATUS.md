# PyroGate Completion Status Matrix

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## V0.5 guided demonstration

| Requirement | Status | Evidence |
| --- | --- | --- |
| Landing, input, analysis, decision, sorting and report | Complete and verified | Real desktop and mobile captures, seven viewport widths and browser navigation replay checks. |
| Frozen ONNX and conservative routing | Complete and verified for functional diagnostics | Ten cases executed. The vape detection missed and the unknown prismatic cell was misclassified. Both received safe routes. |
| Local virtual controller, history and CSV | Complete and verified | Ten hardware cases, SQLite receipt persistence, loopback-only browser run, and offline restart. |
| Current full connected Wokwi matrix | Partially verified | Boot, authenticated telemetry, genuine battery, and report correlation passed. The remaining connected checks stopped after readiness and gateway failures. |
| Physical bench and model redistribution | Open | Physical verification, fresh independent model qualification and redistribution rights remain pending. |

[Case details](../wokwi/PyroGate/evidence/v05-guided-verification.md) · [Screenshot index](DEMO.md#v05-guided-demonstration)


**Updated:** 2026-11-28 · **Branch:** `main` · **Stable Release:** `v0.1.0` (`264169f`)

Status values follow the assignment taxonomy: `Complete and verified`, `Implemented but unverified`, `In progress`, `Blocked by external dependency`, `Not implemented`.

## Focused three-class MVP demonstration

| Requirement | Status | Evidence or remaining dependency |
| --- | --- | --- |
| Focused scope and model reporting | Complete and verified | Health and dashboard report scope and full active output roster. Source, detections, latency, decisions and hardware responses remain visible. |
| Rights-cleared three-class dataset | Blocked by external dependency | The reviewed battery core is available. Can boxes, grouping, genuine mixed scenes and independent coverage are open. [Dataset profile](../ml/FOCUSED_DATA_PROFILE.md) |
| Dedicated three-class training and qualification | Blocked by external dependency | No run or export. Frozen seven-class results and fresh diagnostic routing are available. Live recycling and weight distribution remain gated. [Evaluation](../ml/INDEPENDENT_EVALUATION.md#focused-mvp-qualification-follow-up--2026-11-28) |
| Offline judge workflow and source prerelease | Complete and verified | Offline startup, SQLite persistence, CSV, virtual controls, and model-backed browser inspections passed. [Checkpoint](PROTOTYPE_STATUS.md#focused-three-class-demonstration--2026-11-28) |

## V0.1 — Functional Prototype

| Requirement ID | Version | Implementation Status | Verification Status | Blocking Condition | Evidence Path | Next Action | Commit Hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `V01-BACKEND` | V0.1 | Complete and verified | Complete and verified | None | `backend/tests/test_api.py`, `backend/tests/test_safety.py` | Preserve regression suite | `264169f` |
| `V01-LEDGER` | V0.1 | Complete and verified | Complete and verified | None | `planning/PROTOTYPE_STATUS.md` | Preserve WAL + SHA-256 chain checks | `264169f` |
| `V01-FRONTEND` | V0.1 | Complete and verified | Complete and verified | None | `frontend/tests/console.spec.ts`, `docs/screenshots/` | Preserve desktop + 375px layout | `264169f` |
| `V01-LAUNCHER` | V0.1 | Complete and verified | Complete and verified | None | `start.ps1` | Keep one-command startup working | `264169f` |
| `V01-WOKWI-STANDALONE` | V0.1 | Complete and verified | Complete and verified | None (CLI execution needs `WOKWI_CLI_TOKEN`) | `wokwi/PyroGate/evidence/browser-verification.md` | Keep public project `481904698586963969` intact | `264169f` |

## V0.2 — Real Seven-Class AI Detection

| Requirement ID | Version | Implementation Status | Verification Status | Blocking Condition | Evidence Path | Next Action | Commit Hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `V02-ML-ENV` | V0.2 | Complete and verified | Complete and verified | None | `ml/README.md`, `ml/check_cuda.py` | Reuse `.venv-ml` and `.tools/yolox` | `1a29a0d` |
| `V02-E2-BASELINE` | V0.2 | Complete and verified | Complete and verified (failed gate) | Experimental 2-class only; 0/42 CERBEA, 20/20 RealWaste FP | `ml/INDEPENDENT_EVALUATION.md` | Keep frozen as historical baseline | `fe006d8` |
| `V02-DATA-IMPORTER` | V0.2 | Complete and verified | Complete and verified | None | `ml/prepare_seven_class.py`, `ml/test_seven_class.py` | Reuse for verified 7-class sources | `502bfaa` |
| `V02-DATA-CYLINDRICAL` | V0.2 | In progress | In progress | Needs side/oblique views beyond RecyBat24 + CERBEA end-on | `ml/DATA_ACQUISITION.md`, `ml/evidence/v2-composition.json` | Acquire multi-angle cylindrical specimens | `bda9850` |
| `V02-DATA-POUCH` | V0.2 | In progress | In progress | Needs external independent pouch specimens | `ml/DATA_ACQUISITION.md` | Acquire independent pouch imagery | `bda9850` |
| `V02-DATA-VAPE-POWERBANK` | V0.2 | In progress | Commons inputs and grouped splits screened | Validation had 20 vape and 15 powerbank boxes. Documented independent specimens and broader coverage remain open. | `ml/SEVEN_CLASS_DATA_READINESS.md` | Collect authorized diverse examples and a new external cohort | `6bfee81` |
| `V02-DATA-RECYCLABLES` | V0.2 | In progress | Can, paper and bottle boxes used locally | The bottle source and mirror use generic categories. PET material and grouping require confirmation. | `ml/SEVEN_CLASS_DATA_READINESS.md` | Resolve original labels and document material identity | `6bfee81` |
| `V02-SEVEN-CLASS-TRAIN` | V0.2 | Complete and verified | Complete and verified | Run 1 epoch 45 and optimizer checkpoints verified. Historical exit code unavailable. | `ml/evidence/seven-class-run1.json` | Preserve the original local run | This checkpoint |
| `V02-BALANCED-TRAIN` | V0.2 | Complete and verified | Complete and verified | Early stopped at epoch 8 with exit 0. Powerbank improved on validation. Vape stayed low. | `ml/evidence/seven-class-run2.json` | Preserve the frozen epoch 3 candidate for experiments | `c9941f0` |
| `V02-DATA-INTEGRITY` | V0.2 | In progress | Six source manifests and six reservations verified. Source attribution and license gaps identified. | PET material, physical groups, annotation rights and model distribution remain open. | `ml/SEVEN_CLASS_DATA_READINESS.md` | Resolve original rights and collect documented material and capture IDs | This checkpoint |
| `V02-ONNX-BACKEND` | V0.2 | Complete and verified | Graph check, native parity and real local inference verified | Experimental profile | `ml/evidence/seven-class-run2.json` | Keep uploads limited to quarantine and hold | `c9941f0` |
| `V02-RELEASE-GATE` | V0.2 | In progress | Internal holdout scored. Release criteria unmet. | Vape 15.79%, powerbank 20.00%, no labeled real mixed hazard-recyclable holdout, and unresolved rights and independence | `ml/INDEPENDENT_EVALUATION.md` | Collect verified minority images and a fresh external cohort | This checkpoint |

## V0.3 — Connected Wokwi Hardware Simulation

| Requirement ID | Version | Implementation Status | Verification Status | Blocking Condition | Evidence Path | Next Action | Commit Hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `V03-BROKER` | V0.3 | Complete and verified | Complete and verified (unit/API) | None | `backend/app/services/device.py`, `backend/tests/test_device.py` | Extend for trusted internal AI workflow in Phase D | `204c044` |
| `V03-INGRESS-RELAY` | V0.3 | Complete and verified | Complete and verified (unit/tunnel) | None | `backend/app/device_ingress.py` | Test with live ESP32 connection | `204c044` |
| `V03-CONSOLE-PANEL` | V0.3 | Complete and verified | Real ESP32 telemetry and acknowledgements observed in Wokwi | None | `wokwi/PyroGate/evidence/ai-upload-connected-console.png` | Preserve telemetry freshness indicators | `fad823e` |
| `V03-FIRMWARE-CONNECTED` | V0.3 | Complete and verified | Complete and verified | None | `wokwi/PyroGate/sketch/connected_transport.h`, `wokwi/PyroGate/tests/policy_test.cpp` | Maintain regression coverage | `6a3e9f5` |
| `V03-GATEWAY-CONNECTIVITY` | V0.3 | Complete and verified | Complete and verified | None (`wss://netwi.wokwi.com/?u=anonymous&p=481904698586963969` verified with Core-1 TLS task + keep-alive reuse) | `wokwi/PyroGate/evidence/connected-verification.md` | Keep `wokwi-cli` token optional | `main` |
| `V03-LIVE-ROUTES-RECOVERY` | V0.3 | Complete and verified | Complete and verified | None (180/0/90 routes, E-stop, Serial `X` recovery, relay disconnect/reconnect all passed live) | `wokwi/PyroGate/evidence/connected-verification.md` | Integrate with 7-class AI workflow in Phase D | `main` |
| `V03-DEVICE-REBOOT` | V0.3 | Complete and verified | Connected ELF reloaded. New boot held at 90°, retired boot returned HTTP 409, and a fresh fixture was acknowledged. | None for simulated reboot | `wokwi/PyroGate/evidence/connected-reboot.json` | Retain proof as part of the integrated release regression | `f888b2d` |
| `V03-RELEASE-GATE` | V0.3 | In progress | Functional connected demonstration and connected reboot verified | V0.2 model acceptance and provenance remain open. Final integrated regression is pending. | `planning/PROTOTYPE_STATUS.md` | Keep the connected prototype in experimental use | This checkpoint |

## Phase D — Integrated System

| Requirement ID | Version | Implementation Status | Verification Status | Blocking Condition | Evidence Path | Next Action | Commit Hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `INT-AI-TO-DEVICE` | V0.3 | Complete and verified | Genuine ONNX inspections, observed Wokwi servo, matching ESP32 acknowledgement and SQLite IDs | Model remains experimental | `wokwi/PyroGate/evidence/connected-live-ai.json` | Retain conservative dispatch and diagnostic fixture recycling | `fad823e` |
| `INT-E2E-CHECKOUT` | V0.3 | Complete and verified | Clean GitHub checkout launcher, fixtures, authorized local graph and lab workflow | External source redistribution remains blocked | `planning/PROTOTYPE_STATUS.md` | Preserve the checkout runbook and existing stable release | `76e1c4d` |
| `LAB-LOCAL-SIMULATION` | Virtual Lab | Complete and verified | Local API, native policy comparison, loopback-only fixtures and genuine local ONNX dispatch passed | None for source-only simulation | `backend/tests/test_virtual_lab.py`, `frontend/tests/virtual.spec.ts` | Follow the judge runbook | `76e1c4d` |
| `LAB-PHYSICAL-PLAN` | Virtual Lab | Complete and verified | Proposed components and pin compatibility documented | Bench construction and calibration remain outside simulation scope | `planning/PHYSICAL_HARDWARE_DEPLOYMENT.md` | Use inert props when building the optional bench | This checkpoint |
| `LAB-PREVIEW-RELEASE` | Virtual Lab | Complete and verified | GitHub prerelease published from the verified source commit | None | [Virtual Hardware Lab preview](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.1.1-virtual-lab) | Preserve `v0.1.0` as the latest stable release | `3a22bc4` |

## V0.4 demonstration preview

| Requirement | Status | Evidence |
| --- | --- | --- |
| Offline startup after initial setup | Complete and verified | `start.ps1 -Offline` restarted loopback services with package fetches disabled and the same SQLite record. |
| Operator and judge workflow | Complete and verified | The browser exercised the frozen seven-class model through the Virtual Hardware Lab. Fixture mode exercised all three routes, E-stop, watchdog and offline controls. The dashboard identifies the experimental model and its measured limitations. |
| Recent ledger CSV | Complete and verified | Local API and browser tests confirmed source-aware audit rows, stored hashes and download. |
| V0.2 and V0.3 stable qualification | In progress | Independent evaluation, representative minority-class data, material identity and weight distribution remain unresolved. |
