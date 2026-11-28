# PyroGate ESP32 simulation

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

## CLI verification

From `wokwi/PyroGate` with [Wokwi CLI](https://docs.wokwi.com/wokwi-ci/cli-usage) installed, run:

```powershell
wokwi-cli lint
wokwi-cli . --scenario scenarios/standalone.yaml --timeout 20000
```

Simulator CLI execution uses `WOKWI_CLI_TOKEN`. See the [browser verification record](evidence/browser-verification.md) for the executed scenario sequence and limits. The original export URL in `wokwi-project.txt` now opens the shared V0.1 simulation.

Use inert demonstration objects. Before any physical build, validate the HC-SR04 ECHO voltage divider, servo supply and current, common grounding, and a mechanical default to hold or quarantine. The 5 V ECHO connection in this diagram is for simulation.
