# Arbiter Hacks V1 Submission Checklist — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Hard Official Deadline:** December 20, 2026 at 9:00 PM PST (`Dec 21 05:00 UTC` / `Dec 21 10:30 AM IST`, verify countdown in Devpost portal!)  
**Team Internal Submission Target:** December 19, 2026 at 23:59 IST

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Eligibility & Administrative Verification

- [ ] **Registration Verified:** All team members registered on [https://arbiter-hacks-v1.devpost.com/](https://arbiter-hacks-v1.devpost.com/) (`SRC-001`).
- [ ] **Team Size & Eligibility (`HC-003`, `HC-004`):** Strictly `1–4` students aged `13+` (no corporate entities); cross-college & India eligibility verified in Devpost Rules tab (`OQ-002`).
- [ ] **Single Track Selected (`HC-005`):** **Rethinking Waste** Theme Track selected exclusively.

## 2. Code, Freshness & Licensing Evidence

- [ ] **Public Repository (`HC-006`):** Public GitHub repository link active and tested in incognito browser.
- [ ] **Clean-Room Git History (`HC-001`, `HC-002`):** Zero commits or copied files from `EcoLoop` or `SmartDustBin`; creation date >= Nov 28, 2026.
- [ ] **Git Author Hygiene:** Only human team contributors in `git log` (no AI co-author tags).
- [ ] **License & Attribution (`HC-010`, `HC-011`):** Root `LICENSE` matches chosen detector (`ADR-007`); `THIRD_PARTY_NOTICES.md` credits `TACO` (`CC BY 4.0`), `TrashNet` (`MIT`), `Wokwi`, and any audited battery datasets.
- [ ] **Root `README.md`:** Includes problem summary, architecture diagram, measured Precision/Recall/Latency table, hardware BOM, local setup, deployed URLs, and Wokwi public link.

## 3. Working Prototype, Wokwi & Testing Evidence

- [ ] **Deployed Live App (`NFR-003`):** Public Vercel frontend + Dockerized backend URLs verified in incognito with `0` `localhost` calls and `/healthz` returning `200 OK`.
- [ ] **Public Wokwi Simulation (`§11.10`):** Public Wokwi ESP32 project URL opens and runs in anonymous browser; dashboard **"Open Interactive Hardware Simulation"** link verified.
- [ ] **All 8 Simulation Scenarios Tested (`AC-016`):** Evidence logs and screenshots committed in `wokwi/PyroGate/evidence/`.
- [ ] **Software Test Suite Passed (`AC-019`):** `pytest` + `Vitest` + `pip-audit` executed after final edit with results recorded accurately in `TESTING.md`.
- [ ] **Honest Labeling Verified (`HC-012`):** `LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, and `MANUAL TEST INPUT` clearly distinguished; zero fabricated metrics or fake sensor claims.

## 4. Devpost Write-Up & Media Assets

- [ ] **Project Title & Tagline:** Clear, memorable (`PyroGate — Edge-AI Lithium-Ion Battery & Hazard Chute Interdictor`).
- [ ] **Devpost Write-Up (`HC-008`):** Explains Inspiration, What it does, How we built it, Challenges, Accomplishments, What we learned, What's next, **plus mandatory Waste-Problem & Impact-Measurement paragraph**.
- [ ] **Screenshots:** High-res captures of (1) Live Hazard Quarantine Detection + Digital Twin, (2) Clean Recycle, (3) Hardware Simulation Panel, (4) Wokwi ESP32 Circuit, (5) Audit Ledger & Quarantine Queue.
- [ ] **Demo Video (`HC-007`):** Uploaded to YouTube/Vimeo, public/unlisted, **strictly `2:00–3:00` duration (`<= 180s`)**, showing real working app + Wokwi simulation.
- [ ] **Sponsor Integrations Documented:** Note AdaptionLabs JSONL active-learning export and Deployxa `Dockerfile` / `/healthz` readiness accurately without overclaiming unverified APIs.

## 5. Final Submission & Post-Submission

- [ ] **Submit Draft Early:** Submit complete packet by **Dec 19, 2026**; double-check final URLs in Devpost preview.
- [ ] **Confirmation Saved:** Save Devpost submission confirmation email/screenshot before **Dec 20, 2026 9:00 PM PST**.
- [ ] **Post-Submission:** Keep public repo, deployed container, and Wokwi project live and unmodified through judging period; prepare student ID/tax forms (`W-8BEN`) if selected for prizes (`OQ-002`).
