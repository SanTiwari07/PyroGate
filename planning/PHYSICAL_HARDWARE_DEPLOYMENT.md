# PyroGate physical bench plan

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Status** Proposed educational bench demonstration. No hardware has been purchased, assembled, calibrated or tested under this plan. Use inert props, a guarded chute and a separately current-limited actuator supply. Keep real cells, waste handling machinery, and unattended operation outside this demonstration.

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## Parts and planning budget

| Part | Required specification | Estimated INR |
| --- | --- | ---: |
| ESP32 DevKitC V4 | ESP32-WROOM-32 family, USB serial programmer | 1,000–1,200 |
| Ultrasonic sensor and bracket | HC-SR04, 5 V supply, divider or proper logic translation on ECHO | 120–250 |
| Servo and linkage | Genuine 4.8 V SG90-class servo for a lightweight, guarded flap. Check peak current and available torque under load. | 250–450 |
| OLED | 128×64 SSD1306 I²C breakout with 3.3 V-compatible power and pull-ups | 250–600 |
| Indicators and buzzer | Three LEDs with 330 Ω series resistors, small passive piezo or rated driver stage | 80–220 |
| Stop and re-arm parts | Latching mushroom with separate NC and NO contacts, DC-rated actuator disconnect and manual re-arm | 350–900 |
| Power and wiring | Regulated servo supply, fuse or current limit, decoupling, connectors, divider resistors and USB cable | 500–1,000 |
| Mechanical parts | Lightweight hopper, debris shield, spring or gravity return, stops, linkage and three labeled compartments | 300–900 |
| **Total estimate** | Before shipping and any tools or camera | **2,850–5,520** |

