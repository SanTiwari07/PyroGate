# UI/UX Design Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## V0.5 design system and navigation

The landing page uses a graphite surface, warm typography and an orange accent with the existing chute schematic. Its clearly labeled preview lets a visitor try all three angles. Operational pages use warm-white surfaces, compact progress and consistent controls. Red identifies quarantine and E-stop, amber identifies hold, and green identifies permitted recycling or controller readiness. Every state includes a text label.

The main navigation links to Inspect, History and Technology. `/get-started` leads to `/inspect/upload` or `/inspect/scenario`. An inspection ID provides `/inspect/:id/analysis`, `/decision`, `/sorting` and `/report`. `/history/:id` opens the saved record. `/technology` links to `/technology/models`, `/technology/hardware`, `/technology/architecture` and `/documentation`. Missing records and invalid routes have recovery links.

Details disclosures keep model research, device diagnostics and audit hashes accessible. Mobile navigation stays visible. Columns stack at narrow widths and detection overlays scale with the image. Local fonts, SVG schematics and CSS support the offline demo. [Screenshot index](DEMO.md#v05-guided-demonstration)



**Design Direction:** **Scandinavian Industrial Editorial** — inspired by Wise's calm sage-tinted canvas (`#e8ebe6`), pure white surface-contrast cards (`#ffffff`), warm olive-black ink (`#0e0f0c`), vivid lime CTA (`#9fe870`), chunky `900`-weight display typography paired with crisp `Inter` (`600`/`400`), and generous `24px` (`rounded-xl`) pill geometry—elevated for PyroGate with a **tabular monospace telemetry layer (`JetBrains Mono`)**, a **strict brand-vs-safety color firewall**, and a **polarity-flipped dark hardware-simulation command band**.

---

## 1. Product Design Philosophy

1. **Calm Clarity Over Generic Dark-Neon AI Clutter:** Instead of dark-blue glowing gradient cards, PyroGate opens on a calm sage-tinted canvas (`#e8ebe6`) where pure white `24px`-rounded cards (`#ffffff`) establish effortless visual hierarchy through surface contrast.
2. **3-Second Judge Comprehension:** A split-hero layout puts the problem wedge (`+$8–$40/ton` MRF fire surcharge) and chunky `900`-weight headline on the left, and PyroGate's signature interactive **`ChuteInspectorCard`** (live frame inspection + synchronized `0°`/`90°`/`180°` Digital Twin) on the right.
3. **Strict Brand-vs-Safety Color Firewall:** Vivid Lime (`#9fe870`) is **exclusively** the primary CTA and brand accent—**never** used as a "safe recycle" status indicator. Safety states use dedicated semantic hues (`#2ead4b` Positive Forest for `ALLOW_RECYCLE`, `#ffd11a` Amber for `RESCAN_HOLD`, `#d03238` / `#320707` Crimson/Maroon for `DIVERT_QUARANTINE` and `EMERGENCY_STOP`).
4. **Epistemic Honesty in Every Pixel:** Every inspection, hardware readout, and control renders an unambiguous mode pill (`LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, or `MANUAL TEST INPUT`).

---

## 2. Color System & Tokens

### 2.1 Brand & Primary CTA (Single Brand Accent)
| Token | HEX | Role |
| :--- | :--- | :--- |
| `--colors-primary` (`Wise-Inspired Lime`) | `#9fe870` | Universal primary CTA pill (`Run Inspection`, `Open Interactive Hardware Simulation`, `Export JSONL`) and dark-band display accent. **Never** used as a safety pass indicator. |
| `--colors-primary-active` | `#cdffad` | Primary CTA hover/active highlight. |
| `--colors-primary-neutral` | `#c5edab` | Mid-saturation pressed/selected pill fill. |
| `--colors-primary-pale` | `#e2f6d5` | Soft tint for feature cards and verified-safe positive badges (`ALLOW_RECYCLE`). |

### 2.2 Surfaces & Structural Hairlines
| Token | HEX | Role |
| :--- | :--- | :--- |
| `--colors-canvas-soft` | `#e8ebe6` | Sage-tinted page canvas across hero and primary workspace bands. |
| `--colors-canvas` | `#ffffff` | Pure white interiors for cards, inspector frame, and data surfaces. |
| `--colors-border-subtle` | `#d4d9d1` | Crisp `1px` sage-gray hairline inside dense audit tables and telemetry grids. |
| `--colors-border-strong` | `#0e0f0c` | `1px` ink hairline on signature `ChuteInspectorCard`, inputs, and tertiary outline pills. |

### 2.3 Text Hierarchy (Warm Olive-Cast Ink)
| Token | HEX | Role |
| :--- | :--- | :--- |
| `--colors-ink` | `#0e0f0c` | Default primary ink (near-black with subtle olive warmth), headings, primary button text (`--colors-on-primary`), dark-band canvas. |
| `--colors-ink-deep` | `#163300` | Deep forest ink on `--colors-primary-pale` surfaces. |
| `--colors-body` | `#454745` | Secondary body copy and table descriptions. |
| `--colors-mute` | `#868685` | Captions, placeholders, timestamps, and metadata units. |

### 2.4 Semantic Safety & Telemetry Palette
| State / Role | Token | HEX | Usage |
| :--- | :--- | :--- | :--- |
| **Allow Recycle (`180°`)** | `--colors-positive` / `--colors-positive-deep` | `#2ead4b` / `#054d28` | `ALLOW_RECYCLE` bounding boxes (`#2ead4b`), `badge-positive` text (`#054d28` on `#e2f6d5`), healthy `/healthz`. |
| **Hold / Watchdog (`90°`)** | `--colors-warning` / `--colors-warning-deep` / `--colors-warning-content` | `#ffd11a` / `#b86700` / `#4a3b1c` | `RESCAN_HOLD` (blur `< 80`), `UNCERTAIN` indicator, `COMM_FAULT_SAFE` (`2500 ms` watchdog), `badge-warning` (`#4a3b1c` on `#ffd11a`). |
| **Quarantine / E-Stop (`0°`)** | `--colors-negative` / `--colors-negative-deep` / `--colors-negative-darkest` / `--colors-negative-bg` | `#d03238` / `#a72027` / `#a7000d` / `#320707` | Hazard bounding boxes (`#d03238`), `DIVERT_QUARANTINE` & `EMERGENCY_STOP` callout (`#320707` maroon bg + white/`#ffd11a` text), pressed E-Stop (`#a72027`). |
| **Tertiary / Mode Accents** | `--colors-accent-cyan` / `--colors-accent-orange` | `#38c8ff` / `#ffc091` | Strictly reserved for non-CTA informational tags & Recharts secondary series (`#38c8ff` for `WOKWI SIMULATION` / `DIGITAL TWIN` pill on dark band; `#ffc091` peach for `MANUAL TEST INPUT` / `[SIMULATED IR]` warning tag). |

---

## 3. Typography System

Proprietary `Wise Sans` is **not** licensed or bundled (`TECH_STACK.md`). PyroGate uses open-source geometric substitutes paired with `Inter` and `JetBrains Mono`:

1. **Display Face (`--font-display`):** **`Inter`** at weight **`900` (Black)** (or **`Manrope`** weight **`800`/`900`**) for hero and section display moments—delivering the exact heavy Scandinavian editorial punch without proprietary font violations.
2. **UI & Body Face (`--font-sans`):** **`Inter`** (`400`, `600`) with `font-feature-settings: "calt" 1` for sub-displays, cards, forms, and navigation.
3. **Telemetry & Hash Face (`--font-mono`):** **`JetBrains Mono`** (`500`, `600`) with `font-variant-numeric: tabular-nums` for `ms` latency, confidence scores, Laplacian blur variance, servo angles (`0°`/`90°`/`180°`), ultrasonic distance (`cm`), and `SHA-256` hashes.

| Token | Size (Desktop / Mobile) | Weight | Line Height | Letter Spacing | Use |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `--type-display-mega` | `96px` / `48px` (up to `126px` on wide hero banners) | `900` | `0.85`–`0.92` | `-0.02em` | Hero headline (`Stop battery fires before the baler.`) |
| `--type-display-xl` | `64px` / `40px` | `900` | `0.85` | `0` | Dark Hardware Command band headline |
| `--type-display-md` | `40px` / `28px` | `900` | `0.90` | `0` | Major band / section headlines |
| `--type-display-sm` | `32px` / `24px` | `600` | `1.20` | `-0.03em` | Inter sub-section headings & KPI numerals |
| `--type-display-xs` | `24px` / `20px` | `600` | `1.30` | `-0.02em` | Card titles (`Chute Inspector`, `Digital Twin`) |
| `--type-body-lg` | `20px` / `18px` | `400` | `1.50` | `0` | Hero lead copy |
| `--type-body-md` | `16px` (`strong: 600`) | `400` / `600` | `1.50` | `0` | Default copy, inputs, primary buttons (`600`) |
| `--type-body-sm` | `14px` (`strong: 600`) | `400` / `600` | `1.43` | `0` | Nav links (`600`), table cells (`400`), badges (`600`) |
| `--type-mono-telemetry` | `13px` | `600` | `1.40` | `0` | Latency, confidence, servo degrees, SHA-256 hashes |
| `--type-caption` | `12px` | `400` | `1.33` | `0` | Fine print, model/policy disclaimers |

---

## 4. Spacing, Elevation, Shapes & Responsive Layout

### 4.1 Spacing & Radius Scale
- **Base Grid:** `4px` (`xxs: 2px`, `xs: 4px`, `sm: 8px`, `md: 12px`, `lg: 16px`, `xl: 24px`, `2xl: 32px`, `3xl: 48px`).
- **Canonical Radii:**
  - `--rounded-none`: `0px` (full-bleed alternating sage / white / ink bands)
  - `--rounded-sm`: `8px` (compact inline tags, table filter chips)
  - `--rounded-md`: `12px` (text/file inputs, preset thumbnails)
  - `--rounded-lg`: `16px` (nested sub-panels inside cards)
  - `--rounded-xl`: **`24px`** (canonical radius for **all** primary cards and CTA buttons — zero sharp-cornered buttons)
  - `--rounded-pill` / `--rounded-full`: `9999px` (status badges, circular icon buttons)

### 4.2 Elevation Strategy (Surface Contrast First)
- **Level 0 — Flat:** Band canvas (`#e8ebe6` sage or `#ffffff` white).
- **Level 1 — Hairline Control:** `1px solid #0e0f0c` (`ChuteInspectorCard`, tertiary outline buttons, text inputs) or `1px solid #d4d9d1` (ledger row dividers).
- **Level 2 — Surface-Contrast Card:** `#ffffff` `24px`-rounded card resting on `#e8ebe6` sage canvas (no drop shadows needed; subtle `0 1px 2px rgba(14,15,12,0.04)` optional only on floating toasts/modals).
- **Level 3 — Polarity-Flipped Dark Command Band:** `#0e0f0c` background with `#9fe870` lime accents and `#181a15` elevated inner tiles for the **Wokwi ESP32 Hardware Simulation** band.

### 4.3 Band Rhythm & Responsive Breakpoints
- **Container:** Max width `1240px`, centered, `24px` horizontal gutter (`16px` mobile).
- **Band Alternation (Top to Bottom):**
  1. **Sticky `nav-bar`** (`#ffffff`, `1px` bottom `#d4d9d1`): Wordmark + `Rethinking Waste` pill + `/healthz` dot + Mode Pills + Tab jumps.
  2. **Sage `hero-band`** (`#e8ebe6`): Split desktop grid (`>= 1024px`, `5fr` Left Story + `7fr` Right **`ChuteInspectorCard`**); stacked on Mobile (`< 768px`) and Tablet (`768–1023px`).
  3. **White `content-band`** (`#ffffff`): 4-card KPI & Unit Economics Strip (`#e8ebe6` `card-feature-sage` tiles) + Recharts Risk Timeline.
  4. **Dark `hardware-sim-band-dark`** (`#0e0f0c` polarity-flipped): Dedicated **Wokwi ESP32 Hardware Simulation & Web Serial** section with `#9fe870` primary CTA (`Open Interactive Hardware Simulation`), live 13-field telemetry grid, and `MANUAL TEST INPUT` command bar.
  5. **Sage `ledger-band`** (`#e8ebe6`): White `24px` Audit Ledger Data Table + P2 Quarantine Review Queue (`#ffffff` cards with CSV & YOLO/JSONL export).
  6. **Dark `footer`** (`#0e0f0c` / `#e8ebe6` text): Prototype non-certification disclaimer, dataset/license attributions, repo & Wokwi links.
- **Touch Targets:** Primary & secondary pills use `padding: 12px 24px` with `24px` line-height = **`48px` minimum height** (`WCAG AAA`).

---

## 5. PyroGate Component Specifications

### 5.1 Buttons
- **`button-primary`:** Background `#9fe870`, hover `#cdffad`, active `#c5edab`, text `#0e0f0c` (`16px` weight `600`), `padding: 12px 24px`, `border-radius: 24px`.
- **`button-secondary`:** Background `#e8ebe6` (or `#252721` on dark band with `#ffffff` text), text `#0e0f0c`, `padding: 12px 24px`, `border-radius: 24px`.
- **`button-tertiary`:** Background `#ffffff`, `1px solid #0e0f0c`, text `#0e0f0c`, `padding: 12px 24px`, `border-radius: 24px`.
- **`button-danger-estop`:** Background `#d03238`, pressed `#a72027`, text `#ffffff`, `padding: 12px 24px`, `border-radius: 24px` (used strictly for Emergency Stop trigger).

### 5.2 Signature Interactive Card (`chute-inspector-card`)
- Surface `#ffffff`, `1px solid #0e0f0c` border, `24px` radius, `24px` interior padding.
- **Top Bar:** Source selector pills (`Sample Presets` | `Upload Image` | `Live Webcam`) + active `LIVE AI INFERENCE` pill.
- **Left/Top Stage:** `640x480` image/video canvas with `2px` color-coded bounding boxes (`#d03238` Hazard, `#2ead4b` Clean, `#b86700` Uncertain) + `JetBrains Mono` label badges + Blur Variance bar (`threshold 80.0`). Optional collapsed P3 `[MANUAL TEST INPUT: Simulated Thermal °C]` slider tagged `#ffc091`.
- **Right/Bottom Chute Digital Twin (`ChuteDigitalTwinSVG`):**
  - Mode pill: `DIGITAL TWIN` (`#38c8ff` / `#0e0f0c`).
  - Clean vector Y-chute schematic (zero gradients): rotating baffle (`180ms` ease-out; disabled on `prefers-reduced-motion`) snapping cleanly to `0°` (Left: **QUARANTINE**, `#d03238`), `90°` (Center: **CLOSED / HOLD**, `#ffd11a`), or `180°` (Right: **RECYCLE**, `#2ead4b`), with synchronized virtual Red/Green/Yellow LEDs.
- **Decision Banner:** High-contrast callout (`#320707` maroon bg + white text for `DIVERT_QUARANTINE`; `#e2f6d5` pale green + `#054d28` text for `ALLOW_RECYCLE`; `#ffd11a` amber + `#4a3b1c` text for `RESCAN_HOLD`) showing exact policy reason (`HAZARD:li_ion_cell`, `UNCERTAIN_FAIL_SAFE`, `BLUR_QUALITY_FAIL`, `VERIFIED_CLEAN`).

### 5.3 Dedicated Hardware Simulation Band (`hardware-sim-band-dark`)
- Background `#0e0f0c`, text `#e8ebe6`, inner cards `#181a15` (`24px` radius, `1px solid #2b2e26`).
- **Source Disclosure Header:** Explicitly separates `LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, and `MANUAL TEST INPUT` pills.
- **Primary CTA:** `#9fe870` `button-primary` labeled **"Open Interactive Hardware Simulation"** (`target="_blank"` to public Wokwi URL).
- **13-Field Telemetry Grid (`JetBrains Mono`):** Operating Mode, Wokwi Link, Connection Status (`POLLING` / `STANDALONE` / `DISCONNECTED`), Ultrasonic Distance (`cm`), Servo Angle (`0°`/`90°`/`180°`), Current Decision, Safety State, R/G/Y LED & Buzzer indicators, Last Received Command (`cmd`, `seq`, `age_ms`), Watchdog Status (`OK` / `TIMEOUT 2500ms`), E-Stop Status (`CLEAR` / `LATCHED`), and Last-10 Device Event History.
- **Manual & USB Controls:** Explicitly badged `MANUAL TEST INPUT` buttons (`Queue Q`, `Queue R`, `Queue H`, `E-Stop`, `Reset`) + optional Chromium Web Serial connect button (gracefully disabled with note on Firefox/Safari).

### 5.4 Audit Ledger Table, Quarantine Review & Operational States
- **Audit Ledger Table:** `#ffffff` `24px` card, `1px solid #d4d9d1` row dividers, uppercase `12px` `JetBrains Mono` column headers, tabular numeric alignment for latency/confidence/`$8–$40/t` modeled exposure, and copyable truncated `SHA-256` hash.
- **Quarantine Review Cards (P2):** `24px` `#e8ebe6` card showing cropped thumbnail + `Confirm Hazard` (`button-secondary`) / `Mark Safe` (`button-tertiary`) + `#9fe870` `Export YOLO/JSONL`.
- **Empty / Cold-Start State:** Displays `ChuteInspectorCard` at `90° CLOSED`, `0` incidents, and 4 clickable **Sample Test Frames** (Clean PET Bottle, 18650 Battery, Blurry Frame, Ambiguous Powerbank) + subtle `"Warming up ONNX Runtime (/healthz)..."` pill if initial backend ping > 2s.
- **Error Toast & Fallback:** `#320707` maroon `24px` toast on invalid upload (`400`/`413`/`422`) or Web Serial disconnect—automatically activating Digital Twin fallback without losing inspection history.

---

## 6. Do's and Don'ts (PyroGate Design Guardrails)

### Do
- Reserve `#9fe870` Lime strictly for primary CTAs and dark-band display accents.
- Pair `900`-weight hero displays (`Inter 900` / `Manrope 800`) with `Inter 600/400` and `JetBrains Mono` telemetry.
- Use `24px` (`rounded-xl`) on all cards and pill buttons, with `#e8ebe6` sage vs. `#ffffff` card contrast as the primary elevation cue.
- Dual-code every Red/Green/Yellow state with uppercase text (`QUARANTINE`, `RECYCLE`, `HOLD`), icon, and servo angle (`0°`, `90°`, `180°`) for colorblind accessibility (`>= 4.5:1` WCAG AA contrast).

### Don't
- Don't use `#9fe870` Lime as a "Clean Recycle" badge or bounding box (use `#2ead4b` / `#054d28` on `#e2f6d5` so CTAs and safety semantics never collide).
- Don't place a `#9fe870` button on a `#9fe870` or `#e2f6d5` green background—always place Lime CTAs on `#ffffff`, `#e8ebe6`, or `#0e0f0c`.
- Don't claim proprietary `Wise Sans` is loaded; load open-source `Inter`, `Manrope`, and `JetBrains Mono`.
- Don't use sharp `0px`–`4px` corners on buttons/cards, neon drop-shadows, or unlabelled simulated telemetry.
