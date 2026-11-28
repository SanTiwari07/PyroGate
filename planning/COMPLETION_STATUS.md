# PyroGate Completion Status Matrix

**Updated:** 2026-11-28 · **Branch:** `main` · **Stable Release:** `v0.1.0` (`264169f`)

Status values follow the assignment taxonomy: `Complete and verified`, `Implemented but unverified`, `In progress`, `Blocked by external dependency`, `Not implemented`.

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
| `V02-DATA-VAPE-POWERBANK` | V0.2 | Blocked by external dependency | Not implemented | Roboflow exports (`david-workspace/battery-and-vape/1`, `electronic-waste/electronic-waste-dataset/5`) require `ROBOFLOW_API_KEY`; no verified alternative RGB dataset yet | `ml/DATA_ACQUISITION.md` | Search open alternatives + prepare inert prop workflow + request key if needed | `bda9850` |
| `V02-DATA-RECYCLABLES` | V0.2 | In progress | In progress | Needs verified PET/can/paper object-level boxes with grouping | `ml/DATA_ACQUISITION.md` | Inspect open CC0/MIT/CC BY 4.0 datasets (HF Drinking Waste, Bangladesh, Mendeley, TACO) | `bda9850` |
| `V02-SEVEN-CLASS-TRAIN` | V0.2 | Complete and verified | Complete and verified | Run 1 epoch 45 and optimizer checkpoints verified. Historical exit code unavailable. | `ml/evidence/seven-class-run1.json` | Preserve the original local run | This checkpoint |
| `V02-BALANCED-TRAIN` | V0.2 | Complete and verified | Complete and verified | Early stopped at epoch 8 with exit 0. Powerbank improved on validation. Vape stayed low. | `ml/evidence/seven-class-run2.json` | Preserve the frozen epoch 3 candidate for experiments | `c9941f0` |
| `V02-DATA-INTEGRITY` | V0.2 | In progress | In progress | PET material, physical groups, and redistribution review remain open | `ml/SEVEN_CLASS_DATA_READINESS.md` | Obtain material and capture IDs and resolve file-specific rights | This checkpoint |
| `V02-ONNX-BACKEND` | V0.2 | Complete and verified | Graph check, native parity and real local inference verified | Experimental profile | `ml/evidence/seven-class-run2.json` | Keep uploads limited to quarantine and hold | `c9941f0` |
| `V02-RELEASE-GATE` | V0.2 | In progress | Internal holdout scored. Release criteria unmet. | Vape 15.79%, powerbank 20.00%, no labeled real mixed hazard-recyclable holdout, and unresolved rights and independence | `ml/INDEPENDENT_EVALUATION.md` | Collect verified minority images and a fresh external cohort | This checkpoint |

## V0.3 — Connected Wokwi Hardware Simulation

| Requirement ID | Version | Implementation Status | Verification Status | Blocking Condition | Evidence Path | Next Action | Commit Hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `V03-BROKER` | V0.3 | Complete and verified | Complete and verified (unit/API) | None | `backend/app/services/device.py`, `backend/tests/test_device.py` | Extend for trusted internal AI workflow in Phase D | `204c044` |
| `V03-INGRESS-RELAY` | V0.3 | Complete and verified | Complete and verified (unit/tunnel) | None | `backend/app/device_ingress.py` | Test with live ESP32 connection | `204c044` |
| `V03-CONSOLE-PANEL` | V0.3 | Complete and verified | Complete and verified (mocked E2E) | None | `frontend/src/ConnectedWokwi.tsx`, `frontend/tests/device.spec.ts` | Verify with live ESP32 telemetry | `74d1c53` |
| `V03-FIRMWARE-CONNECTED` | V0.3 | Complete and verified | Complete and verified | None | `wokwi/PyroGate/sketch/connected_transport.h`, `wokwi/PyroGate/tests/policy_test.cpp` | Maintain regression coverage | `6a3e9f5` |
| `V03-GATEWAY-CONNECTIVITY` | V0.3 | Complete and verified | Complete and verified | None (`wss://netwi.wokwi.com/?u=anonymous&p=481904698586963969` verified with Core-1 TLS task + keep-alive reuse) | `wokwi/PyroGate/evidence/connected-verification.md` | Keep `wokwi-cli` token optional | `main` |
| `V03-LIVE-ROUTES-RECOVERY` | V0.3 | Complete and verified | Complete and verified | None (180/0/90 routes, E-stop, Serial `X` recovery, relay disconnect/reconnect all passed live) | `wokwi/PyroGate/evidence/connected-verification.md` | Integrate with 7-class AI workflow in Phase D | `main` |

## Phase D — Integrated System

| Requirement ID | Version | Implementation Status | Verification Status | Blocking Condition | Evidence Path | Next Action | Commit Hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `INT-AI-TO-DEVICE` | V0.3 | Implemented but unverified | API and native controller tests passed | Actual connected Wokwi upload evidence pending | `backend/tests/test_device.py`, `wokwi/PyroGate/tests/policy_test.cpp` | Run genuine inference and observe simulator servo and acknowledgement | This checkpoint |
| `INT-E2E-CHECKOUT` | V0.3 | Not implemented | Not implemented | Depends on V0.2 7-class model and V0.3 live hardware link | `planning/ACCEPTANCE_CRITERIA.md` | Run fresh-checkout and end-to-end verification before `v0.3.0` | `6a3e9f5` |
| `LAB-LOCAL-SIMULATION` | Virtual Lab | Complete and verified | Local API, native policy comparison and loopback-only desktop/mobile browser test passed | None for fixture demo | `backend/tests/test_virtual_lab.py`, `frontend/tests/virtual.spec.ts` | Reproduce from a clean checkout | This checkpoint |
| `LAB-PHYSICAL-PLAN` | Virtual Lab | Complete and verified | Proposed components and pin compatibility documented | Bench construction and calibration remain outside simulation scope | `planning/PHYSICAL_HARDWARE_DEPLOYMENT.md` | Use inert props when building the optional bench | This checkpoint |
