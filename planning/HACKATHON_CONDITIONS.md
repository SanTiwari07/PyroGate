# Hackathon Conditions Intelligence — Arbiter Hacks V1

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Official Event URL:** [https://arbiter-hacks-v1.devpost.com/](https://arbiter-hacks-v1.devpost.com/)  
**Verification Date:** November 28, 2026  
**Access Constraint Note:** Direct automated HTTP scraping of `arbiter-hacks-v1.devpost.com` returned `HTTP 403 Forbidden` (Cloudflare anti-bot verification). Public facts below were gathered from indexed Devpost summaries via search (`SRC-001`..`SRC-005`) and `PyroGate.pdf` (`SRC-016`). Any detail not directly readable without logged-in browser access is marked `UNVERIFIED` or `CONFLICTING` with exact questions to verify with organizers.

---

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Event Overview & Schedule

| Dimension | Finding | Status | Source & Date |
| :--- | :--- | :--- | :--- |
| **Organizer** | Arbiter (with partners AdaptionLabs, Deployxa, AXEIS, SBZ Technology, Open Coding Society, Core Minds) | `CONFIRMED` | `SRC-001`, `SRC-016` (Nov 28, 2026) |
| **Official Event Name** | Arbiter Hacks V1 | `CONFIRMED` | `SRC-001`, `SRC-002` (Nov 28, 2026) |
| **Event Format** | Fully online, global student hackathon hosted on Devpost | `CONFIRMED` | `SRC-001`, `SRC-002` (Nov 28, 2026) |
| **Event Window** | October 20 – December 21, 2026 | `REPORTED` | `SRC-002` (Nov 28, 2026) |
| **Registration Deadline** | Not separately published in indexed snippets; presumed open until submission close | `UNVERIFIED` | Requires Devpost Rules tab check (`OQ-001`) |
| **Submission Deadline (Original TZ)** | December 20, 2026 at 9:00 PM PST (UTC-8); late entries not judged | `CONFLICTING` | `SRC-001` states `9:00 PM PST`; `PyroGate.pdf` p.3 erroneously states `9:00 PM PST (23:59 UTC)`. Note: 9:00 PM PST != 23:59 UTC! |
| **Submission Deadline (UTC & IST)** | If 9:00 PM PST (UTC-8): **Dec 21, 2026 at 05:00 UTC** = **Dec 21, 2026 at 10:30 AM IST**. If 23:59 UTC: **Dec 20, 2026 at 15:59 PST** = **Dec 21, 2026 at 05:29 AM IST**. | `CONFLICTING` | Computed from `SRC-001` vs. `SRC-016` (`ADR-001`) |
| **Judging Dates** | Exact start/end dates of judging window not exposed in indexed search | `UNVERIFIED` | Check Devpost Schedule tab (`OQ-001`) |
| **Result Announcement Dates** | Exact winner announcement date not exposed in indexed search (event window ends Dec 21, 2026 in aggregator) | `UNVERIFIED` | Check Devpost Schedule tab (`OQ-001`) |

---

## 2. Eligibility & Team Rules

| Dimension | Finding | Status | Source & Date |
| :--- | :--- | :--- | :--- |
| **Participant Eligibility** | Students only; beginner-friendly; companies and professional organizations excluded | `CONFIRMED` | `SRC-001`, `SRC-003` (Nov 28, 2026) |
| **Age Restrictions** | Ages 13+ only | `CONFIRMED` | `SRC-001`, `SRC-003` (Nov 28, 2026) |
| **Country Restrictions** | Open globally to eligible countries/territories worldwide ("subject to standard exceptions" — e.g., OFAC/sanctioned regions) | `REPORTED` | `SRC-001` (Nov 28, 2026); verify exact restricted countries list in Devpost Rules |
| **Indian Student Eligibility** | India is not normally excluded from global Devpost student events and event appears on Indian hackathon aggregators (Internshala, StartupGrantsIndia), but must confirm exact Devpost Rules country list | `INFERRED` | `SRC-003`, `SRC-004` (Nov 28, 2026) |
| **College / University Requirements** | Student status required; specific proof method (`.edu` email vs. ID card) not detailed in search snippets | `UNVERIFIED` | Verify in Devpost Rules tab (`OQ-002`) |
| **Team Size** | Solo or team of 1–4 members (`SRC-001` Devpost snippet & PDF); note one search summary mentioned "1 to 4–5 members" | `CONFLICTING` | `SRC-001` (`1–4` in primary Devpost snippet vs `4–5` ambiguity); safe cap = <=4 members |
| **Cross-College Team Eligibility** | No restriction against cross-college teams found in indexed summaries; must verify Official Rules | `UNVERIFIED` | Verify in Devpost Rules (`OQ-002`) |
| **Solo Participation Eligibility** | Explicitly permitted ("solo or team") | `CONFIRMED` | `SRC-001` (Nov 28, 2026) |
| **Registration & Participation Fees** | Free online hackathon on Devpost (no entry fee mentioned) | `INFERRED` | Standard Devpost hackathon model; verify no fee in Rules |

---

## 3. Tracks, Technologies, Code & IP Rules

| Dimension | Finding | Status | Source & Date |
| :--- | :--- | :--- | :--- |
| **Available Tracks** | Two parallel tracks (must choose one): (1) **General Track**, (2) **Theme Track: "Rethinking Waste"** | `CONFIRMED` | `SRC-001`, `SRC-002` (Nov 28, 2026) |
| **Official Problem Statements** | General: open-ended. Theme ("Rethinking Waste"): tools, apps, hardware/CV systems, datasets, or ML models that reduce, sort, or recycle waste more effectively | `CONFIRMED` | `SRC-001`, `SRC-002` (Nov 28, 2026) |
| **Mandatory Technologies** | None mandated across all tracks; any language/stack permitted | `CONFIRMED` | `SRC-002` (Nov 28, 2026) |
| **Sponsor Requirements** | AdaptionLabs & Deployxa provide prize credits; no mandatory use of sponsor APIs verified, though authentic integration strengthens alignment | `UNVERIFIED` | Confirm in Devpost Prizes/Overview (`OQ-006`) |
| **AI Tool Usage Restrictions** | No ban on AI coding assistants or ML models reported, but must verify Official Rules for any disclosure requirement | `UNVERIFIED` | Check Devpost Rules (`OQ-002`) |
| **Previous Project Reuse & Existing Code Restrictions** | Core implementation must occur within the hackathon window; Theme entries cannot bolt waste labels onto older projects | `CONFIRMED` | `SRC-001`, `SRC-016` p.4 (Nov 28, 2026) |
| **Open-Source Libraries & Pretrained Models** | Standard open-source libraries/frameworks permitted in Devpost builds; must comply with upstream licenses (e.g., YOLOv8 AGPL-3.0 vs. Apache-2.0) | `INFERRED` | Check exact third-party asset rule in Devpost Rules |
| **Dataset Restrictions** | Publicly licensed datasets (e.g., TACO CC BY 4.0) permitted; must document attribution and non-commercial restrictions (ZeroWaste CC BY-NC 4.0) | `INFERRED` | Verify dataset rules in Devpost Rules |
| **IP Ownership & Licensing** | Standard Devpost terms leave IP with participants while requiring public repository visibility for judging | `INFERRED` | Verify exact IP clause in Devpost Rules (`OQ-002`) |
| **Repository Visibility** | Public GitHub, GitLab, or equivalent code repository link mandatory (missing repo = ineligibility) | `CONFIRMED` | `SRC-001` (Nov 28, 2026) |

---

## 4. Hardware, Simulation & Submission Requirements

| Dimension | Finding | Status | Source & Date |
| :--- | :--- | :--- | :--- |
| **Hardware Requirements** | Hardware is NOT mandatory; software, ML, datasets, and hardware/CV systems are all eligible | `CONFIRMED` | `SRC-002` (Nov 28, 2026) |
| **Simulation-Based Hardware Demo Eligibility** | Simulated hardware (Wokwi + Digital Twin) is not prohibited in public listings, but must confirm if hardware entries require physical demo vs. simulator | `UNVERIFIED` | Verify with organizers (`OQ-003`) |
| **Video Submission & Duration** | 2 to 3-minute max demo video showing the working project uploaded to YouTube or Vimeo (missing video = ineligibility) | `CONFIRMED` | `SRC-001` (Nov 28, 2026) |
| **Live Presentation Requirements** | Asynchronous Devpost judging via repo, URL, write-up, and video; live pitch round not reported | `UNVERIFIED` | Check Schedule/Rules tab (`OQ-001`) |
| **Mandatory Documentation** | Written description (what it does, how built, next steps) + **Theme Track add-on**: one extra paragraph on targeted waste problem & how success/impact is measured | `CONFIRMED` | `SRC-001` (Nov 28, 2026) |
| **Disqualification Conditions** | Missing public repo, missing demo video, late submission, non-student/corporate entry, submitting pre-existing/non-fresh code, bolted-on waste theme | `CONFIRMED` | `SRC-001` (Nov 28, 2026) |

---

## 5. Judging Criteria & Weightages

| Track | Criterion & Weight | Status | Discrepancy Note |
| :--- | :--- | :--- | :--- |
| **General Track** | Technical Execution (35%), Innovation & Originality (25%), Completeness & Polish (25%), Presentation & Demo Clarity (15%) = **100%** | `CONFIRMED` | Matches `SRC-001` and `PyroGate.pdf` p.4. |
| **Theme Track (Rethinking Waste)** | Impact on Waste Problem (35%), Technical Execution (25%), Feasibility (25%), Presentation & Demo Clarity (**20% in Devpost summary vs. ~15% inferred in PDF**) | `CONFLICTING` | `35 + 25 + 25 + 20 = 105%` in `SRC-001` summary vs. `15%` in `PyroGate.pdf` p.3. Must verify exact rubric on Devpost Judging tab! |

---

## 6. Prizes, Perks, Tax & Logistics

| Dimension | Finding | Status | Source & Date |
| :--- | :--- | :--- | :--- |
| **Total Prize Pool** | Reported **\$7,800 cash + partner credits** (`SRC-001`), or **\$3,800–\$7,800** range (`PyroGate.pdf` p.3) | `CONFLICTING` | Sum of listed cash prizes below (`2200+2200+1600+1600+500`) equals \$8,100 (or \$7,800 + \$300 bonuses); verify Devpost Prizes tab. |
| **1st Place General** | \$2,100 cash + \$100 cash bonus + \$1,000 Adaption Credits + \$1,000 Deployxa Credits (1 winner) | `REPORTED` | `SRC-001` (Nov 28, 2026) |
| **1st Place Theme** | \$2,100 cash + \$100 cash bonus + \$1,000 Adaption Credits + \$1,000 Deployxa Credits (1 winner) | `REPORTED` | `SRC-001` (Nov 28, 2026) |
| **2nd Place General** | \$1,550 cash + \$50 cash bonus + \$1,000 Adaption Credits + \$500 Deployxa Credits (1 winner) | `REPORTED` | `SRC-001` (Nov 28, 2026) |
| **2nd Place Theme** | \$1,550 cash + \$50 cash bonus + \$1,000 Adaption Credits + \$500 Deployxa Credits (1 winner) | `REPORTED` | `SRC-001` (Nov 28, 2026) |
| **3rd Place Prizes** | None listed in Devpost summary (only 1st, 2nd, and 1 Participation Prize) | `REPORTED` | `SRC-001` (Nov 28, 2026) |
| **Participation Prize** | \$500 cash + \$500 Adaption Credits (1 winner) | `REPORTED` | `SRC-001` (Nov 28, 2026) |
| **Prize Distribution Among Team** | Not specified in search snippets | `UNVERIFIED` | Check Devpost Rules (`OQ-002`) |
| **International Prize Eligibility** | Open to all countries except standard Devpost exclusions; payment rails (PayPal/Wise/Tremendous) unconfirmed | `UNVERIFIED` | Verify payout support for India (`OQ-002`) |
| **Payment & Tax Requirements** | Not specified (typically W-8BEN/W-9 tax forms required by Devpost/organizers for payouts) | `UNVERIFIED` | Check Devpost Rules |
| **Certificates / Internships / Mentorship / Incubation / Travel / Visas / Finalist Attendance** | **Zero** certificates, internships, mentorship, incubation, international travel, flights, accommodation, visa support, or in-person finalist attendance are promised or verified in public sources | `UNVERIFIED` (Do NOT assume any exist) | Fully online hackathon (`SRC-001`); no travel perks verified. |
| **Organizer Contact Information** | "Email the hackathon manager" link in sidebar of `arbiter-hacks-v1.devpost.com` (and event Discord if linked inside portal) | `CONFIRMED` | `SRC-001` (Nov 28, 2026) |

---

## 7. Exact Questions to Send Organizers (Before Dec 1, 2026)

Send the following checklist via **"Email the hackathon manager"** on [https://arbiter-hacks-v1.devpost.com/](https://arbiter-hacks-v1.devpost.com/) (or the official event Discord):

1. **Deadline Verification:** "Can you confirm the exact submission deadline timezone—is it December 20, 2026 at 9:00 PM PST (which is December 21 at 05:00 UTC / 10:30 AM IST), and are there separate judging and winner announcement dates?"
2. **Theme Track Rubric Weights:** "On the Rethinking Waste Theme Track, could you clarify the exact percentage weightage for Presentation & Demo Clarity (15% vs. 20%, since 35+25+25+20 sums to 105%)?"
3. **Team & Student Verification:** "Is the maximum team size strictly 4 members, are cross-university teams from India eligible for cash prizes and credits, and what student verification documents are required upon winning?"
4. **Hardware Simulation Policy:** "For the Rethinking Waste track, are browser-based hardware simulations (specifically a live public Wokwi ESP32 simulation + browser Digital Twin paired with real CPU ONNX computer vision) fully accepted alongside or instead of physical hardware?"
5. **Pretrained Weights & Datasets:** "Are standard pretrained vision backbones (such as COCO-pretrained YOLOv8n/YOLOX-nano) fine-tuned on publicly licensed datasets (TACO, Roboflow/Kaggle battery datasets) during the hackathon window permitted if 100% of our application code and training pipeline are written fresh?"
6. **Sponsor Credit Usage:** "Do AdaptionLabs or Deployxa credits require specific integration or account registration before submission, or are they awarded post-judging?"
