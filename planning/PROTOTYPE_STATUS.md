# PyroGate prototype checkpoint

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Final A-to-Z audit and reliability fixes · 2026-11-28

- Fixed `DeviceBroker.status()` in [backend/app/services/device.py](../backend/app/services/device.py) comparing monotonic seconds against `TTL_MS` (`2000`) instead of `TTL_MS / 1000` (`2.0 s`), which previously left `command.delivery` non-expired for 33 minutes and blocked sequential Connected Wokwi inspections. Added regression coverage in `test_device.py` and `test_guided_sorting.py`.
- Extended `RequestLimit` in [backend/app/main.py](../backend/app/main.py) to bound all `POST /api/v1/*` JSON endpoints to `4096` bytes alongside the existing upload and device limits.
- Improved frontend reliability and edge-case handling: cleared stale `virtual_boot` state on 409 session errors after backend restarts ([main.tsx](../frontend/src/main.tsx), [VirtualHardwareLab.tsx](../frontend/src/VirtualHardwareLab.tsx)), cleared stale upload errors when replacing or clearing files ([main.tsx](../frontend/src/main.tsx)), reported disconnected and unconfigured controller states accurately ([Intake.tsx](../frontend/src/Intake.tsx), [Sorting.tsx](../frontend/src/Sorting.tsx)), added an inline SVG favicon ([index.html](../frontend/index.html)), and stopped repeat polling on `404` inspection lookups ([InspectionPages.tsx](../frontend/src/InspectionPages.tsx)).
- Removed unused frontend exports and legacy V0.1–V0.4 CSS rules ([DigitalTwin.tsx](../frontend/src/DigitalTwin.tsx), [api.ts](../frontend/src/api.ts), [style.css](../frontend/src/style.css)) while preserving active table, schematic and hardware lab styles.
- **Passed** 61 backend pytest tests, 2 launcher integration tests, 14 ML unit tests (`.venv-ml` with `ml`, `.tools/yolox`, `backend` on `PYTHONPATH`), all 10 live ML diagnostic cases with `pyrogate-seven-e3-7445578a` (`~20–23 ms` CPU inference, SQLite restart + SHA-256 chain + CSV verification), Virtual Hardware Lab fault/recovery checks, frontend `tsc --noEmit` + Vite production build, all 11 distinct Playwright E2E tests across fixture-only (`8 passed, 3 skipped`), normal-launch seven-class ONNX (`8 passed, 3 skipped`), and battery-only ONNX (`9 passed, 2 skipped`) configurations, browser interactive/console audit (`0` unexpected 4xx/page errors across desktop `1440 px` and mobile `375 px`), occupied-port detection, standalone ESP32 build (`wokwi/PyroGate/build.ps1`), native C++17 policy tests, Wokwi CLI `0.29.1` lint, and 70-file Markdown link validation.
- **Blocked (external)** Connected Wokwi live verification compiled (`1,099,927` bytes flash, `51,540` bytes RAM) and booted in Wokwi (`BOOT` at `90°`, `WATCHDOG_TIMEOUT` to `COMM_FAULT_SAFE`), then `wss://netwi.wokwi.com/` failed the WebSocket handshake with HTTP `502`; prior verified connected evidence remains preserved and the Virtual Hardware Lab covered full local controller verification.


## Complete documentation overhaul · 2026-11-28

