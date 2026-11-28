# Dataset Engineering & Provenance Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Required Classes & Target Composition

PyroGate requires balanced multi-object bounding-box annotations across all 7 canonical classes (`li_ion_cell`, `pouch_battery`, `vape_device`, `powerbank`, `pet_bottle`, `metal_can`, `paper_cardboard`).

---

## 2. Verified & Candidate Dataset Sources

| Source | Direct URL | Classes Covered | License | Verification & Usability Notes |
| :--- | :--- | :--- | :--- | :--- |
| **TACO (Trash Annotations in Context)** | [TACO repository](https://github.com/pedropro/TACO) | Candidate boxes for bottles, cans, and paper/cardboard plus clutter | MIT (code). Check original image rights individually. | `PARTIAL` Official annotations acquired. A clear-plastic label alone cannot establish PET material. |
| **RecyBat24 v3** | [Zenodo record 15232653](https://zenodo.org/records/15232653) | `li_ion_cell` from cylindrical LIBs, `pouch_battery` from pouch LIBs | CC BY 4.0 (dataset record) | Original-image archive separate from supplied augmentations. Group photos by battery specimen. Prismatic cells are outside ADR-003 and require explicit handling during sample selection. |
| **TrashNet** | [TrashNet repository](https://github.com/garythung/trashnet) | Clean plastic, metal, paper/cardboard | MIT (repo) | Candidate for supplemental labeling. Image-level classification labels do not supply detection boxes. |
| **ZeroWaste** | [https://github.com/Dingding99/zerowaste](https://github.com/Dingding99/zerowaste) | Cluttered MRF belt recyclables | `CC BY-NC 4.0` | `CONFIRMED` Non-Commercial only! Use ONLY if strictly non-commercial hackathon evaluation is documented, or omit to preserve clean commercial compatibility (`OQ-008`). |
| **Roboflow Universe Battery / E-Waste Sets** | [https://universe.roboflow.com/](https://universe.roboflow.com/) | `li_ion_cell`, `pouch_battery`, `vape_device`, `powerbank` | Dataset-specific (`CC BY 4.0`, `CC0`, etc.) | **Audit Required Day 1:** Verify each dataset's exact download URL, license tag, and bounding-box quality before ingestion (`TASK-004`). |
| **Kaggle Battery Vision Sets** | [https://www.kaggle.com/](https://www.kaggle.com/) | Cylindrical/pouch cells | `CC0` / `CC BY-SA` | **Audit Required Day 1:** Filter out BMS time-series tabular sets; verify image sets actually contain bounding-box labels (`SRC-014`). |
| **Team Safe Prop Photography** | Local capture (`data/raw/custom_safe/`) | Inert AA/18650 props, intact sealed powerbanks, empty clean vapes/shells, cans, bottles | Team-authored (`CC0` / repo license) | **Mandatory Safety Rule below.** |

---

## 3. Critical Safety Rules for Local Data Collection

**STRICT PROHIBITION:** The team **MUST NOT** handle, photograph, puncture, heat, or manipulate swollen, damaged, leaking, shorted, or energized lithium-ion/LiPo batteries to collect training or demo images.
- **Safe Alternatives Allowed:**
  1. Intact, undamaged consumer cells/powerbanks stored safely at room temperature or discharged/inert dummy cell props.
  2. Publicly licensed open-source imagery of swollen/damaged pouch cells from audited research/Roboflow datasets (with attribution).
  3. Clearly labeled synthetic/printed prop cutouts or clean tabletop compositions over cluttered cardboard/plastic backgrounds.

---

## 4. Annotation Format, Splits & Data Leakage Prevention

- **Canonical Annotation Format:** Standard YOLO `.txt` (`class_id x_center y_center width height`, normalized `[0.0, 1.0]`).
- **Splits:** `70% Train` / `15% Validation` / `15% Holdout Test`.
- **Leakage Prevention Rules:**
  - Group consecutive video frames or multi-angle bursts of the **same physical item** into the **same split** (group-by-item/session ID, never random per-image shuffle of burst frames!).
  - Deduplicate near-identical public images via perceptual hash (`pHash` / `dHash`) before splitting.
  - Holdout test set (`15%`) must include real cluttered multi-object scenes and shiny aluminum can hard negatives, and must never be touched during augmentation or hyperparameter sweeps.

---

## 5. Hard-Negative Mining & Edge Cases

- **Primary Confuser:** Crushed and intact aluminum beverage cans (`metal_can`) share cylindrical geometry and metallic specular highlights with `18650`/`21700` `li_ion_cell`s. Include >=200 varied-angle/crushed can examples plus unlabeled background negatives (empty chute, hand motion).
- **Edge Cases:** Partial occlusion beneath paper scraps, low-light chute shadows, small disposable vapes vs. large brick powerbanks, multiple objects in one frame (one bottle + one battery).

---

## 6. Labeling Guidelines, Versioning, Privacy & Limitations

- **Labeling Rules:** Tight bounding boxes around entire visible hazard body; if >=30% of a battery is visible under paper, label the visible portion as hazard class; ignore background table patterns.
- **Versioning:** Store `data/MANIFEST.json` recording dataset source URLs, licenses, image counts per class, and `SHA-256` checksum of split index files (do not commit GBs of raw images into Git; document deterministic download + prep script).
- **Privacy:** Local prop photos must contain hands/tabletop chute only—no faces, personal IDs, or shipping addresses on cardboard boxes.
- **Limitations:** Public datasets may under-represent regional Indian vape/powerbank brands; mitigated via small safe local prop set + active-learning JSONL export loop.

## 7. V0.2 acquisition audit · 2026-11-28

| Source | Observed evidence | Remaining work |
| :--- | :--- | :--- |
| [RecyBat24 v3](https://zenodo.org/records/15232653) by Acaro Chacón, Lo Scudo, Cappuccino, and Dodaro | Acquired the 262,839,713-byte CC BY 4.0 originals archive and matched Zenodo MD5 `c5d716dd4ebca52c98c8bdbb860e6498`. The audit decoded 2,828 JPEGs and verified 2,871 COCO boxes against image dimensions and category IDs. There are 473 cylindrical, 1,738 pouch, and 660 prismatic boxes. One cylindrical image (`14_2_2_cyl.jpg`) has zero boxes and needs review. | Use the original archive and group by specimen before assigning splits. The upstream train and validation folders share 57 pouch and 22 prismatic specimen IDs. Reuse is restricted to samples with a verified canonical mapping. |
| [TACO annotations at `70479ad`](https://github.com/pedropro/TACO/blob/70479ad9adc3da971a8ae75ac97eb1026910eec7/data/annotations.json) | The 1,500 image records have 715 blank license fields, 319 marked only `CC`, and 466 marked `ODBL (c) OpenLitterMap & Contributors`. The annotations include COCO boxes for food/drink cans, paper/cardboard categories, and clear/other plastic bottles. | Trace individual image rights and credit, confirm material where it affects the mapping, then collect the verified subset. |
| [Battery and Vape v1](https://universe.roboflow.com/david-workspace/battery-and-vape/dataset/1) | Catalog advertises CC BY 4.0 and a vape label. The export API returned HTTP 401 without credentials and the version URL returned HTTP 403 from this environment. The public dataset description does not document image provenance or capture groups. | Obtain an authorized export and original-source records, or use team-owned labeled photos of inert props with specimen/session IDs. |
| [Electronic Waste v5](https://universe.roboflow.com/electronic-waste/electronic-waste-dataset/dataset/5) | Catalog advertises CC BY 4.0 and a `powerbank` class. The export API returned HTTP 401 without credentials and the version URL returned HTTP 403 from this environment. | Obtain an authorized export and original-source records, or use team-owned labeled photos of inert props with specimen/session IDs. |

The next training input is a rights-verified set covering all seven labels, with enough independent specimens for the 70/15/15 split and a held-out set containing cluttered scenes and can hard negatives. Keep source grouping and exact/near-duplicate links across exports before assigning splits. The candidate rows above are acquisition leads and the project does not yet have a complete trainable corpus.

The battery archive had zero byte-identical JPEGs. Whole-image 64-bit dHash at Hamming distance ≤5 flagged 704,873 cross-split pairs out of 1,999,347, so treat those matches as review candidates. Use specimen IDs first and review image similarity around the annotated objects before merging independent specimens. The originals include 29 cylindrical and 59 pouch specimen IDs.

Download `recybat24.tar.gz` from the v3 Zenodo record and run the audit against the downloaded file. The script also verifies the local SHA-256 recorded during acquisition. [Zenodo files and license](https://zenodo.org/records/15232653)

```powershell
.\.venv-ml\Scripts\python.exe ml/audit_recybat24.py .tools/datasets/RecyBat24-v3-originals.tar.gz
```

## Experimental battery subset

The RecyBat24 originals were regrouped by specimen with seed 42. The visually reviewed unlabeled cylindrical image contains a visible object and was excluded. The 660 prismatic images were excluded. SHA-256 and conservative object-crop similarity checks found zero cross-specimen duplicate links in the selected images. The check targets nearly identical crops; it cannot prove independence beyond the source specimen identifiers. Full file checksums and exclusions are in the generated MANIFEST.json. The compact committed snapshot is in [battery-v1-splits.json](../ml/battery-v1-splits.json).

| Split | Images | Specimens | Cylindrical boxes | Pouch boxes |
| --- | ---: | ---: | ---: | ---: |
| Train | 1509 | 62 | 339 | 1199 |
| Validation | 329 | 13 | 59 | 270 |
| Held out | 329 | 13 | 75 | 269 |

The subset uses COCO format for YOLOX, with category IDs 0 and 1 from ADR-003. The held-out set represents two battery categories under the source capture setup.

### Focused follow-up for the five missing classes

Counts are publisher counts unless described as inspected. Independent specimen counts remain unverified for these candidates.

| Source | Rights, availability, and evidence | Decision |
| --- | --- | --- |
| [Bangladesh Recyclable Waste v1](https://zenodo.org/records/22043339) | CC BY 4.0 record for the publisher's public-space photographs. Inspected the ZIP directory and actual YOLO configuration via byte ranges. Each partition contains 2,842 images and the publisher reports 6,076 objects. Labels are Paper, Plastic Bottle, Plastic bag, and Plastic waste. | Lead for paper. Inspect boxes and capture groups. Require material evidence for PET. Attribution and change notices apply if sharing a subset. |
| [SortWaste](https://sortwaste.di.ubi.pt/) | Original sorting-line video with 5,261 labeled frames. Project publishes COCO/YOLO files and counts of 16,806 PET, 1,437 Metal and 2,156 Cardboard boxes. The data link serves a ZIP. The project and repository did not establish an explicit dataset reuse grant. | Confirm training and redistribution permission first, then filter PET and Metal to bottles and cans and group by video sequence. |
| [Mendeley Bottles v1](https://data.mendeley.com/datasets/tksn2jrckf/1) | CC BY 4.0 record for 548 real-scene images with YOLO boxes for plastic_bottle and tetra_pak. Box count, original image credit and PET material are unverified. | Leave pending material and original-image verification. |
| [Mendeley re-annotated TrashNet](https://data.mendeley.com/datasets/f6y37w8hxb/1) | CC BY 4.0 record for YOLO polygons over 2,527 upstream images, including 600 paper, 405 cardboard and 415 metal images. Exact box counts and original image rights remain unverified. | Paper/cardboard lead. Check original rights and label quality, and review metal images for actual cans. |
| [PackDet](https://huggingface.co/datasets/industoai/PackDet) | Public Hugging Face files, 847 image rows and CC BY-NC 4.0. Retrieved the taxonomy and a normalized polygon label. Includes plastic_bottle, can and carton_beverage. Total polygon count and PET material are unverified. | Excluded from the permissive corpus because of the noncommercial terms. |
| [Kaggle E Waste Image Dataset](https://www.kaggle.com/datasets/akshat103/e-waste-image-dataset) | The JSON metadata returned Apache 2.0 and class folders sourced from public and proprietary collections. No vape/powerbank box inventory or original image grant was established. | Excluded pending original-image permissions and suitable detection labels. |
| [Vassey et al. e-cigarette project](https://github.com/e-cigarette-marketing-ml/e-cigarette-object-detection) | Academic repository provides label guidelines and points to trained weights. Images came from Instagram and TikTok. No original-image and box export with a reuse grant was established. | Excluded pending an authorized dataset release. |

The [independent acquisition handoff](../ml/DATA_ACQUISITION.md) records newly verified external image sources, the secured export steps, and the seven-class intake format.

To fetch the Roboflow COCO exports after obtaining access, install the Roboflow SDK separately and set ROBOFLOW_API_KEY in that environment. Review the original images, licenses and groups before ingestion.

```powershell
python -c 'import os; from roboflow import Roboflow; rf=Roboflow(api_key=os.environ["ROBOFLOW_API_KEY"]); rf.workspace("david-workspace").project("battery-and-vape").version(1).download("coco", location=".tools/datasets/vape-v1")'
python -c 'import os; from roboflow import Roboflow; rf=Roboflow(api_key=os.environ["ROBOFLOW_API_KEY"]); rf.workspace("electronic-waste").project("electronic-waste-dataset").version(5).download("coco", location=".tools/datasets/powerbank-v5")'
```

## 8. Dataset V2 review intake

The versioned review intake contains 284 screened images, 89 boxes and 45 identified physical battery specimens across two conservative capture blocks. Both source records are CC BY 4.0. The battery set is limited to one CERBEA terminal bench and 18650 cells. The battery box area p10, p50 and p90 are 20.86%, 21.29% and 21.76% of the image. CERBEA supplied 45 A-terminal and 44 C-terminal views. One C view was rejected during contour review. All 89 retained boxes are for single, end-on cylindrical cells. The other 195 images are single pieces of packaging, household metal or fragments and contain zero visible hazards. The audit contains zero pouch images, mixed hazard scenes, synthetic images and inert props. [Composition audit](../ml/evidence/v2-composition.json)

The two source manifests are audit-only candidates. RealWaste contributes 51 beverage-can views, 30 food-can views, 77 foil or other metal views, 26 paper/cardboard views and 11 plastic packaging or cap views. There are no established independent RealWaste specimen or capture IDs. The can counts are image counts. The paper, can and plastic views have no canonical seven-class boxes or PET material mapping.

The 70/15/15 split remains pending. Require sufficient supported-class representation and negatives in each split, stable specimen and capture metadata, and a separately preregistered holdout. The importer verified the six frozen manifests and screened all admitted images against their reserved bytes, known groups and near-duplicate signatures. CERBEA specimen aliases exclude every view of the original 42 IDs. Future CERBEA terminal regression measurements would share a source and setting with V2 intake. [Source replay and intake requirements](../ml/DATA_ACQUISITION.md#dataset-v2-acquisition-and-review)

## Seven-class audit checkpoint

The frozen source snapshot contains 5,088 originals, 5,623 boxes and 389 negatives. An additional 1,200 composites contributed 2,236 training-only boxes. Annotation and image digests, the partition overlap checks, and the six E2 reservations were replayed. The release still needs a reliable per-image PET mapping, reviewed redistribution rights, and independent specimen and session records for representative external validation. Preserve the scored internal holdout and collect a fresh external cohort before any renewed release claim. [Source and partition audit](../ml/SEVEN_CLASS_DATA_READINESS.md)
