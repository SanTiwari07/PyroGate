# Business Model & Commercialization Path — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Epistemic Labeling Rule:** All market sizing estimates, pricing tiers, and potential facility savings below are **hypothetical projections and unvalidated commercial assumptions** anchored strictly to verified MRF cost benchmarks ([SRC-007](./REFERENCES.md)), not guaranteed financial outcomes.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Target Market & Customer Segments

1. **Primary Beachhead (Early Adopters):** University campuses, apartment Resident Welfare Associations (RWAs), and municipal drop-off kiosks running dry-waste/e-waste intake chutes.
2. **Secondary Segment (B2B Industrial):** Small-to-midsize Material Recovery Facilities (MRFs) and municipal transfer stations lacking \$100k+ robotic belt sorters.
3. **Indirect Ecosystem Beneficiaries:** Property/casualty MRF insurers and municipal waste haulers facing truck compaction fires.

---

## 2. Value Proposition & Verified Cost Anchor

- **Verified Cost Problem (`CONFIRMED`, `SRC-007`):** National Academies research reports base MRF sorting costs of **\$100–\$200/ton** and lithium-battery fire insurance premium surcharges of **+\$8–\$40/ton recycled**, with an average of ~18 fires/year per MRF.
- **PyroGate Value Proposition:** Moves detection upstream to low-velocity intake chutes using a sub-\$50 retrofit sensor/baffle kit plus local CPU ONNX inference—preventing ignition sources from entering dry paper/cardboard compactors while creating auditable hazard logs.

---

## 3. Proposed Revenue Model & Unit Economics (Unvalidated Projections)

- **Hardware Layer (Open Core / Low-Margin Retrofit):** Open-source hardware schematic + optional pre-assembled ruggedized chute retrofit kit (`~$35–$50` target prototype BOM; commercial IP65 industrial enclosure BOM not yet priced).
- **Software / SaaS Layer *(Hypothetical Pricing)*:** **\$29–\$79/month per chute** for fleet incident analytics, active-learning model updates, and insurer-ready compliance audit exports.
- **Cloud Compute Cost Structure:** Because ONNX inference runs locally at the edge (`CPU`), cloud servers ingest compact JSON metadata/event hashes rather than continuous video—keeping marginal cloud compute cost near **\$0/frame**.
- **Illustrative Payback Calculation *(Hypothetical)*:**
  - *Assumption:* A single chute gate protects a hypothetical `5 tons/day` dry stream (`~150 tons/month`) exposed to the documented `+$8–$40/ton` insurance surcharge (`SRC-007`).
  - *Modeled Exposure Addressed:* `5 t/day × $8–$40/t = $40–$200/day` (`$1,200–$6,000/month` in theoretical facility-wide surcharge exposure if battery contamination were eliminated).
  - *Caveat:* Actual insurer premium discounts require multi-facility actuarial proof and certified industrial hardware; **no insurer discount contract has been validated yet**.

---

## 4. Adoption Strategy & Pilot Path

1. **Phase 1 (Months 1–3 Post-Hackathon):** Open-source hardware/software pilot at 2–3 university campus recycling kiosks (shadow-mode logging first, then live inert diversion).
2. **Phase 2 (Months 4–9):** Integrate low-cost inductive/eddy-current coil sensors to detect foil-wrapped batteries beneath thin paper layers; partner with municipal e-waste haulers for transfer-station trials.
3. **Phase 3 (Months 10+):** Industrial certification exploration (UL/IP65 enclosures, pneumatic actuator interface) and insurer pilot programs using aggregated regional contamination datasets.

---

## 5. Commercial Limitations

- Current prototype is uncertified hobbyist hardware (`ESP32` + `SG90/MG995`) unsuitable for outdoor/dusty 24/7 MRF environments without industrial enclosures and pneumatic actuators.
- RGB vision cannot penetrate sealed black garbage bags (requires Phase 2 sensor fusion).
- If `YOLOv8n` (`AGPL-3.0`) is retained, commercial closed-source SaaS distribution requires either an Ultralytics Enterprise License or migrating to Apache-2.0 `YOLOX-nano` (`ADR-007`).
