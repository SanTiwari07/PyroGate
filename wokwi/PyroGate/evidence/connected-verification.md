# Connected Wokwi verification · 2026-11-28

[Documentation index](../../../docs/README.md) | [Current implementation checkpoint](../../../planning/PROTOTYPE_STATUS.md)


**Base** `6a3e9f5` · **Firmware fixes** `sketch/connected_transport.h`, `sketch/sketch.ino`

## Live verification results

- **Gateway resolution:** Wokwi's public gateway (`wss://netwi.wokwi.com/?u=anonymous&p=481904698586963969`, `WiFi proxy netwi-1.2.3`) connected successfully in browser runs (`WIFIOK` ~2.9–3.4s, `NTPOK` ~5.4–6.9s).
- **Firmware transport fix:** Earlier failures were caused by Core-0 `IDLE0` task-watchdog starvation during the emulated mbedTLS handshake, a 100% CPU busy-loop in `loop()`, 2s/1.2s timeouts shorter than the ~7–11s initial TLS handshake over the proxy, and lack of HTTP/1.1 keep-alive reuse (`516 ms` on reused requests vs ~11s per fresh handshake). Moving `device-https` to Core 1, adding a 5 ms loop yield, enabling `http.setReuse(true)`, setting 15s timeouts, and pinning the tunnel's issuing intermediate CA (`Amazon RSA 2048 S22` for `*.app.lhr.life`, or `WE1` for `*.trycloudflare.com`) resolved live HTTPS communication.
- **Verified live session (`https://e460f8b418729c.app.lhr.life` -> loopback relay `8874` -> FastAPI `8180` -> Vite `5183`):**
  - Operator console transitioned to **Connected** and displayed **Reported distance: 10.1 cm** after setting Wokwi's virtual HC-SR04 slider to `10 cm`.
  - **Recycle (`clean`):** ESP32 executed `ALLOW_RECYCLE` (`180°`, Wokwi servo SVG `rotate(178)`), returned `ACCEPTED`, console displayed `180°` and `accepted`, and returned safely to `RESCAN_HOLD` (`90°`) on dwell expiry.
  - **Quarantine (`hazard`):** ESP32 executed `DIVERT_QUARANTINE` (`0°`, Wokwi servo SVG `rotate(0)`, red LED + buzzer + OLED), returned `ACCEPTED`, console displayed `0°` and `accepted`.
  - **Hold (`blur`):** ESP32 executed `RESCAN_HOLD` (`90°`, Wokwi servo SVG `rotate(87)`), returned `ACCEPTED`, console displayed `90°` and `accepted`.
  - **Virtual E-stop & recovery:** Pressing `E-STOP` latched `EMERGENCY_STOP` (`90°`). A subsequent `clean` command returned `ESTOP_ACTIVE_REJECTED` at `90°`. Sending `X` in Wokwi Serial Monitor cleared the latch to `IDLE` (`90°`), and a fresh `clean` actuated `ALLOW_RECYCLE` (`180°`, `ACCEPTED`).
  - **Disconnect & reconnect recovery:** Stopping the loopback relay triggered `WATCHDOG_TIMEOUT` (`COMM_FAULT_SAFE`, `90°`) and flipped the console to **Disconnected**. Restarting the relay recovered the ESP32 to `IDLE` (`90°`), reconnected the console, and accepted a fresh `hazard` (`0°`, `ACCEPTED`) command.
- **Evidence screenshots:** [Connected console during 180° recycle](connected-console-recycle.png) · [Connected Wokwi during 0° quarantine](connected-wokwi-quarantine.png).
- **Standalone & CLI limits:** Public project `481904698586963969` remains untouched as the standalone simulator. `wokwi-cli` simulation execution still requires `WOKWI_CLI_TOKEN`; `wokwi-cli lint` passes without a token.

## Browser observations

The connected firmware detected an object at about 10 cm and held at 90° after the watchdog fired. The virtual button latched E-stop. Serial `R` was rejected in connected mode. After the button was released, Serial `X` returned the output to idle at 90°. The watchdog re-armed and timed out again. Representative serial lines follow.

