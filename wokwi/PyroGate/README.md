# PyroGate ESP32 simulation

[Documentation index](../../docs/README.md) | [Current implementation checkpoint](../../planning/PROTOTYPE_STATUS.md)


**Team** — Sanskar Tiwari, Kanishka Salgude, and Shambhavi Patil.

This standalone Wokwi circuit runs the ESP32 firmware with an HC-SR04 sensor, a servo, three LEDs, a buzzer, an E-stop button, and an SSD1306 OLED. Serial input exercises the firmware directly. Browser-console decisions drive the independent Digital Twin.

[Launch Interactive Wokwi Simulation](https://wokwi.com/projects/481904698586963969) and press **Start the simulation**. You can use the shared project without a local Arduino toolchain.

## Compile on Windows

Install [Arduino CLI](https://arduino.github.io/arduino-cli/latest/installation/) on PATH. From the repository root, run:

```powershell
arduino-cli core install esp32:esp32@3.3.12 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli lib install 'ESP32Servo@3.0.9' 'ArduinoJson@7.4.2' 'Adafruit SSD1306@2.5.15' 'Adafruit GFX Library@1.13.0' 'Adafruit BusIO@1.17.4'
pwsh -NoProfile -File .\wokwi\PyroGate\build.ps1
```

The script compiles `sketch/sketch.ino` with its sibling `sketch/pyrogate_policy.h` and exports `build/sketch.ino.bin` and `build/sketch.ino.elf`. `wokwi.toml` points at those artifacts.

## Run in a browser

1. Open a [new ESP32 project](https://wokwi.com/projects/new/esp32). Replace `diagram.json` with the contents of the local circuit file.
2. Focus the sketch editor and press **F1**. Choose **Upload Firmware and Start Simulation…**, then select the locally compiled `build/sketch.ino.elf`. To use Wokwi's compiler, copy `sketch/sketch.ino` and `sketch/pyrogate_policy.h` to the project's top-level `sketch.ino` and `pyrogate_policy.h`, copy `libraries.txt`, and select **Start the simulation**.
3. At the initial distance of 35 cm, the display shows idle and the flap is closed. Click the ultrasonic sensor and set it to 10 cm. Wait for `DROP_DETECTED`.
4. Use Serial Monitor at 115200 baud. Enter one command per line. Expand the simulation pane to inspect the servo and LEDs.

| Scenario | Action | Expected result |
| --- | --- | --- |
| Idle | Boot at 35 cm, send `R` | Closed at 90°. `NO_OBJECT_REJECTED`. |
| Recycle | Set to 10 cm and send `R` | 180°, green LED on. |
| Quarantine | At 10 cm, send `Q` | 0°, red LED on, pulsed buzzer output. |
| Uncertain hold | Send `H` | 90°, yellow LED on. This demonstrates the firmware hold command. Backend uncertainty fixtures use quarantine according to ADR-002. |
| Watchdog | Send `R` and wait at least 2.5 simulated seconds without input | 90°, yellow LED on, `WATCHDOG_TIMEOUT`. |
| E-stop | Press the red **E-STOP** switch and send `R` after releasing it | 90°, emergency remains latched, `ESTOP_ACTIVE_REJECTED`. |
| Invalid | Send `Z`, `{bad`, or an expired command | Rejection event. The flap remains closed when starting from hold. |
| Recovery | Release E-stop, wait 30 ms, send `X`, then `R` with an object present | Idle at 90° after reset. A new valid command can actuate. From a watchdog fault, `P` requests safe idle or `Q`/`H`/`R` request a new validated action. |

The watchdog begins with accepted serial traffic. Heartbeats keep the link valid, while each diversion has its own 2.5-second maximum dwell. Dropping out of the object window closes the flap. For a sequenced command use a single JSON line, for example `{"cmd":"Q","seq":1,"age_ms":0,"ttl_ms":2000}`. Sequences must strictly increase. The local serial console assumes a trusted simulator operator. Sequence and age validation serve freshness, with network authentication deferred.

## Test the controller on the host

With a C++17 compiler (GCC example), run from the repository root:

```powershell
New-Item -ItemType Directory -Path .tools -Force | Out-Null
g++ -std=c++17 -Wall -Wextra -Werror wokwi/PyroGate/tests/policy_test.cpp -o .tools/pyrogate-policy-test.exe
.\.tools\pyrogate-policy-test.exe
```

## Connected Wokwi development

Connected mode uses outbound HTTPS from `Wokwi-GUEST` to a device-only relay. The separate **Connected Wokwi** dashboard panel shows reports from the simulated firmware. The existing public project remains the standalone circuit. The connected run uses a locally compiled ELF loaded for the current browser session.

1. In PowerShell 7 at the repository root, generate temporary tokens and start the application. Before running the foreground launcher, copy the values from the two process-scoped variables into a temporary local note. Use the operator token in the local dashboard and the device token in the firmware configuration.

   ```powershell
   $env:PYROGATE_DEVICE_TOKEN = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
   $env:PYROGATE_OPERATOR_TOKEN = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
   .\start.ps1
   ```

2. In a second PowerShell at the repository root, start the relay. If the launcher used a custom backend port, set `PYROGATE_API_PORT` in this shell to match it.

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.device_ingress:app --app-dir backend --host 127.0.0.1 --port 8874 --no-access-log
   ```

3. Start a temporary HTTPS tunnel in a third PowerShell pointing at the relay port `8874`. Either an SSH `localhost.run` tunnel (`ssh -R 80:127.0.0.1:8874 nokey@localhost.run`, zero account required) or a Cloudflare Quick Tunnel (`cloudflared tunnel --protocol http2 --url http://127.0.0.1:8874`) provides a temporary HTTPS URL. Use the assigned HTTPS URL; it changes when restarted.

4. Copy `connected_secrets.example.h` to `sketch/connected_secrets.h`. Set the assigned HTTPS URL without a trailing slash, the temporary device token, and the PEM of the issuing CA for the tunnel's current TLS certificate chain (for example `Amazon RSA 2048 S22` from `http://crt.r2s22.amazontrust.com/r2s22.cer` for `*.app.lhr.life`, or Google Trust Services `WE1` from `http://i.pki.goog/we1.crt` for `*.trycloudflare.com` so Wokwi's emulated mbedTLS CPU completes verification within the proxy handshake window). Keep the header and both build artifacts local.

   ```powershell
   Copy-Item .\wokwi\PyroGate\connected_secrets.example.h .\wokwi\PyroGate\sketch\connected_secrets.h
   # Edit the ignored connected_secrets.h before building.
   .\wokwi\PyroGate\build.ps1 -Connected
   ```

5. Open the standalone project link above, focus the code editor, press **F1**, and select **Upload Firmware and Start Simulation…**. Select `build-connected/sketch.ino.elf`. Leave the project unsaved. If using a fresh ESP32 project, first paste the repository's `diagram.json` into its diagram editor. To restart the connected firmware, stop the simulation and repeat the ELF upload.
6. Wait for **Connected** in the dashboard. Set the virtual ultrasonic distance to 10 cm, then confirm it appears under **Reported distance**. Enter the operator token and send **Clean PET bottle**, **Lithium-ion cell**, then **Blurry frame** one at a time. Observe the simulated servo and the matching acknowledgement and reported output of 180°, 0° and 90°. Each route has a two-second lease from issuance. Recycle also requires currently valid object presence. Allow each result to arrive before sending the next fixture.
7. Press the virtual E-stop, then try the clean fixture and check for a rejection at 90°. Release the button and send `X` in Serial Monitor to reset. Stop the relay to verify the controller watchdog and disconnected indicator. Restart it and check that any route requires a fresh fixture. Stop the tunnel and launcher when done, and use fresh tokens for the next run.

For live image verification, start with the auto-discovered frozen export or select a compatible authorized export with `-ModelDir`. With Connected Wokwi running, upload a rights-cleared image, review its analysis and decision, then select **Connected Wokwi** on the sorting page and enter the operator token. Run sorting and compare the event ID, commanded angle, ESP32-reported angle and acknowledgement in the report. Live image commands use quarantine or hold. Named diagnostic fixtures demonstrate recycling.

For connected reboot verification, first record the accepted recycle fixture and its boot ID from the local device status. Stop the simulation and reupload the same connected ELF. Check for a new boot reporting 90° with sequence zero and an empty command slot. With the temporary device credential, polling the retired boot should return HTTP 409. The new boot should report no command until a fresh fixture is sent. Send **Blurry frame** and compare its acknowledgement and updated telemetry timestamp in the dashboard. [Observed rehearsal](evidence/connected-verification.md#connected-esp32-reboot--2026-11-28)

### Connectivity and verification limits

- The free Wokwi public gateway supports outgoing HTTPS and monitors traffic. It cannot reach the host's localhost. The paid private browser gateway permits local connectivity. Wokwi for VS Code documents a bundled private gateway and RFC2217 for its licensed extension. Browser Web Serial is independent of the public simulator. MQTT would still require a reachable, authenticated broker and is unnecessary for the poll-based contract. [ESP32 networking](https://docs.wokwi.com/guides/esp32-wifi) · [Wokwi pricing](https://wokwi.com/pricing) · [VS Code configuration](https://docs.wokwi.com/vscode/project-config)
- Use only ephemeral simulator tokens and inert fixtures. The reported servo angle is the firmware output. The circuit has no independent angle feedback.
- Wokwi CLI simulation requires a `WOKWI_CLI_TOKEN` from the CI dashboard and uses plan-based simulation minutes. Circuit lint works without a token. [CLI usage](https://docs.wokwi.com/wokwi-ci/cli-usage) · [CI limits](https://docs.wokwi.com/wokwi-ci/getting-started)
- The connected runbook records the successful fixture verification, along with the earlier gateway failure scenario. [Connected run evidence](evidence/connected-verification.md)

### Local offline fallback

Select **Virtual Hardware Lab** and start a session to run a backend-owned behavioral controller on loopback. The simulated sensor, E-stop, latch reset and watchdog live in the lab panel. Its acknowledgement is labeled local simulation and uses a distinct controller boot ID. The standalone Wokwi link launches the independent ESP32 firmware. Connected Wokwi reports telemetry from the simulated ESP32 over HTTPS. [Bench hardware plan](../../planning/PHYSICAL_HARDWARE_DEPLOYMENT.md)

## CLI verification

From `wokwi/PyroGate` with [Wokwi CLI](https://docs.wokwi.com/wokwi-ci/cli-usage) installed, run:

```powershell
wokwi-cli lint
wokwi-cli . --scenario scenarios/standalone.yaml --timeout 20000
```

Simulator CLI execution uses `WOKWI_CLI_TOKEN`. See the [browser verification record](evidence/browser-verification.md) for the executed scenario sequence and limits. The original export URL in `wokwi-project.txt` now opens the shared V0.1 simulation.

Use inert demonstration objects. Before any physical build, validate the HC-SR04 ECHO voltage divider, servo supply and current, common grounding, and a mechanical default to hold or quarantine. The 5 V ECHO connection in this diagram is for simulation.