- Refined the editable schematic banner in [banner.svg](../docs/brand/banner.svg), updated [docs/README.md](../docs/README.md), added navigation headers across project-owned Markdown files, replaced remaining ASCII directory/component trees in [BACKEND.md](BACKEND.md) and [FRONTEND.md](FRONTEND.md) with Mermaid diagrams and structured lists, and removed unnecessary event references from [MODEL_DIAGNOSTICS.md](../ml/MODEL_DIAGNOSTICS.md) while preserving compliance and provenance records.
- Launched the offline application with the authorized `pyrogate-seven-e3-7445578a` ONNX export and captured fresh desktop (`1440 px`) and mobile (`390 px`) screenshots under [docs/screenshots/current/](../docs/screenshots/README.md), including detector readiness, real ONNX detection (`95.6%`, `27.59 ms` for `765d1087-36b1-477d-bf3f-6b6624b435ce`), Virtual Hardware Lab `0°` and `180°` routing, saved report, populated history table, model performance and hardware lab views.
- Verified all 70 tracked Markdown documents for broken local file/image links (0), broken heading anchors (0), and ASCII/text diagram blocks (0), and rendered `README.md` in Microsoft Edge (`5` Mermaid diagrams rendered cleanly, `0` broken images, `0` console errors).
- **Passed** 60 backend tests (`backend/tests/`), 2 launcher integration tests (`backend/tests/launcher_integration.py`, testing normal and `-Offline` startup, genuine inference, SQLite persistence across restarts, and `-ModelDir` overrides; updated `launcher_integration.py` to fall back to `powershell` when `pwsh` is absent), 14 ML unit tests (`.venv-ml` with `PYTHONPATH=.tools/yolox`), frontend production build (`tsc --noEmit` and Vite), 8 fixture/loopback Playwright E2E cases, 3 seven-class ONNX + Virtual Hardware Lab Playwright E2E cases, C++17 native policy compilation/execution, and Wokwi CLI `0.29.1` circuit lint (existing DevKitC v4 info notice).
- **Skipped / Unexecuted** The 2 `battery.spec.ts` E2E cases were skipped because this run exercised the active seven-class ONNX export rather than the separate two-class battery-only export; connected Wokwi live telemetry and physical hardware remain unchanged from their prior recorded checkpoints.


## Automatic detector startup · 2026-11-28

- The running API and dashboard proxy both returned model readiness HTTP 503 with a healthy SQLite ledger. The launcher supplied no `PYROGATE_MODEL_DIR`, so FastAPI skipped model loading. The on-disk graph passed the full ONNX check and direct ONNX Runtime 1.32.0 CPU inference before the repair.
- Normal and offline launchers auto-selected `.tools/seven-class-run2-best-onnx` with no model environment variable. The 3,732,379-byte graph matched SHA-256 `7445578a73c5abd83ebf86b677d5e6ccdc2e3dac5b3b666bd1e50447dba45729`. Model `pyrogate-seven-e3-7445578a` accepts `[1,3,640,640]` and returns `[1,8400,12]`. Readiness requires the metadata, checksum, class order, tensors and CPU inference self-check. Tested the environment override, a repository-relative `-ModelDir` override from a different working directory and an absolute path with spaces.
- All ten functional diagnostic cases passed. Recognition missed the vape, returned the powerbank at 26.46% below the hazard threshold and labeled the out-of-taxonomy prismatic cell as pouch. The mixed sample was a labeled synthetic composite. The lab recorded matching simulated receipts for genuine quarantine at 0°, genuine hold at 90° and a diagnostic recycling fixture at 180°. The offline restart retained the normal-run inspection and receipt in SQLite. [Actual detections, timing, decisions and receipts](../ml/evidence/model-loading-diagnostics.json)
- The normal and offline Playwright runs verified the live guided workflow through the final report. The offline browser allowed loopback requests only. Captures are local under `.tools/model-loading-verification/screenshots`. The existing listeners on 8000 and 5173 were left in place. Verification used free loopback ports and isolated SQLite files.
- One connected Wokwi attempt lasted about three minutes. The connected firmware built and booted in the browser at 90°. The receiver timed out after 55 seconds without fresh authenticated telemetry. No connected inspection or command was issued. The Virtual Hardware Lab provided the verified hardware fallback. Wokwi CLI simulation and the physical bench were unexecuted.
- Passed 60 backend tests, two launcher integration tests, 14 ML tests, the production build, all 11 distinct Playwright cases across fixture and model profiles, the native C++ policy test and Wokwi circuit lint. The battery-only browser rerun used a verified sharp prismatic sample for the hold case after its earlier input quarantined. Circuit lint emitted the existing DevKitC v4 notice. The experimental model remains local.

## V0.5 interface polish · 2026-11-28