```jsonl
{"event":"DROP_DETECTED","mode":"CONNECTED_WOKWI","state":"IDLE","servo_deg":90,"estop":false,"last_cmd_seq":0,"distance_cm":10.06897}
{"event":"WATCHDOG_TIMEOUT","mode":"CONNECTED_WOKWI","state":"COMM_FAULT_SAFE","servo_deg":90,"estop":false,"last_cmd_seq":0,"distance_cm":10.12069}
{"event":"ESTOP_TRIGGERED","mode":"CONNECTED_WOKWI","state":"EMERGENCY_STOP","servo_deg":90,"estop":true,"last_cmd_seq":0,"distance_cm":10.13793}
{"event":"INVALID_CMD","mode":"CONNECTED_WOKWI","state":"EMERGENCY_STOP","servo_deg":90,"estop":true,"last_cmd_seq":0,"distance_cm":10.15517}
{"event":"COMMAND_ACCEPTED","mode":"CONNECTED_WOKWI","state":"IDLE","servo_deg":90,"estop":false,"last_cmd_seq":0,"distance_cm":10.13793,"detail":"X"}
{"event":"WATCHDOG_TIMEOUT","mode":"CONNECTED_WOKWI","state":"COMM_FAULT_SAFE","servo_deg":90,"estop":false,"last_cmd_seq":0,"distance_cm":10.13793}
```

The rebuilt standalone ELF booted at 90°. With the virtual object near 10 cm, Serial `R`, `Q`, and `H` reported 180°, 0°, and 90°. Removing serial traffic after recycle produced the 90° watchdog state. Wokwi's **Restart the simulation** control reloaded the public standalone sketch after a connected ELF run. To restart a connected run, stop it and upload the connected ELF again.

## Regression

| Layer | Verified result |
| --- | --- |
| FastAPI | 43 pytest tests passed. Deterministic 180°/0°/90° fixtures, auth and input validation, missing and expired polls, one-time delivery, matched acknowledgements, stale telemetry, and both broker and device boot replacement exercised with test requests. |
| Dashboard | Production build passed. Five existing console tests and one new view test passed. The new view test stubs status responses. Both existing real ONNX browser cases passed separately with frozen local E2 and an isolated ledger. |
| ESP32 | Both ESP32 core 3.3.12 builds passed. Connected uses 1,099,583 bytes flash and 51,540 bytes static RAM. Standalone uses 338,075 bytes flash and 24,760 bytes static RAM. ESP32Servo emitted existing third-party warnings. |
| Controller | Native C++17 passed with warnings treated as errors. Covered missing object, malformed route/angle, unsupported, duplicate, out-of-order and expired commands, connected lease expiry, watchdog, E-stop interlock, and reset. |

