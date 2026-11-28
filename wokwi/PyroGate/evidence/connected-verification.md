# Connected Wokwi verification · 2026-11-28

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