- Centered landing content, page headings, progress, intake panels and primary actions. Simplified landing and inspection copy, replaced dash placeholders with status text, and removed the header GitHub link and footer credit block.
- Passed the frontend production build and eight fixture and loopback browser cases. The three model-dependent cases were skipped in this visual follow-up. Checked centering and overflow at 1440, 768 and 375 px and reviewed desktop and mobile captures.
- Refined the alignment after visual review. The landing hero, key actions and progress stay centered. Forms and inspection content read from the left within centered containers. Removed the secondary Technology navigation across all routes. The build and eight fixture browser cases passed. Checked 1440, 768 and 375 px layouts. The three model cases were outside this layout check.
- Simplified the chute to a flat, solid-background diagram and increased type for key controls. Hid the page scrollbar and verified keyboard scrolling and narrow layouts from 320 to 1440 px. The production build and five focused browser cases passed.

## V0.5 guided demonstration · 2026-11-28

- Replaced the one-page console with a landing story and a guided inspection from upload or diagnostic scenario through analysis, decision, sorting and report. History, CSV and technical pages have separate navigation. [Walkthrough and screenshots](DEMO.md#v05-guided-demonstration)
- Verified the frozen seven-class ONNX hash and graph, and ran all ten functional ML cases. The vape image produced no detections. The out-of-scope prismatic cell was predicted as pouch. Both routes were conservative. Experimental uploads never requested recycling. [ML cases](../ml/evidence/v05-diagnostic-matrix.json)
- Passed 60 backend tests, 14 ML tests, the production build, 11 browser cases across fixture and model profiles, the native policy test, and CLI circuit lint. Three model cases were skipped in the fixture run and passed in their model-enabled invocations. Offline startup and SQLite restart persisted results. The local lab passed ten checks.
- A bounded live Wokwi run verified boot, authentication, actual servo movement during a genuine battery inspection and its matched receipt in the report and SQLite. Four attempts occupied approximately 11 minutes. The hold upload was recorded, with connected dispatch unexecuted after a readiness timeout. The last attempt hit a gateway 503. The remaining connected matrix cases, CLI simulation and physical bench were unexecuted. [Hardware matrix](../wokwi/PyroGate/evidence/v05-guided-verification.md)
- The source-only UI prerelease excludes model weights. Physical deployment, independent model qualification and redistribution rights remain open.


## Focused three-class demonstration · 2026-11-28

- Scoped the MVP to cylindrical lithium-ion cells, pouch batteries and metal cans. The console now shows MVP classes and the experimental graph's full outputs. Live images stay at quarantine or hold. The previous seven-class and battery-only profiles continue to load. [ADR-019](DECISION_LOG.md#adr-019--focused-three-class-demonstration-and-qualification)
- Verified the battery core, source image hashes and frozen reservations. The focused training inventory lacks admitted can boxes, hard negatives, genuine mixed scenes and a fresh independent evaluation roster. No dedicated head was trained. The frozen checkpoint's provenance still blocks weight redistribution. [Focused profile](../ml/FOCUSED_DATA_PROFILE.md)
- The seven-class graph reproduced byte for byte and passed full ONNX checks and native parity on 14 validation photos. Fresh adapter timing was 22.09 ms P50 and 25.64 ms P95. Real upload probes recorded 174 quarantines, 173 holds and zero recycle commands across 347 diagnostic requests. A mismatched digest and a corrupt graph with a matching digest both left the service live, model readiness at HTTP 503 and uploads at 90° hold. [Diagnostic evidence](../ml/evidence/focused-baseline.json)
- **Passed** 56 backend tests including connected transport contracts, SQLite, and the virtual-to-native controller trace. Passed 14 ML tests, frontend production build, eight fixture and loopback Playwright cases, two battery-only upload cases, and one seven-class ONNX dispatch through the Virtual Hardware Lab. The native C++ policy binary and Wokwi circuit lint passed. Lint emitted the existing DevKitC v4 notice. The default launcher started with package indexes disabled. The offline restart recovered the latest SQLite record and its hashes. Both model-enabled browser invocations used offline startup.
- **Failed** The first Wokwi lint invocation used the repository root and failed to locate the diagram. It passed from the canonical circuit directory. There were no final regression failures. **Skipped** Three model-dependent browser cases in the fixture invocation passed in the corresponding model-enabled invocations.
- **Unexecuted** Dedicated model training, fresh independent qualification, ground-truthed mixed and occluded scenes, a new connected Wokwi session, Wokwi CLI simulation, firmware recompilation and physical hardware testing. This change only extended capability reporting. Prior live ESP32, reboot and watchdog evidence remains applicable to the existing dispatch and firmware. [Connected verification](../wokwi/PyroGate/evidence/connected-verification.md)

## V0.4 demonstration preview · 2026-11-28

- Added `start.ps1 -Offline` for use after dependency setup. The default launcher started with package indexes disabled. An offline restart on the same database retained the latest inspection and its hash-linked record. [Judge walkthrough](DEMO.md#current-judge-walkthrough)
- The console explains the historical seven-class detector results and limits. The Virtual Hardware Lab mode stays selected while the controller opens or handles a control request. Operators can download up to 1,000 recent inspections as a source-aware CSV. [Operator workflow](../README.md#walk-through-an-inspection)
- Passed 55 backend tests, 14 ML tests, the frontend production build, eight fixture/loopback Playwright cases, two real battery-only upload cases and one seven-class ONNX upload through the Virtual Hardware Lab. The fixture invocation skipped three model profiles, which passed in their appropriate model-enabled invocations. The native C++ controller test and Wokwi circuit lint passed with the existing DevKitC notice. No final suite failures.
- Firmware, actuator policy and connected transport were outside the runtime changes. This milestone used the prior connected ESP32, watchdog, E-stop and reboot evidence alongside the new backend, browser and native contract regressions. A live Wokwi rerun, fresh firmware builds, CLI simulation, the physical bench and external model qualification were unexecuted. [Connected verification](../wokwi/PyroGate/evidence/connected-verification.md)
- Two CC0 photographs were retrieved but the training and evaluation pool remained frozen. The Bangladesh prep script now produces review records with correct publisher attribution and unresolved material and grouping flags. Run 3 remains deferred. [Autonomous dataset review](../ml/DATA_ACQUISITION.md#bounded-autonomous-review--2026-11-28)
- The pretrained comparison covered all 794 validation images. OWLv2 improved vape and powerbank recall at selected operating points. The best measured CPU pair for either candidate was still 2,674.75 ms P95, beyond the 150 ms budget. Both auxiliary models remain benchmark-only. The application still uses the frozen local YOLOX profile when authorized weights are installed. [Pretrained comparison](../ml/PRETRAINED_BENCHMARK.md)
- This milestone is eligible for the [source-only demo preview](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.4.0-demo.1). V0.2 and V0.3 remain pending independent model and rights qualification.

## V0.2 and V0.3 release qualification · 2026-11-28

- Connected ESP32 reboot passed in browser Wokwi over certificate-verified HTTPS. The new boot registered at 90° with command sequence zero and no pending command. The retired boot's poll returned HTTP 409. The expired recycle was unavailable to the new boot. A fresh hold fixture produced a matching acknowledgement, current dashboard telemetry and a matching SQLite event. [Reboot evidence](../wokwi/PyroGate/evidence/connected-verification.md#connected-esp32-reboot--2026-11-28)
- Run 2 epoch 3 stays frozen and experimental. The graph passed a full ONNX check and matched the registered SHA-256. The Run 1 and Run 2 training evidence, holdout manifests and reservations verified against local artifacts. The historical holdout was excluded from development decisions. [Freeze check](../ml/EXPERIMENT_RESULTS.md#release-follow-up--2026-11-28)
- The provenance review confirmed the source record for the Bangladesh archive and found conflicting historical manifest attribution. Original Drinking Waste image rights and material labels still need a verified join to the mirror. Commons retains file-level author and license summaries. Physical independence, PET material, genuine mixed scenes and model distribution remain unresolved. No new photos or specimens were admitted and Run 3 was deferred. [Source review](../ml/SEVEN_CLASS_DATA_READINESS.md#5-release-qualification-follow-up--2026-11-28) · [Acquisition handoff](../ml/DATA_ACQUISITION.md#release-intake-handoff--2026-11-28)
- The focused check passed nine device API tests, 14 ML tests, native C++ controller tests, the connected ESP32 build, and the browser reboot rerun. An initial reboot attempt missed the brief post-reboot quarantine angle in dashboard telemetry. Initial pytest invocations used the wrong working directory or incomplete dependency paths and failed at collection. Both targeted suites passed with the correct environments. The final focused suites recorded zero skipped tests. The full regression, standalone build, Wokwi CLI scenario, physical bench and fresh external inference were unexecuted in this follow-up. Earlier regression results remain recorded below.
- V0.2 and V0.3 remain unpublished. The detector continues to support experimental quarantine or hold. The existing stable and source-only preview releases remain available.

## Integrated demonstration checkpoint

**Date** 2026-11-28 · **Branch** `main`

- The 45-epoch Run 1 and eight-epoch Run 2 are preserved. Run 2 epoch 3 produced the selected experimental ONNX artifact. A frozen internal holdout scored 87.78% hazard localization recall and 22.80 ms CPU P95. Vape recall was 15.79% and powerbank recall was 20.00%. PET provenance, genuine mixed holdout coverage, physical specimen independence and redistribution rights remain open. [Holdout report](../ml/INDEPENDENT_EVALUATION.md#seven-class-model--frozen-internal-holdout)
- A real image upload actuated Wokwi through the authenticated ESP32, with matching command, acknowledgement, dashboard telemetry and SQLite event. The live run also verified uncertain and mixed uploads, safe holds, E-stop, watchdog, relay recovery and API restart without a model. [Connected evidence](../wokwi/PyroGate/evidence/connected-verification.md#live-onnx-upload-verification--2026-11-28)
- The Virtual Hardware Lab demonstrates 0°, 90° and 180° routes with simulated ultrasonic distance, E-stop, watchdog, OLED, buzzer and persistent events. The connected ESP32 and virtual controller have distinct sessions and telemetry sources. [Desktop](../docs/screenshots/archive/virtual-lab-desktop.png) · [375 px mobile](../docs/screenshots/archive/virtual-lab-mobile.png) · [Physical bench plan](PHYSICAL_HARDWARE_DEPLOYMENT.md)
- A fresh GitHub checkout installed Python and frontend dependencies through `.\start.ps1`. Backend regression passed 54 tests, including the native trace comparison, and ML regression passed 14 tests. The actual local checkout built the frontend and both ESP32 profiles. Native policy tests and circuit lint passed. Browser tests passed seven fixture/offline cases, two separate frozen battery-only upload cases, and one seven-class ONNX upload through the live local lab. Three model-dependent cases were skipped during the fixture-only invocation and passed in their matching model configurations. The offline browser test blocked all non-loopback requests, and the model-enabled launcher ran with pip indexing and npm network fetches disabled after dependency setup.
- The new seven-class trainer resumed a separate one-step smoke checkpoint from epoch 1 to epoch 2. The original Run 1 process exit status was unavailable, with completion corroborated by the final checkpoint and log. Run 2 and the final Wokwi acceptance harness exited 0. Separate probes verified a 90° hold for a checksum mismatch and a corrupt graph with a matching metadata checksum. Wokwi CLI simulation and physical bench validation remain unexecuted.
- V0.1 remains the latest stable release at `264169f`. V0.2 and V0.3 remain gated by the experimental model and unresolved provenance and distribution requirements. The offline lab is published as the source-only `v0.1.1-virtual-lab` preview at `3a22bc4`. [Preview release](https://github.com/SanTiwari07/PyroGate/releases/tag/v0.1.1-virtual-lab)

## Seven-class development checkpoint

- Run 1 completed all 45 epochs and saved two checkpoints with optimizer state. Epoch 40 led validation mAP50–95 at 42.32%. Epoch 45 detected 1/20 vape boxes and 3/15 powerbank boxes. The original process exit code was unavailable. [Validation history and hashes](../ml/evidence/seven-class-run1.json)
- The validation sweep and source audit leave the model experimental. The Bangladesh Plastic Bottle label covers multiple container types, and several source grouping IDs are visual proxies. Held-out measurements cannot establish physical specimen independence from those IDs. [Data audit](../ml/SEVEN_CLASS_DATA_READINESS.md#4-release-provenance-audit)
- Balanced fine-tuning began from epoch 45 in a separate run. The 0.55 safety threshold stays unchanged and experimental live uploads can only quarantine or hold.
- Backend regression passed 49 tests. The ML importer and evaluation suites passed 14 tests. The frontend production build passed.

## Consolidated repository baseline (`main`)

**Date** 2026-11-28 · **Branch** `main` (consolidated from `codex/pyrogate-v0.1`, `codex/pyrogate-v0.2`, `codex/pyrogate-v0.3-hardware`)

- **V0.1 (`v0.1.0`)**: Published functional prototype. Verified backend, frontend, SQLite WAL ledger, browser Digital Twin, `.\start.ps1`, and standalone Wokwi simulation.
- **V0.2 at consolidation**: YOLOX-nano training/export, the frozen E2 baseline and the seven-class importer were available. The subsequent seven-class results are in the integrated demonstration checkpoint.
- **V0.3 at consolidation**: Live Wokwi fixture communication was verified. Subsequent AI dispatch is recorded above. [Live evidence](../wokwi/PyroGate/evidence/connected-verification.md)

## V0.3 hardware development

**Date** 2026-11-28 · **Historical branch** `codex/pyrogate-v0.3-hardware` (merged into `main`) · **Base** `bda9850` (V0.2)

- Implemented the authenticated fixture command broker, device-only HTTPS ingress, opt-in ESP32 Wi-Fi transport, and separate Connected Wokwi telemetry panel. [Runbook](../wokwi/PyroGate/README.md#connected-wokwi-development)
- Passed 43 backend tests, eight browser tests across fixture and frozen E2 configurations, the frontend build, both ESP32 builds, native C++ controller tests, and Wokwi circuit lint. Reverified standalone serial routes and connected-mode watchdog, E-stop and explicit reset in Wokwi.
- **Live integration remains blocked.** Both PyroGate and Wokwi's reference sketch reported a failure opening the public `wss://netwi.wokwi.com/` gateway. The verified HTTPS relay received no ESP32 telemetry and the console showed disconnected. The CLI run also requires a Wokwi CI token. [Test evidence and resumption](../wokwi/PyroGate/evidence/connected-verification.md)

## V0.2 development

**Date** 2026-11-28 · **Historical branch** `codex/pyrogate-v0.2` (merged into `main`) · **Base** `264169f` (`v0.1.0`).

- Preserved the local sketch move. Both firmware source files are byte-identical to V0.1 and now live in `wokwi/PyroGate/sketch/`. The build compiles the sketch in place and writes the `.bin` and `.elf` expected by `wokwi.toml`.
- ESP32 core 3.3.12 compiled successfully (337,871 bytes of flash and 24,744 bytes of static RAM). The C++17 policy test passed with warnings treated as errors. Wokwi CLI 0.29.1 lint passed with the existing DevKitC v4 informational note. The public simulator URL returned HTTP 200.
- Selected YOLOX-nano at upstream revision `6ddff48` after checking its Apache-2.0 license. The first run will use random initialization. [ADR-007](DECISION_LOG.md#adr-007-object-detector-architecture--open-source-license-alignment)
- Verified CUDA forward, backward, and optimizer operations on the RTX 5060 Laptop GPU (compute capability 12.0, 8,151 MiB, NVIDIA driver 621.01) using Python 3.12.10 and PyTorch 2.11.0+cu128. The pinned YOLOX trainer imported successfully and `pip check` passed. The local environment reused the exact preinstalled CUDA wheels. [ML setup](../ml/README.md)
- Acquired and audited CC BY 4.0 RecyBat24 v3 originals (2,828 JPEGs and 2,871 boxes). The upstream split leaks 57 pouch specimens. TACO annotations were acquired for review. Vape and powerbank exports require authenticated access, and rights and grouping remain unverified for those exports and the recyclable subset. [Source audit](DATASET.md#7-v02-acquisition-audit--2026-11-28)
- Regression passed 31 backend tests, five Playwright tests against an isolated SQLite database, and the frontend production build. Existing services answered both `/livez` checks with HTTP 200 and `/healthz` with HTTP 503. The launcher identified the existing PyroGate listener on 8000 and started a separate API and dashboard successfully on 8180 and 5183.

**Experimental battery detector.** Created and revalidated an original-image split with 62 train, 13 validation and 13 held-out specimens. The GPU smoke test completed 8 optimizer steps and full validation. Mean loss was 90.50, peak allocated CUDA memory 1,971.9 MiB, and validation mAP50 was 0.0 for this eight-step checkpoint. Training and export are separate from the seven-class release, which still requires verified coverage. [ADR-011](DECISION_LOG.md#adr-011--experimental-battery-only-detector)

### PyroGate V0.2 Experimental Battery Detector

- Completed eight local GPU epochs with 188 optimizer steps per epoch. Mean training loss fell from 79.04 to 13.06. Validation selected epoch 8 at mAP50 3.12% and mAP50–95 0.52%. A separate smoke-test checkpoint resumed at epoch 2 and produced a new checkpoint and validation report.
- Exported pyrogate-battery-alpha-e8-a3acae2a to ONNX (3,728,479 bytes). PyTorch and ONNX matched on 12 validation images and two retained detections. Maximum retained-box difference was 0.00763 px and maximum confidence difference was 0.0000105.
- Held-out evaluation covered 329 images, 13 specimens, and 344 labeled batteries. At confidence 0.55 and IoU 0.50, hazard localization recall was 0%, with 344 missed boxes and 34 false positives. mAP50 was 3.57% and mAP50–95 was 0.63%. Warmed two-thread CPU P95 was 32.86 ms for preprocessing, inference and NMS. [Metrics and confusion matrix](../ml/battery-v1-evaluation.json)
- The export and checkpoints are local. The two-class model remains experimental and below the hazard-recall target. The seven-class release still needs verified vape, powerbank, and recyclable data. No prerelease was published. Resume the existing standalone run and review validation before using a fresh holdout for release evaluation. [ML commands](../ml/README.md)
- Verified live ONNX requests through FastAPI and the browser. A validation upload produced two real boxes and an uncertain quarantine at 0°, and a second upload held at 90° with no detections. The console displayed measured inference time. An out-of-scope prismatic image held at 90° despite two low-confidence pouch predictions. Such misclassifications remain possible. Regression passed 37 backend tests, five baseline browser cases, two live-inference browser cases, and the frontend build. The one-command launcher started both services on alternate ports with and without an ONNX model.

### Experimental detector recovery

- Controlled diagnostics identified excessive gradient clipping as a training bottleneck. Data, preprocessing, and deterministic evaluation checks passed. E1 recovered its checkpoint and reached 96% localization recall on its own 24 training images.
- E2 trained for eight epochs from random initialization with unchanged LR and unclipped SGD. At confidence 0.55 and IoU 0.50, the verified ONNX export reached 96.66% recall on the 13-specimen validation split, up from E0's 0.30% validation recall. It had 11 misses, one false positive, 99.85% mAP50, 61.52% mAP50–95 and 22.83 ms CPU P95. Native and ONNX outputs matched on 12 validation images. FastAPI quarantined real validation uploads from both classes. Historical held-out results remain preserved and the new model remains local and unpublished. [Recovery results](../ml/EXPERIMENT_RESULTS.md)

### Independent model validation

- Froze E2 checkpoint and ONNX SHA-256, preregistered external cohorts, and verified all artifact hashes after inference. E2 reached 89.24% localization recall and 23.45 ms CPU P95 on the original 13-specimen test, with 50.67% cylindrical class recall. The separate CERBEA terminal-view cohort had zero localized batteries across 42 independent cylindrical specimens. RealWaste packaging quarantined on all 20 reviewed negatives. [Protocol and results](../ml/INDEPENDENT_EVALUATION.md)
- Kept the experimental prerelease unpublished. Added a reviewed-source COCO importer for the seven-class pipeline. Authorized vape/powerbank exports, verified recyclable annotations and groups, and a fresh external pouch cohort remain open. [Acquisition handoff](../ml/DATA_ACQUISITION.md)
- Regression passed 37 backend tests, seven browser tests, 11 ML tests, and the frontend build. Frozen E2 upload decisions and SQLite records were verified. A truncated graph produced a 90° hold. The launcher and standalone Wokwi link remain available.

### Dataset V2 recovery

- Pushed the reviewed intake evidence in `a286616`. The screening audit accepted 284 candidate images across two conservative capture blocks. CERBEA contributed 89 end-on images and boxes from 45 distinct 18650 cells outside the reserved IDs. RealWaste contributed 195 visually battery-free candidate views from 237 verified originals, including 51 beverage-can and 30 food-can views. RealWaste item and capture IDs remain unknown. Both publisher records list CC BY 4.0. [Composition and checksums](../ml/evidence/v2-composition.json)
- E4 remains gated. The added battery data covers one bench and one view family. External pouch, side and oblique cylindrical views, mixed hazard scenes, independently grouped negatives and a fresh holdout are still required. Vape, powerbank, PET bottle, metal can, and paper/cardboard still lack reviewed, grouped seven-class boxes. [Acquisition and validation commands](../ml/DATA_ACQUISITION.md#dataset-v2-acquisition-and-review)
- Verified eight frozen E2 hashes and six reserved manifests, including image and annotation checksums. Nine importer tests, five evaluation tests and 37 backend tests passed. The V2 composition reproduced byte for byte in a second audit. E4 has no training, smoke, checkpoint recovery, or evaluation results. [Experiment record](../ml/EXPERIMENT_RESULTS.md#e4-dataset-v2-readiness)

## V0.1 release checkpoint

**Date** 2026-11-28 · **Branch** `codex/pyrogate-v0.1` · **Milestone** V0.1 release baseline verified.

[Launch Interactive Wokwi Simulation](https://wokwi.com/projects/481904698586963969) · The shared project opens without signing in. Wokwi builds and runs the ESP32 firmware independently of the dashboard.

### Implemented and verified

- FastAPI with multipart validation, OpenCV blur check, detector interface, labeled fixtures, deterministic decisions, and fail-closed model behavior.
- SQLite WAL event ledger with SHA-256 links, source-aware history, and recorded counts. A clean, hazard, and blur run persisted through termination and restart of the Uvicorn process. All three event IDs and counts matched after restart.
- React/Vite console with image preview, scenario controls, history, metrics, and an SVG chute using actual API responses. A lost connection clears the prior route and holds at 90°. Verified in Edge at desktop and 375 px widths. [Desktop evidence](../docs/screenshots/archive/console-desktop.png) · [Mobile evidence](../docs/screenshots/archive/console-mobile.png)
- ESP32 circuit and policy in `wokwi/PyroGate/`. Arduino CLI 1.6.0 with ESP32 cores 3.3.0 and 3.3.12 compiled successfully. The 3.3.12 ELF also passed a browser rerun of boot, detection, recycle, watchdog, and quarantine. The simulator exercised eight standalone scenarios. Wokwi CLI 0.29.1 lint passed with an informational note for the DevKitC v4 part. [Wokwi evidence](../wokwi/PyroGate/evidence/browser-verification.md)
- The release regression passed 31 backend tests and five Playwright tests, including the dashboard link to the official Wokwi project. TypeScript and Vite production build, ESP32 core 3.3.12 compilation, and Wokwi lint passed. The prior native C++ policy test verified the exact watchdog boundary and millisecond counter rollover.

### Run and resume

Run from the repository root with Python, Node.js, and npm installed. See the [README](../README.md).

```powershell
.\start.ps1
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

### Open and deferred

- No blocking browser or API defect identified in the executed suite. The Python test runner emitted a Starlette/AnyIO alias deprecation warning. ESP32 core/library compilation emitted third-party warnings.
- Automated Wokwi scenario execution requires `WOKWI_CLI_TOKEN`. Audible buzzer output was not independently measured. ESP32/dashboard synchronization remains deferred.
- V0.1 is a deterministic prototype with fixture-based inspections. Training, inference, and model benchmarks are outside this release. Review/export and cloud deployment remain open.
- The public Devpost rules resolved the Theme Track rubric weights. Wokwi-only eligibility, account registration, and sponsor conditions still require confirmation. [Official Devpost rules](https://arbiter-hacks-v1.devpost.com/rules)

**Release scope** Keep the test fixtures visibly labeled and use inert demonstration objects. Record future requirements before changing the inspection or actuator contracts.
