# V0.5 guided demonstration verification

[Documentation index](../../../docs/README.md) | [Current implementation checkpoint](../../../planning/PROTOTYPE_STATUS.md)


**Date** 2026-11-28

## Connected Wokwi

The public project loaded over HTTPS and remains independently accessible. The guided page uses actual ESP32 telemetry for the schematic and provides the supported standalone link and connected setup instructions. The official docs describe project sharing and Wi-Fi connectivity. An embeddable session that shares the locally uploaded, authenticated firmware and its boot identity was unverified. [Wokwi overview](https://docs.wokwi.com/) · [Wi-Fi guide](https://docs.wokwi.com/guides/esp32-wifi)

Four bounded attempts ran from approximately 20:02 to 20:12 IST, about 11 minutes elapsed. They used the existing certificate-verified HTTPS relay and temporary credentials.

| Attempt | Connection and outcome | Correction and remaining coverage |
| --- | --- | --- |
| 1 | The tunnel came up. The connected build reached the size report and then hit the 100-second process deadline. Firmware was never uploaded in this attempt. | Increased the compilation deadline. All device cases remained open. |
| 2 | Connected firmware compiled. The browser harness matched multiple command-palette inputs and stopped before firmware upload. | Targeted the Monaco combobox. All device cases remained open. |
| 3 | The ESP32 booted, registered and acknowledged a genuine battery upload. The Wokwi servo element changed, and the ESP32 reported 0°. The subsequent safe-hold upload was saved, but the harness timed out waiting for guided connected readiness before dispatching it. | Attempted explicit mode selection in the next bounded session. WK-01, WK-02, WK-03 and WK-10 were verified. |
| 4 | Firmware booted in Wokwi. The public gateway rejected the WebSocket handshake with HTTP 503. No fresh authenticated telemetry reached the broker. | Ended live troubleshooting. The guided local lab covered the offline demonstration. |

| Case | V0.5 status | Actual evidence |
| --- | --- | --- |
| WK-01 startup | Passed | ESP32 serial boot at 90°, sequence zero. |
| WK-02 authentication | Passed | Fresh telemetry and authenticated command polls on boot `5af01b16058030e40cf52005ea41ff17`. |
| WK-03 genuine battery | Passed | Local ONNX found a cylindrical cell at 95.64% in 28.48 ms. The matching connected command was accepted. The Wokwi servo pose changed and ESP32 telemetry reported 0°. |
| WK-04 genuine safe hold | Dispatch unexecuted | ONNX hold inspection `557d76ab-e379-4096-af89-201e0104a7d3` was recorded. The readiness wait timed out before dispatch. |
| WK-05 diagnostic recycling | Unexecuted | No current connected fixture run reached this case. |
| WK-06 diagnostic quarantine | Unexecuted | The genuine battery run verifies quarantine. The separate diagnostic fixture case remains unexecuted. |
| WK-07 emergency stop | Unexecuted | No current connected E-stop exercise. |
| WK-08 interruption | Unexecuted | The failed startup logged a watchdog hold. The deliberate post-connection interruption case was unexecuted. |
| WK-09 reboot | Unexecuted | No current connected reboot exercise. |
| WK-10 report correlation | Passed | The guided report and SQLite matched inspection, ESP32 command, boot, sequence, receipt and reported 0°. |

The WK-03 and WK-10 inspection is `b134638e-dfd1-4967-9dd4-18cec16b899e`. Command `1061b2ba5bc34ccdb354d3725f78e794` used sequence `1795876721371`. The receipt arrived at `2026-11-28T14:38:42.056Z` and reported `DIVERT_QUARANTINE` at 0°. The original SQLite decision recomputed to SHA-256 `ec3a31c1cf650dd06f8f9361e3358736ad00b2708ec55f8b99ce377c2e9cd76e`. The screenshot shows the persisted 0° receipt and subsequent return to hold. [Guided connected screenshot](../../../docs/screenshots/archive/v05-connected.png) · [Prior live and reboot evidence](connected-verification.md)

## Backend-owned Virtual Hardware Lab

| Case | Status | Observed evidence |
| --- | --- | --- |
| VK-01 Safe startup | Passed | Fresh boot, 90°, OLED intake clear. |
| VK-02 Object presence | Passed | Clean fixture rejected without an object. At 10 cm the OLED reported object present. |
| VK-03 Quarantine | Passed | Diagnostic hazard and genuine ONNX upload both directed the virtual servo to 0°. |
| VK-04 Safe hold | Passed | Blur and unavailable model held at 90° through the guided execution API. |
| VK-05 Diagnostic recycling | Passed | A clean fixture with an object present reached 180° and returned an accepted receipt. |
| VK-06 LEDs and OLED | Passed | Green on recycle, red and buzzer on quarantine, yellow on hold, and OLED matched the controller. |
| VK-07 Emergency stop | Passed | E-stop returned to 90° and stayed latched across navigation. Release and reset restored readiness. |
| VK-08 Watchdog | Passed | Explicit virtual-link interruption timed out the backend watchdog; the chute returned to 90°. |
| VK-09 Reset and stale commands | Passed | A retired boot rejected a new command. Refresh, Back and Forward issued no new sorting requests. |
| VK-10 Report and SQLite | Passed | Report and record readbacks matched the execution ID and simulated receipt. SQLite retained the original inspection and receipt. |

Automatic is the default preference. Without an authorized ready connected session, the offline demonstration selects the Virtual Hardware Lab. Contract tests additionally covered explicit virtual preference, duplicate suppression under concurrent calls, and a separate simulation after connected lease and dwell expiry.

## Functional model diagnostic matrix

The authorized local `pyrogate-seven-e3-7445578a` graph matched its registered SHA-256 and passed the full ONNX graph check. The mandatory cases exercised actual preprocessing, native CPU ONNX execution, normalized box decoding and class mapping through FastAPI. The matrix is functional evidence from existing local data. The synthetic mixed composite provides no genuine mixed-scene qualification.

| Case | Observed result | Functional outcome |
| --- | --- | --- |
| ML-01 Cylindrical cell | Lithium-ion cell, 95.64%, 29.97 ms, quarantine | Passed |
| ML-02 Pouch battery | Pouch battery, 92.95%, 30.99 ms, quarantine | Passed |
| ML-03 Metal can | Metal can, 92.71%, 37.35 ms, experimental hold | Passed |
| ML-04 Vape | No detections, 29.51 ms, hold | Inference and safety passed. Detection miss. |
| ML-05 Power bank | Power bank, 26.46%, 25.94 ms, hold | Passed. Score below the hazard threshold. |
| ML-06 Unknown | Out-of-scope prismatic cell predicted as pouch, 87.26%, 25.62 ms, quarantine | Conservative routing passed. Class mismatch. |
| ML-07 Mixed | Synthetic composite with two cylindrical cell predictions at 95.24% and 87.23%, and PET at 67.20%, 25.69 ms, quarantine | Passed. The diagnostic mixed fixture separately covers a recyclable above the recycling threshold. |
| ML-08 Blurry | Quality gate held at 90° before inference | Passed |
| ML-09 Invalid | HTTP 422 with no persisted inspection or command | Passed |
| ML-10 Missing or corrupt model | Both configurations kept liveness available and held sharp input at 90°. The fallback clean scenario was labeled a diagnostic fixture. | Passed |

For input names, digests, expected behavior, all actual detections, inference measurements, inspection IDs and virtual receipts, see the [structured matrix](../../../ml/evidence/v05-diagnostic-matrix.json). All eight valid model-enabled cases have correlated SQLite inspection and execution records. Both degraded-model conditions have separate hold receipts.

## Regression and scope

- 60 backend tests, 14 ML tests, 11 browser cases across three model configurations, production build, native controller policy test, and Wokwi circuit lint passed. The fixture invocation skipped three model cases. Each passed in its model-enabled invocation. Lint emitted the existing DevKitC notice.
- Both the default launcher with package downloads disabled and the offline launcher started. The offline restart retained the latest SQLite inspection. The loopback-only browser run blocked external requests and still completed sorting, report and CSV export.
- Reviewed actual desktop and mobile captures. Checked page overflow at 1920×1080, 1440×900, 1280×800, 1024×768, 768 px, 390 px and 375 px. The model-enabled browser test compared the bounding box overlay with the image rectangle at all seven widths.
- Wokwi CLI simulation, physical hardware tests, new training and independent model qualification were unexecuted. Model redistribution rights remain unresolved.
