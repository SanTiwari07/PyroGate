# PyroGate Video Production & Publishing Kit

All video production assets, storyboards, scripts, recordings, motion-graphics scenes, captions, licensing records, and QA reports live in `video/`.

## Deliverables

- **Video 1 (Product Demo, 16:9, 1920×1080):** `video/exports/demo/pyrogate-product-demo.mp4`
- **Video 2 (Instagram Reel / YouTube Short, 9:16, 1080×1920):** `video/exports/reel/pyrogate-reel.mp4`
- **YouTube Thumbnail (1280×720):** `video/exports/demo/youtube-thumbnail.png`
- **Instagram Reel Cover (1080×1920):** `video/exports/reel/instagram-reel-cover.png`
- **Subtitles:** `video/captions/demo.srt`, `video/captions/reel.srt`, `video/captions/reel.ass`
- **Attribution & Licensing Register:** [ASSET_ATTRIBUTION_REGISTER.md](licensing/ASSET_ATTRIBUTION_REGISTER.md)
- **Source-of-Truth Storyboard:** [STORYBOARD.md](storyboard/STORYBOARD.md)
- **QA Report:** [QA_REPORT.md](quality-assurance/QA_REPORT.md)

---

## Publishing Copy

### YouTube Title (Video 1)
`PyroGate: Fail-Closed Battery Hazard Detection & Deterministic Sorting Prototype (Full Walkthrough)`

### YouTube Description
```text
PyroGate is a local educational prototype for deterministic routing of potential battery hazards at recycling intake before compaction.

Instead of letting a probabilistic object detector drive actuators directly, PyroGate separates perception from safety authority:
1. Detect — Local YOLOX-Nano inference via ONNX Runtime CPU (experimental seven-class export `pyrogate-seven-e3-7445578a`)
2. Decide — OpenCV Laplacian blur gate (Var >= 80) + ADR-002 hazard-first deterministic safety policy
3. Divert — Fail-closed sorting gate controller (0° Quarantine, 90° Hold, 180° diagnostic fixture only) with ultrasonic < 15 cm presence interlock, latching E-stop + explicit reset, 2500 ms watchdog, and SQLite WAL SHA-256 audit ledger.

Experimental scope & honesty notes:
- Experimental live image uploads can only route to 0° Quarantine or 90° Safe Hold. Recycling (180°) is demonstrated via the labeled Clean PET bottle diagnostic fixture.
- Virtual Hardware Lab is a local behavioral simulation; Wokwi runs simulated ESP32 firmware. The physical bench schematic is proposed future work (not yet built).
- Internal holdout (796 images) measured 87.78% aggregate hazard recall (22.80 ms CPU P95; 25.64 ms adapter P95), with open gaps on vape devices (15.79%), powerbanks (20.00%), and external cylindrical terminal views (0/42). Fresh independent qualification remains pending.

Repository: https://github.com/SanTiwari07/PyroGate
Standalone Wokwi Circuit: https://wokwi.com/projects/481904698586963969

Music: "Placid Ambient" by MusicLFiles (CC BY 4.0) via Wikimedia Commons.
See video/licensing/ASSET_ATTRIBUTION_REGISTER.md for full photo and dataset attributions.
```

### Video Chapter Timestamps (Video 1 · `04:55`)
```text
00:00 The problem
00:25 The missing safety layer
00:49 Introducing PyroGate
01:14 Complete application walkthrough
02:27 Hardware in action
03:16 How the system works
03:53 What makes PyroGate different
04:30 Future vision & conclusion
```

### Instagram Reel / YouTube Short Caption (Video 2)
```text
Hidden lithium-ion batteries can ignite when crushed inside recycling compactors—and raw AI alone isn't safe enough to control sorting machinery.

PyroGate pairs local YOLOX-Nano ONNX vision with deterministic safety rules:
• Blurry or uncertain frames fail safe instead of opening recycling
• Live uploads only route to 0° Quarantine or 90° Hold
• Simulated ESP32 chute enforces <15 cm presence, 2500 ms watchdog, and latching E-stop
• Every decision chains into SQLite with SHA-256

Local educational prototype. Code & benchmarks: https://github.com/SanTiwari07/PyroGate
```

### Hashtags
`#PyroGate #EdgeAI #ComputerVision #YOLOX #ONNX #ESP32 #Wokwi #FastAPI #SQLite #EmbeddedSystems #RecyclingTech #BatterySafety #FailSafeEngineering #OpenSourceHardware`

---

## Reproducible Rendering Pipeline

1. **Start isolated PyroGate app (`.\start.ps1 -Offline`):**
   Record genuine browser + Virtual Hardware Lab clips with `video/recordings/scripts/record_pyrogate.mjs` and standalone Wokwi with `record_wokwi.mjs`.
2. **Generate cloned-voice narration via NarraReel (`chatterbox:sanskar-tiwari-good-voice`):**
   ```powershell
   & "C:\Projects\01_AI_Agents_and_Automation\NarraReel\venv\Scripts\python.exe" video\production\narrate_batch.py --segments video\scripts\demo_segments.json --out-dir video\audio\narration\demo --energy 0.55
   & "C:\Projects\01_AI_Agents_and_Automation\NarraReel\venv\Scripts\python.exe" video\production\narrate_batch.py --segments video\scripts\reel_segments.json --out-dir video\audio\narration\reel --energy 0.55
   ```
   *(Use your local NarraReel environment path if installed elsewhere.)*
3. **Render motion graphics & assemble both videos:**
   Run `video/production/build_demo.py` and `video/production/build_reel.py` (uses `node video/production/render_frames.mjs` + `ffmpeg`).

---

## Folder Organization

```text
video/
  README.md                  # Publishing metadata & reproducible render guide
  .gitignore                 # Excludes large MP4 exports, raw recordings & caches
  storyboard/                # STORYBOARD.md (source-of-truth beat sheet)
  scripts/                   # Human-readable scripts & TTS/caption segment JSONs
  assets/
    branding/                # PyroGate SVG logos, tokens, Inter OFL font
    photos/                  # Verified Wikimedia Commons & CC BY 4.0 dataset photos
    diagrams/                # Auxiliary SVG assets
    footage/                 # External video B-roll (none retained after watermark audit)
    generated/               # Unused (100% authentic photos, recordings & vector SVG)
  recordings/                # Raw Playwright captures (application, virtual-lab, wokwi)
  audio/                     # NarraReel narration segments + CC BY 4.0 ambient bed
  captions/                  # Synchronized demo.srt, reel.srt, reel.ass, demo_chapters.txt
  production/                # Editable HTML/SVG scenes, frame renderer & FFmpeg builders
  previews/                  # Stills & inspection previews
  exports/                   # Final MP4 videos + YouTube thumbnail + Reel cover
  licensing/                 # ASSET_ATTRIBUTION_REGISTER.md
  quality-assurance/         # Frame grabs & QA_REPORT.md
```
