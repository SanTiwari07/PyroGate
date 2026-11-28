# Problem Statement — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Official Hackathon Problem Statement vs. Our Interpretation

### 1.1 Official Organizer Problem Statement (Arbiter Hacks V1 — Rethinking Waste Track)

- **Track Name:** Theme Track — **Rethinking Waste** (`CONFIRMED` via indexed Devpost listings, [SRC-001](./REFERENCES.md), [SRC-002](./REFERENCES.md)).
- **Official Prompt Summary:** Build tools, applications, hardware/computer-vision systems, datasets, or ML models that help people or systems reduce, sort, or recycle waste more effectively. Theme entries must make waste impact central (not bolted on) and include a mandatory paragraph explaining the specific waste problem targeted and how success/impact is measured.
- **Verification Note:** Exact verbatim prose of the Devpost Overview/Rules tab could not be directly scraped due to Cloudflare protection (`OQ-001` in [OPEN_QUESTIONS.md](./OPEN_QUESTIONS.md)).

### 1.2 PyroGate Interpretation of the Problem

Most student waste-tech projects interpret "sorting waste" as consumer-facing classification of plastic bottles versus paper cups. PyroGate interprets the highest-leverage bottleneck in modern recycling systems as **safety-critical hazard interdiction**: preventing misplaced lithium-ion batteries and e-waste ignition sources from entering dry recycling compaction and shredding pipelines, where a single undetected cell can ignite tons of recovered cardboard and plastic, destroy sorting infrastructure, and raise insurance costs across the entire recycling value chain.

---

## 2. Specific Problem Addressed by PyroGate

Unmarked or improperly discarded cylindrical lithium-ion cells (`18650`, `21700`, `AA` lithium), flat/swollen lithium-polymer pouch batteries, disposable vapes, and portable powerbanks are routinely dropped into municipal single-stream recycling bins, apartment dry-waste chutes, and campus drop-off kiosks. When compacted in collection vehicles or crushed inside Material Recovery Facility (MRF) shredders and balers, internal short circuits trigger rapid thermal runaway, igniting surrounding dry paper, cardboard, and plastics.

---

## 3. Root Cause Analysis

1. **Sensor Blindness in Low-Cost Smart Bins:** Existing low-cost student/DIY smart bins rely on resistive moisture probes (which treat dry lithium cells identically to dry paper/plastic) or ultrasonic distance sensors alone (which detect presence but not hazard chemistry/geometry).
2. **Prohibitive Cost of Industrial Vision & X-Ray Systems:** Commercial AI belt-monitoring and X-ray sorting platforms (`Greyparrot`, `Recycleye`, `INNER`) require \$50,000–\$250,000+ capital expenditure, pneumatic manifolds, or radiation shielding—pricing out small MRFs, transfer stations, and municipal drop-off kiosks.
3. **Late Detection Downstream:** Post-shredder thermal cameras inside MRFs detect elevated heat or smoke *after* mechanical puncture and thermal runaway have already started inside dense material piles.
4. **Consumer Confusion & Lack of Physical Interlocks:** Disposable vapes and embedded-battery devices look like ordinary plastic/metal packaging to hurried users; passive signage does not physically block hazardous items from entering dry-waste compactors.

---

## 4. Existing Workflow vs. PyroGate Workflow

### Existing Municipal / Kiosk Workflow
1. User drops item (including hidden vape or powerbank) into open recycling chute or curbside bin.
2. Item falls unscreened into dry-waste bin/hopper.
3. Compaction truck blade or MRF primary shredder crushes the battery alongside dry cardboard/plastic.
4. Thermal runaway ignites surrounding combustibles; facility triggers emergency shutdown, fire suppression, and contaminated-load landfill diversion.

### Proposed PyroGate Workflow
1. Item enters low-velocity intake chute throat; HC-SR04 ultrasonic sensor detects presence (`< 15 cm`).
2. Edge RGB camera captures frame; backend checks Laplacian blur quality (`>= 80.0`) and runs CPU ONNX detection.
3. Deterministic safety state machine evaluates detections: hazards (`conf >= 0.55`) and uncertain detections (`[0.35, 0.65)`) trigger immediate `DIVERT_QUARANTINE` (`0°` servo flap, Red LED, buzzer); verified clean recyclables (`conf >= 0.70`) open `ALLOW_RECYCLE` (`180°`, Green LED).
4. SHA-256 hashed incident record is persisted for operator review and active-learning dataset export.

---

## 5. Stakeholders

