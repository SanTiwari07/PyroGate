# PyroGate Video Quality Assurance Report

**Verdict:** **PASS** (Video 1 Product Demo & Video 2 Vertical Reel)

---

## 1. Automated Verification Summary

| Deliverable | Resolution / Aspect | Frame Rate | Duration | Video / Audio Codecs | Integrated Loudness | True Peak | Decode & Black Check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `video/exports/demo/pyrogate-product-demo.mp4` | `1920x1080` (`16:9`) | `30 fps` (`8889` frames) | `296.30 s` (`04:56.3`, `1.14x` pacing) | `H.264` + `AAC 48 kHz stereo` + `mov_text` (`eng`) + 8 chapters | `-14.0 LUFS` (`LRA 1.8 LU`) | `-3.6 dBFS` | 0 decode errors, 0 black frames |
| `video/exports/reel/pyrogate-reel.mp4` | `1080x1920` (`9:16`) | `30 fps` (`1628` frames) | `54.29 s` (target `50-55 s`) | `H.264` + `AAC 48 kHz stereo` (burned ASS captions) | `-14.0 LUFS` (`LRA 1.8 LU`) | `-3.8 dBFS` | 0 decode errors, 0 black frames |
| `video/exports/demo/youtube-thumbnail.png` | `1280x720` (`16:9`) | Still PNG | — | Verified | — | — | Clean documentary editorial composition |
| `video/exports/reel/instagram-reel-cover.png` | `1080x1920` (`9:16`) | Still PNG | — | Verified | — | — | Clean Shorts/Reels safe-zone layout |

---

## 2. Visual Redesign & Defect Resolution Audit

1. **Documentary Visual Language Across All Scenes (`demo_ch1`–`demo_ch8`, `reel_hook`, `reel_motion_cards`, `render_overlays.mjs`, `thumb_youtube`, `cover_reel`):**
   - Removed all chapter badges (`CHAPTER XX`), top-right category tags, decorative pills, red/orange left headings bars, bottom accent bars, uppercase eyebrows, keyword boxes (`li_ion_cell`, `pouch_battery`, etc.), and floating screen-recording badges.
   - Kept bright, natural color grading over full-screen photography (`demo_ch1_problem.html`, `reel_hook.html`, `reel_motion_cards.html`), retaining only soft bottom vignettes for text legibility and the clean recycling intake copy (**Hidden Lithium Batteries in Recycling Intake** + 1-sentence subtitle).
   - Preserved required photo, dataset, and music attributions unobtrusively on still/documentary scenes and in full on the Demo endcard credits and Reel CTA frame.

2. **Demo Pacing Under 5 Minutes (`timeline_utils.py`, `build_demo.py`, `render_scenes_batch.py`):**
   - Applied pitch-preserving `atempo=1.14` scaling keyed per unique segment ID across all 24 NarraReel narration segments (`24/24` unique SHA-256 WAVs), internal mid-segment visual split points, chapter markers, soft `mov_text` SRT captions, and HTML scene durations (`296.30 s` = `04:56.3`).

3. **Vertical Reel Layout & Burned-In Caption Safe Zone (`build_captions.py`, `build_reel.py`, `render_overlays.mjs`):**
   - Moved ASS captions into `MarginV=395` (`MarginL=68`, `MarginR=160`) with crisp Graphite box backing (`BorderStyle=3`), clear of both top/bottom Reels/Shorts UI overlays and right-edge buttons.
   - Framed live browser and Wokwi recordings cleanly inside `y = 285..1315` so captions never collide with application buttons or telemetry, trimmed out the Virtual Lab lease reset gap in `r05a`, and shifted `r05b` (`app_04`) to `16.65–17.55 s` so the scrolled `Virtual Hardware Lab` (`180°`, green chute, `ALLOW RECYCLE` OLED, green LED) displays completely unclipped.

4. **Technical & Factual Accuracy:**
   - Experimental live ONNX uploads are explicitly shown routing only to `0° Quarantine` or `90° Safe Hold`.
   - `180° Recycling` is explicitly attributed to the labeled `Clean PET bottle` diagnostic fixture.
   - Evaluated holdout metrics (`87.78%` hazard recall, `22.80 ms` holdout P95, `25.64 ms` adapter P95) and documented gaps (`15.79%` vape, `20.00%` powerbank, `0/42` CERBEA end-on) match `ml/INDEPENDENT_EVALUATION.md`.
   - Virtual Hardware Lab, standalone Wokwi ESP32 simulation, and proposed physical bench plan (explicitly labeled conceptual / not yet built) remain clearly separated.