Planning ranges include allowances for small parts and fabrication. Verify the actual component rating before selection. [ESP32 board listings](https://robu.in/product-category/espressif-dev-boards-and-modules/) · [OLED format examples](https://robu.in/product-category/oled-display/) · [SG90 manufacturer specifications](https://towerpro.com.tw/product/sg90-analog/) · [HC-SR04 listing](https://robu.in/product/hc-sr04-ultrasonic-range-finder/)

## Wiring

```mermaid
flowchart LR
  USB[USB supply] --> ESP[ESP32 DevKitC V4]
  SUP[Regulated 5 V or servo-rated supply] --> LIM[Fused actuator branch]
  LIM --> STOP[Hardwired stop and manual re-arm]
  STOP --> MOTOR[Servo power]
  SUP --> SONAR[HC-SR04 5 V]
  ESP -->|GPIO4 trigger| SONAR
  SONAR -->|5 V echo| DIV[1.5 kΩ over 2.2 kΩ divider]
  DIV -->|GPIO5 echo| ESP
  ESP -->|GPIO18 PWM through buffer if required| MOTOR
  ESP -->|3.3 V I²C GPIO21 and GPIO22| OLED[SSD1306 module]
  ESP -->|GPIO25 GPIO26 GPIO27| LED[Resistor-limited LEDs]
  ESP -->|GPIO14| BZ[Buzzer or driver]
  STOP -->|Separate dry contact to GPIO33| ESP
  ESP --- GND[Common signal ground]
  SUP --- GND
```

| Function | Pin | Bench connection |
| --- | --- | --- |
| Ultrasonic trigger | GPIO4 | Check that the selected sensor recognizes 3.3 V high. Buffer it if required by the tested unit. |
| Ultrasonic echo | GPIO5 | 1.5 kΩ from ECHO to GPIO and 2.2 kΩ from GPIO to ground yields about 2.97 V at a 5.00 V echo. Verify high and low with a scope. GPIO5 is a strapping pin. Check boot with the sensor connected and documented strap levels. Resolve any strap conflict before use. |
| Flap PWM | GPIO18 | Wire only the signal to the ESP32. Ground-reference the servo supply and verify that the servo accepts the signal high. Use an appropriate buffer with safe power-off behavior if needed. |
| Red / green / yellow | GPIO25 / 26 / 27 | Series resistor per LED, active high. |
| Piezo | GPIO14 | Use a passive piezo compatible with the firmware's tone output. For a current-drawing buzzer, use a suitable driver, with flyback protection if inductive. |
| Emergency stop sense | GPIO33 | Firmware uses active-low sensing. A separate NO dry contact grounds GPIO33 when the mushroom is pressed. The NC contact independently interrupts actuator enable. |
| OLED SDA / SCL | GPIO21 / 22 | Use 3.3 V I²C pull-ups and verify address `0x3C` on the chosen breakout. |

Power the board through USB alone and keep the regulated actuator supply off the ESP32 header. Tie signal grounds at a common point and route servo return current away from the board. Verify voltage droop at boot and peak servo current before selecting the branch fuse and bulk capacitance. Keep the actuator isolated while programming. The Wokwi drawing uses idealized signals and direct ECHO wiring for simulation. [Espressif pinout and mutually exclusive power options](https://docs.espressif.com/projects/esp-idf/en/v5.0.5/esp32/hw-reference/esp32/get-started-devkitc.html) · [HC-SR04 logic levels](https://learn.adafruit.com/ultrasonic-sonar-distance-sensors?view=all)

## Assembly and firmware

1. Build a lightweight hopper feeding a guarded, low-force flap. Add mechanical stops and a bias that takes the flap to hold or quarantine with servo power removed. Route the three outputs into labeled compartments. Use a slip linkage or another low-force coupling and keep hands out of the flap and servo envelope.
2. Test the ESP32, LED outputs, OLED, stop sense and sonar with the servo branch isolated. Check the divider waveform and verify boot, power and grounding. Mount the sensor clear of the flap and aim it at the inert demonstration props.
3. Build the canonical standalone sketch using `wokwi/PyroGate/build.ps1`. Flash the sketch with Arduino CLI or IDE using the actual board's serial port and open Serial Monitor at 115200 baud. Use the documented `H`, `Q`, `R`, and `X` paths. Confirm the hardwired cut and manual re-arm before attaching the servo horn.
4. Align the horn at nominal 90° with the branch disabled. Measure actual positions for 0° quarantine, 90° hold, and 180° recycle. Keep the command mapping fixed and adjust linkage travel, clearances and pulse endpoints for the tested servo. Check the sensor at 10, 14, 15 and 30 cm, with echoes absent and with several inert object surfaces.
5. Run the functional validation below on the standalone bench first. The connected Wokwi build targets `Wokwi-GUEST` and reports `WOKWI_SIMULATION`. A later physical profile needs distinct identity, physical telemetry labels, the bench's authorized Wi-Fi and HTTPS endpoint, CA verification and per-device revocable credentials. Follow the device-only ingress pattern and keep the operator token separate. [Connected runbook](../wokwi/PyroGate/README.md#connected-wokwi-development)

## Bench acceptance

| Test | Expected observation |
| --- | --- |
| Cold boot and power loss | Closed or quarantine mechanical default, with no spontaneous recycle |
| Known inert object at 10 cm | Valid sensor and requested diagnostic route, observed at the flap and correct compartment |
| Object absent, exactly 15 cm, or no echo | Recycle refused |
| Command expires or watchdog reaches 2.5 seconds | Chute holds at 90° without replay |
| Physical stop under movement | Actuator supply interrupted independently of firmware, latch indicated and motion inhibited |
| Release and deliberate recovery | Explicit latch reset and manual power re-arm required, followed by a fresh valid command |
| Jam or short on isolated actuator branch | Protection operates without unintended flap opening, controller brownout, overheating or exposed moving parts |

Record controller version, calibration, supply voltage, peak current, observed flap position, timings, and photos of the guarded setup. A GPIO output or network acknowledgement confirms the commanded position. Independent position sensing would be required to confirm motion in service. This educational bench plan carries no industrial safety certification.
