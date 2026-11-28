# Connected Wokwi verification · 2026-11-28

**Base** `bda9850` · **Broker** `204c044` · **Console** `74d1c53` · **Firmware** `b04e17b`

## Live boundary

- A temporary Cloudflare HTTPS tunnel reached the loopback relay and local FastAPI. A correctly authenticated poll with an unregistered boot returned 409. An anonymous poll returned 401. Public command submission returned 405 and public status returned 404. The local operator console showed **Disconnected**, empty reported fields, and a disabled fixture submission button.
- The locally compiled connected ELF booted in the public PyroGate circuit with **Upload Firmware and Start Simulation…**. The simulator displayed **WiFi Error: Connection to IoT Gateway wss://netwi.wokwi.com/ failed**. Wokwi's public ESP32 NTP reference example reported the same gateway failure. A direct host WebSocket connection attempt also failed to open within seven seconds. Neither browser run demonstrated a successful gateway connection. [Wokwi reference example](https://wokwi.com/projects/321525495180034642)
- The CLI run returned **Missing WOKWI_CLI_TOKEN environment variable**. Circuit lint succeeded with one informational note about the ESP32 DevKitC v4 part.
- FastAPI received zero reports from the ESP32. Connected command delivery, connected actuator motion, acknowledgements, live telemetry rendering, and interruption of an already established gateway link remain unverified.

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
