# Hackathon Compliance Matrix — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Event:** Arbiter Hacks V1 (Rethinking Waste Track)  
**Compliance Mandate:** Zero disqualification risk, 100% clean-room original code, verified dataset/model licensing, and transparent evidence retention.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Clean-Room Development Strategy (vs. `EcoLoop` & `SmartDustBin`)

`PyroGate.pdf` audited two older repositories (`kanishkasalgude/EcoLoop` and `SanTiwari07/SmartDustBin`). Directly submitting, forking, or superficially relabeling either repository would violate Arbiter Hacks V1's fresh-code and authentic-waste-theme rules.

### Permitted vs. Prohibited Transfer Matrix

| Asset | Permitted Clean-Room Transfer | Prohibited (Disqualification Risk) |
| :--- | :--- | :--- |
| **`EcoLoop`** | Domain fluency in React + Vite + Recharts UI layout and Python CV workflow patterns. | Copying `SocietyDashboard.jsx`, `server.js`, `MINC_best.keras`, `models.py`, git history, or localhost Ollama routes. |
| **`SmartDustBin`** | Domain fluency in HC-SR04 ultrasonic object-drop triggering and servo chute-angle concepts. | Copying `Smart_Dust_Bin.ino`, moisture pin `A0` logic, or presenting an existing sketch as new code. |
| **PyroGate Repo** | Brand-new `git init` repository created after hackathon planning approval, 100% newly authored FastAPI, ONNX, React, and ESP32 Wokwi code. | Pushing commits onto an old repository or backdating commits. |

---

## 2. Rule-by-Rule Compliance Matrix