Resume with the [connected runbook](../README.md#connected-wokwi-development). First check that the Wokwi NTP reference connects through the public gateway. Then load a new connected ELF with a fresh tunnel and temporary tokens. Run all three deterministic routes and verify the actual simulated servo, authenticated acknowledgement and telemetry, then disconnect and restart each side in turn.

## Live ONNX upload verification · 2026-11-28

The Connected Wokwi run used the experimental `pyrogate-seven-e3-7445578a` detector, certificate-verified ESP32 HTTPS over `Wokwi-GUEST`, and a temporary Cloudflare Quick Tunnel connected to the device-only loopback ingress. The public Wokwi project opened successfully. The connected ELF was uploaded for the browser session. The shared project remains the standalone firmware entry point.

| Upload | Source | Backend outcome | ESP32 report and acknowledgement |
| --- | --- | --- | --- |
| Cylindrical battery | RecyBat24 validation photograph | Li-ion cell at 95.64%, quarantine | 0°, accepted |
| Mixed hazard and recyclable | Training-only image composite | Hazard precedence, quarantine | 0°, accepted |
| Uncertain battery | RecyBat24 validation photograph | Uncertainty quarantine | 0°, accepted |
| Sharp frame with empty detections | Commons validation photograph | No object detected, hold | 90°, accepted |
| Low-quality frame | Generated flat test image | Blur quality hold | 90°, accepted |
| Unreadable file | Invalid bytes | HTTP 422 | No command issued |
| Real battery with API restarted without a model | RecyBat24 validation photograph | Model unavailable, hold | 90°, accepted |

Each delivered live command carried `LIVE_AI_UPLOAD`, matched its SQLite event and command sequence, and received a matching `ACCEPTED` with an ESP32 telemetry report. The quarantining battery case was inspection `ae1a6796-079a-47d3-a7f9-d6747a3148db`, command `a3f2af2bf37b4ec8a8e0783e9c3ad1af`, with a 0° Wokwi servo rendering and an accepted acknowledgement on the dashboard. The evidence includes the original input hashes, detection boxes, reported angles and serial events. The SQLite chain verified all 13 inspection records. [Observed commands and telemetry](connected-live-ai.json) · [Wokwi board capture](ai-upload-esp32-quarantine.png) · [Dashboard capture](ai-upload-connected-console.png)

The battery photo visible in the dashboard is `train_000061_13_1_1_cyl.jpg` from RecyBat24 v3 by Ximena Carolina Acaro Chacón, Fabrizio Lo Scudo, Gregorio Cappuccino and Carmine Dodaro. The console displays a detection overlay on the CC BY 4.0 photo. [Dataset and license](https://zenodo.org/records/15232653)

Fixture recycling, quarantine and hold reverified at 180°, 0° and 90°. The Wokwi E-stop moved an active recycle route to 90° and rejected a further recycle fixture. Release and Serial `X` restored idle. A fresh fixture recycled again. Stopping the relay caused an ESP32 watchdog timeout and disconnected status. Reopening it returned the controller to idle and a fresh quarantine command was accepted. Restarting the API with the model removed re-established telemetry and returned a real upload hold at 90°. The acceptance script exited 0.

A separate trial observed the connected ESP32 reject an expired recycle command at 90°. Wokwi's ordinary Restart control booted the public standalone firmware. Connected boot replacement was covered by backend tests, and the live connected reupload check remained incomplete after a temporary-header collision in the test harness. Native and API tests covered duplicate, stale, expired and malformed command cases.

Initial runs hit temporary tunnel setup failures and a browser Serial Monitor selector mismatch. The final rerun used a working tunnel and verified the recovery sequence above. Circuit lint returned only the existing DevKitC informational note. Wokwi CLI simulation was unexecuted because no CI token was available.

## Connected ESP32 reboot · 2026-11-28

**Passed in browser Wokwi.** The existing HTTPS transport used certificate verification, temporary credentials and the device-only Cloudflare relay. The harness compiled an isolated connected ELF, stopped the simulation and reuploaded the same ELF in the existing project.

1. Boot `226da57d2f9fd2a56b19e3fb5a20b2d7` registered and reported object presence at approximately 10 cm. The ESP32 moved to 180° and acknowledged recycle command `01d037283ba348908896dd59029a5ef6`, sequence `1795872903910`.
2. After reupload, boot `5571f9e8361ed68429f902f34b165b5f` registered with telemetry sequence 1, command sequence 0, a 90° watchdog-safe hold and an empty command and acknowledgement slot. The previous recycle lease had expired 17 seconds before that report. An authenticated poll with the old boot received HTTP 409. A poll with the new boot received HTTP 200 and `has_new_command: false`.
3. The ESP32 accepted a fresh hold fixture at 90°. Command `293a0f4fd04545148985c24a02ef2f48` and sequence `1795872923302` matched the acknowledgement. The dashboard showed the matching command ID, accepted acknowledgement and telemetry timestamp from the new boot. Both diagnostic fixture events matched SQLite records and their hash chain verified.

The first attempt also observed a new boot at 90° and confirmed no recycle replay. The ESP32 serial monitor showed an accepted 0° quarantine command after the restart. The browser harness missed the brief 0° telemetry before the lease returned the servo to 90°, so that attempt failed its observation assertion. The rerun used a fresh hold fixture and passed all reboot assertions with exit code 0. The connected build, nine focused backend tests and native controller tests passed. [Reboot evidence](connected-reboot.json)
