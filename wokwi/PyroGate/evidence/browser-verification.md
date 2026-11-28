# Wokwi browser verification

[Documentation index](../../../docs/README.md) | [Current implementation checkpoint](../../../planning/PROTOTYPE_STATUS.md)


Executed on 2026-11-28 using the ESP32 browser template, the repository circuit, and the ESP32 ELF built with Arduino CLI 1.6.0 and ESP32 core 3.3.0. The same sketch compiled with ESP32 core 3.3.12 and passed a browser rerun of boot, object detection, recycle, watchdog hold, and quarantine.

| Scenario | Observed |
| --- | --- |
| Idle | `BOOT` at `IDLE` / 90°. `R` rejected with `NO_OBJECT_REJECTED` at roughly 35 cm. |
| Recycle | Moving the sensor below the trip point emitted `DROP_DETECTED`. At a 10 cm slider setting the measured distance was about 10.14 cm. `R` emitted `ALLOW_RECYCLE` / 180°. The servo horn turned and the green LED lit. |
| Quarantine | `Q` emitted `DIVERT_QUARANTINE` / 0°. The servo horn turned to the opposite position and the red LED lit. |
| Hold | `H` emitted `RESCAN_HOLD` / 90°. The horn returned to center and the OLED showed hold, 90°, and distance. |
| Watchdog | After `R` and serial silence, `WATCHDOG_TIMEOUT` returned the controller to `COMM_FAULT_SAFE` / 90°. Yellow LED lit with red and green off. |
| Emergency stop | Clicking the virtual E-stop emitted `ESTOP_TRIGGERED` / 90°. A following `R` returned `ESTOP_ACTIVE_REJECTED`. |
| Invalid command | `Z` and `{bad` emitted `INVALID_CMD`. An expired JSON recycle command emitted `EXPIRED_CMD`. Reuse of accepted sequence 5 emitted `STALE_SEQ`. No recycling followed these inputs. |
| Recovery | `Q` recovered from the watchdog through a new quarantine decision. After button release, `X` cleared the E-stop to `IDLE` / 90° and a fresh `R` subsequently moved to 180°. |

The buzzer output is wired and compiled. Audible output and exact watchdog timing were not instrumented in the browser. The CLI scenario was not executed because `WOKWI_CLI_TOKEN` was absent. Diagram lint exited successfully with one informational notice for the DevKitC v4 part. The browser session was local to verification.