| Rule ID | Official Rule / Requirement | Source | Applicable PyroGate Component | Compliance Strategy | Required Evidence | Status | Owner | DQ Risk |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `HC-001` | Core implementation must occur within hackathon window (Oct 20 – Dec 20, 2026) | `SRC-001`, `SRC-016` | Entire Git repository | Initialize fresh public repo `PyroGate`; develop cleanly from Nov 28 onward. | Clean `git log` showing creation date & incremental commits. | `CONFIRMED` | Orchestrator / All | **HIGH** |
| `HC-002` | Theme entries cannot bolt waste labels onto older projects | `SRC-001` | Product scope & architecture | Build waste fire-interdiction as core system from Day 1; never fork `EcoLoop`. | Fresh codebase & architecture centered on battery interdiction. | `CONFIRMED` | Product / Arch | **HIGH** |
| `HC-003` | Participants must be students aged 13+ (no corporates) | `SRC-001`, `SRC-003` | Team roster | Verify every team member holds valid student ID / enrollment proof; exclude non-students. | Student IDs / `.edu` emails ready for organizer check. | `CONFIRMED` | Team Lead | **HIGH** |
| `HC-004` | Team size 1–4 members (solo or team) | `SRC-001` | Devpost team registration | Keep team strictly <= 4 registered members on Devpost before deadline. | Devpost team roster screenshot. | `CONFIRMED` | Team Lead | **HIGH** |
| `HC-005` | Submit to only ONE track (Rethinking Waste) | `SRC-001`, `SRC-002` | Devpost submission | Select **Rethinking Waste** exclusively at registration/submission. | Devpost submission confirmation receipt. | `CONFIRMED` | Team Lead | **MEDIUM** |
| `HC-006` | Public code repository URL mandatory (GitHub/GitLab) | `SRC-001` | GitHub repo | Ensure repo visibility is `Public`, includes `README.md`, license, and setup instructions. | Incognito browser check of repo URL. | `CONFIRMED` | DevOps | **CRITICAL** |
| `HC-007` | 2–3 minute max working demo video on YouTube/Vimeo | `SRC-001` | Demo video | Produce crisp 2m45s video (`<= 3:00` strictly) showing live AI, Digital Twin, and Wokwi ESP32. | Public/unlisted YouTube URL tested in incognito (`<= 180s`). | `CONFIRMED` | Demo Lead | **CRITICAL** |
| `HC-008` | Written description + mandatory waste-problem & impact-measurement paragraph | `SRC-001` | Devpost write-up | Draft structured Devpost story with dedicated "Waste Problem & Impact Measurement" section. | Reviewed copy matching `SUBMISSION_CHECKLIST.md`. | `CONFIRMED` | Docs Lead | **HIGH** |
| `HC-009` | Submission before Dec 20, 2026 9:00 PM PST (late entries not judged) | `SRC-001` | Release schedule | Internal submission lock on Dec 19, 2026 (34+ hrs early); re-verify Devpost countdown timer. | Timestamped Devpost submission confirmation email. | `CONFLICTING` (Verify TZ) | Team Lead | **CRITICAL** |
| `HC-010` | Model & third-party library license compliance | `SRC-015`, `SRC-018` | Detector (`YOLOv8n` vs `YOLOX-nano`), `FastAPI`, `React` | Follow `ADR-007`: either use Apache-2.0 `YOLOX-nano`/`RT-DETR` under MIT repo OR document AGPL-3.0 compliance clearly if using Ultralytics YOLOv8n. | `LICENSE` + `THIRD_PARTY_NOTICES.md` + dataset attributions. | `INFERRED` | Security / ML | **MEDIUM** |
| `HC-011` | Dataset license & non-commercial restriction compliance | `SRC-011`..`SRC-013` | Training datasets | Use `TACO` (CC BY 4.0) and `TrashNet` (MIT); avoid `ZeroWaste` (CC BY-NC 4.0) if commercial compatibility is desired, or disclose NC restriction explicitly. | `DATASET.md` provenance table & repo attribution. | `CONFIRMED` | AI/ML Lead | **MEDIUM** |
| `HC-012` | Honest demo & simulation disclosure (no fake sensor/AI claims) | `SRC-016` + Prompt §11 | Dashboard UI, Wokwi, Video | Clearly badge `LIVE AI INFERENCE`, `WOKWI SIMULATION`, `DIGITAL TWIN`, `PHYSICAL HARDWARE`, `MANUAL TEST INPUT`. | UI audit + video voiceover/captions. | `CONFIRMED` | UI / QA | **HIGH** |
| `HC-013` | Wokwi simulation permitted for hardware demonstration | Prompt §11.9 | `wokwi/PyroGate/` | Confirm with organizers (`OQ-003`); ensure public Wokwi URL + Browser Digital Twin work remotely. | Organizer reply or Rules check + working public URLs. | `UNVERIFIED` | Team Lead | **LOW-MED** |
| `HC-014` | No AI tools listed as human Git contributors / author integrity | Prompt §9 | Git config | Configure human team member Git identities only; do not add AI agents as Git co-authors if prohibited. | `git shortlog -sn` audit before submission. | `CONFIRMED` | DevOps | **LOW** |

---

## 3. Evidence Retention Checklist

Maintain the following verifiable records in the repository and team drive from Day 1:

1. **Repository Creation Proof:** GitHub repo creation timestamp (`>= Nov 28, 2026`) and clean commit history from initial scaffold commit.
2. **Dataset Provenance Manifest:** Exact source URLs, download dates, and license tags for every training/evaluation image (`data/MANIFEST.md`).
3. **Model Training Logs:** Reproducible training scripts, hyperparameter YAML, validation metrics output, and ONNX export checksums (`SHA-256`).
4. **Test & Simulation Evidence:** Saved `pytest` XML/text reports and Wokwi `wokwi-cli` / browser simulation logs & screenshots in `wokwi/PyroGate/evidence/`.
5. **Third-Party Notices:** `THIRD_PARTY_NOTICES.md` crediting TACO, TrashNet, Wokwi, FastAPI, ONNX Runtime, and chosen detector architecture.
