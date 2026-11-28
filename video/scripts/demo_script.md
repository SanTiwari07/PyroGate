# PyroGate — Full Technical Demo Script (Video 1)

- **Target Duration:** `05:30` (330 seconds; acceptable range `05:00–06:00`)
- **Format:** 16:9 (`1920×1080`, 30 fps)
- **Speaking Rate Target:** ~135–142 WPM with natural chapter/beat pauses
- **Spoken Word Count:** ~729 TTS words (~674 caption words) across 24 segments (`demo_01`–`demo_24`)
- **TTS & Caption Rule:** Spoken script (`tts_text` in `demo_segments.json`) uses Chatterbox-safe phonetic spelling (`Yolo-X Nano`, `On-nix`, `E-S-P thirty-two`, `Walk-wee`, `Fast A-P-I`, `S-Q-Lite`). Written captions (`caption_text` in `demo_segments.json`) preserve exact technical orthography (`YOLOX-Nano`, `ONNX`, `ESP32`, `Wokwi`, `FastAPI`, `SQLite`, `SHA-256`).

---

## Chapter 1 (00:00–00:25) — The problem

**[00:00–00:12 · `demo_01`]**
Every day, hidden lithium-ion batteries slip inside household recycling bins. Cylindrical cells, swollen pouch batteries, disposable vapes, and powerbanks end up buried under everyday cardboard and plastic.

**[00:12–00:25 · `demo_02`]**
When a collection truck or sorting line compacts that stream, punctured cells can enter thermal runaway, igniting surrounding waste and endangering facility staff.

---

## Chapter 2 (00:25–00:50) — The missing safety layer

**[00:25–00:37 · `demo_03`]**
Most intake chutes still rely on rapid manual spot checks or unguarded mechanical compaction. And dropping an off-the-shelf vision model directly onto a diverter gate isn't safe enough.

**[00:37–00:50 · `demo_04`]**
Neural networks are probabilistic. Without an independent safety layer, a blurry frame, a low-confidence detection, or a crashed model could accidentally open the recycling chute.

---

## Chapter 3 (00:50–01:15) — Introducing PyroGate

**[00:50–01:02 · `demo_05`]**
That is why we built PyroGate, a local educational prototype designed for deterministic battery hazard routing at recycling intake, keeping safety logic transparent and auditable.

**[01:02–01:15 · `demo_06`]**
PyroGate separates perception from authority across three stages: Detect hazards with YOLOX-Nano on ONNX Runtime, Decide with deterministic safety rules, and Divert through a fail-closed gate controller.

---

## Chapter 4 (01:15–02:30) — Complete application walkthrough

**[01:15–01:25 · `demo_07`]**
On the landing page, an interactive chute schematic previews the three gate angles: 0° quarantine, 90° hold, and 180° recycle. Let's click Get Started.

**[01:25–01:42 · `demo_08`]** *(Visual: Upload `0000001.jpg`)*
First, we upload a lithium-ion cell photo. YOLOX-Nano on ONNX Runtime runs on CPU in 49.97 ms, boxes the cell at 95.6% confidence, and commands 0° quarantine.

**[01:42–01:57 · `demo_09`]** *(Visual: Upload `0000113.jpg`)*
Next, we upload a mixed cardboard and pouch photo. Even with cardboard at 77%, a 41% pouch prediction hits the uncertain band, triggering `UNCERTAIN_FAIL_SAFE` to 0° quarantine.

**[01:57–02:08 · `demo_10`]** *(Visual: Upload `seven-class-demo-blur.png`)*
Now we upload a blurred frame. OpenCV flags Laplacian sharpness below 80, skips inference, and returns `BLUR_QUALITY_FAIL` at 90°.

**[02:08–02:18 · `demo_11`]**
By strict rule, experimental live ONNX uploads can only quarantine at 0° or hold at 90°. They never open the recycling chute.

**[02:18–02:30 · `demo_12`]** *(Visual: Diagnostic scenario `Clean PET bottle`)*
To demonstrate recycling safely, we select the labeled Clean PET bottle diagnostic fixture, which routes to 180° as a preset scenario.

---

## Chapter 5 (02:30–03:35) — Hardware in action

**[02:30–02:46 · `demo_13`]**
At the sorting stage, PyroGate clearly separates its Virtual Hardware Lab, an offline backend simulation, from Connected Wokwi, which runs real ESP32 firmware over HTTPS, and the standalone Wokwi circuit.

**[02:46–03:03 · `demo_14`]**
Recycling requires the ultrasonic sensor to detect an object closer than 15 cm; without presence, it refuses and holds at 90°. With an object present, the gate executes 0°, 90°, or diagnostic 180° and returns a matched receipt.

**[03:03–03:19 · `demo_15`]**
Hardware faults stay fail-safe. Pressing the emergency stop latches the gate at 90° and rejects commands. Releasing the switch isn't enough; an operator must press reset latch before motion resumes.

**[03:19–03:35 · `demo_16`]**
If the control link drops for 2500 ms, the firmware watchdog trips into `COMM_FAULT_SAFE`, returning the chute to 90° with zero stale command replay.

---

## Chapter 6 (03:35–04:15) — How the system works

**[03:35–03:48 · `demo_17`]** *(Steps 1–2)*
End to end, ten steps govern every inspection. First, an image enters FastAPI validation, followed by the OpenCV Laplacian blur gate requiring variance of at least 80.

**[03:48–04:01 · `demo_18`]** *(Steps 3–7)*
Third, YOLOX-Nano ONNX processes a 640×640 tensor to emit raw detections. Fifth, ADR-002 safety rules evaluate precedence, returning a FastAPI decision and queuing a 2000 ms broker lease.

**[04:01–04:15 · `demo_19`]** *(Steps 8–10)*
Eighth, Connected Wokwi or the Virtual Hardware Lab executes and signs an acknowledgement receipt, and tenth, SQLite WAL records the event in a SHA-256 hash chain.

---

## Chapter 7 (04:15–05:00) — What makes PyroGate different

**[04:15–04:30 · `demo_20`]**
PyroGate treats AI as advisory, never authoritative. Unavailable or corrupt models, blur failures, and missing detections always hold at 90°, while uncertain predictions quarantine at 0°, all reproducible offline with `start.ps1`.

**[04:30–04:45 · `demo_21`]**
Every decision and hardware receipt is linked in an exportable CSV and SHA-256 ledger that persists across restarts. On our internal holdout, the seven-class model reached 87.78% hazard recall at 22.80 ms CPU P95, and 25.64 ms through the adapter.

**[04:45–05:00 · `demo_22`]**
We report its limits openly: vape recall is 15.79%, powerbanks 20.00%, and external cylindrical terminal views 0 of 42. The model remains experimental pending fresh independent qualification.

---

## Chapter 8 (05:00–05:30) — Future vision & conclusion

**[05:00–05:17 · `demo_23`]** *(Watermarked: `PROPOSED PHYSICAL BENCH — NOT YET BUILT`)*
Looking ahead, here is our proposed physical bench, not yet built: a camera, an ESP32 DevKitC V4, an HC-SR04 sensor with an ECHO voltage divider, an SG90 servo on a fused supply, three labeled compartments, and a latching E-stop requiring careful calibration and independent position sensing.

**[05:17–05:30 · `demo_24`]**
PyroGate proves fail-closed intake safety from pixels to actuators, while keeping simulation distinct from physical deployment. Inspect the code and benchmarks at `github.com/SanTiwari07/PyroGate`.