| Stakeholder | Pain Point | How PyroGate Helps |
| :--- | :--- | :--- |
| **MRF Operators & Owners** | +\$8–\$40/t insurance surcharge, equipment downtime, plant fire liability ([SRC-007](./REFERENCES.md)). | Pre-compaction upstream diversion and documented audit logs. |
| **Sanitation Drivers & Floor Workers** | Truck cab/hopper fires and exposure to toxic hydrofluoric acid (HF) fumes ([SRC-007](./REFERENCES.md)). | Intercepts ignition sources before hydraulic compaction. |
| **Municipalities & Haulers** | Emergency landfill diversion fees (~\$62–\$65/t) when fire-damaged loads are rejected ([SRC-007](./REFERENCES.md)). | Preserves dry-stream purity and prevents load-wide contamination. |
| **Property / Casualty Insurers** | Unpriced lithium-battery fire exposure driving MRF coverage withdrawals. | Quantifiable chute-level interdiction logs and verifiable safety policies. |
| **Campus / Apartment Drop-Off Users** | Uncertainty over where vapes/powerbanks belong. | Instant physical gate feedback and clear hazard alert. |

---

## 6. Current Solution Limitations

- **Passive Analytics Tools (`Greyparrot`):** Monitor composition over belts without physical upstream chute actuation.
- **High-Speed Robotic Arms (`Recycleye`):** Optimized for dry commodity picking on wide MRF belts at high capex.
- **Closed Smart Bins (`CleanRobotics TrashBot`, `Bin-e`):** \$5,000–\$10,000+ proprietary units designed around general waste streams rather than retrofit fire-quarantine chutes.
- **Moisture-Based DIY Bins (`SmartDustBin` legacy):** Completely unable to distinguish dry lithium batteries from dry recyclables.

---

## 7. Quantitative Evidence

| Metric | Value | Source & Verification Status |
| :--- | :--- | :--- |
| **MRF Fire Frequency** | Average ~18 fires/year per MRF; catastrophic fires (>\$10M damage) impact ~1% of MRFs annually | `CONFIRMED` — National Academies report ([SRC-007](./REFERENCES.md)) |
| **MRF Insurance Penalty** | +\$8–\$40 per ton recycled added to \$100–\$200/ton base MRF processing costs | `CONFIRMED` — National Academies report ([SRC-007](./REFERENCES.md)) |
| **U.S. Curbside Contamination** | ~25% average contamination rate; 50% national recycling goal by 2030 | `REPORTED` — U.S. EPA benchmarks cited in `PyroGate.pdf` p.9 (`SRC-008`, verify exact EPA URL) |
| **Landfill Tipping Cost** | ~\$62–\$65 per ton MSW landfill tipping fee | `REPORTED` — Cited in `PyroGate.pdf` p.9 (`SRC-008`, verify EREF annual report) |
| **India E-Waste Volume (FY 2024–25)** | 1,397,955.59 MT (~1.398M MT) generated; 70.71% formally collected/recycled (~29.29% / ~409k MT outside formal channelization) | `CONFIRMED` — CPCB / PIB Parliamentary reply ([SRC-009](./REFERENCES.md)) |

---

## 8. Why the Problem Matters & Why Proposed Solution Is Necessary

A single lithium-ion battery fire can destroy millions of dollars in sorting equipment, injure workers, force contaminated recyclables into landfills, and make recycling facilities uninsurable. Downstream smoke detection reacts too late. Only **upstream, pre-compaction interdiction** at intake points can prevent ignition energy from meeting dry combustibles—and it must cost tens of dollars, not hundreds of thousands, to scale across kiosks, transfer stations, and small MRFs.

---

## 9. Why AI and Hardware Are Both Justified

- **Why AI (Object Detection) Is Required:** Dry batteries, vapes, and powerbanks share identical moisture (`~0%`), weight ranges, and presence profiles with aluminum cans and plastic bottles. Visual classification and bounding-box localization in cluttered frames cannot be solved reliably by ultrasonic, moisture, or simple color-threshold sensors.
- **Why Deterministic Software + Embedded Hardware Are Required:** Probabilistic AI alone cannot safely actuate mechanical gates because low-confidence or motion-blurred frames could pass a battery into recycling. Coupling ONNX perception with a deterministic safety state machine, a physical diverter servo, ultrasonic drop sensing, and a hardware watchdog ensures safe defaults even when inference or connectivity fails.

---

## 10. Measurable Outcomes

1. **Detection Performance:** Measure Precision, Recall, and F1 on a held-out multi-object test set (target: `>= 80%` hazard recall at `<= 150 ms` P95 CPU latency).
2. **Fail-Safe Guarantee:** 100% deterministic quarantine or rescan-hold routing on blurred (`blur_var < 80`), uncertain (`[0.35, 0.65)`), or timed-out (`> 2500 ms` watchdog) events.
3. **Traceable Impact Accounting:** Every inspected item records processing latency, decision reason, estimated avoided insurance exposure (explicitly modeled from National Academies \$8–\$40/t bounds), and SHA-256 audit hash.
