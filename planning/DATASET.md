# Dataset Engineering & Provenance Specification — PyroGate

## 1. Required Classes & Target Composition

PyroGate requires balanced multi-object bounding-box annotations across all 7 canonical classes (`li_ion_cell`, `pouch_battery`, `vape_device`, `powerbank`, `pet_bottle`, `metal_can`, `paper_cardboard`).

---

## 2. Verified & Candidate Dataset Sources

| Source | Direct URL | Classes Covered | License | Verification & Usability Notes |
| :--- | :--- | :--- | :--- | :--- |
| **TACO (Trash Annotations in Context)** | [https://github.com/pedropro/TACO](https://github.com/pedropro/TACO) | `pet_bottle`, `metal_can`, `paper_cardboard` + cluttered backgrounds | `CC BY 4.0` (data), `MIT` (code) | `CONFIRMED` usable. Rich cluttered scenes; map TACO sub-categories cleanly to canonical classes. |
| **TrashNet** | [https://github.com/garythung/trashnet](https://github.com/garythung/trashnet) | Clean plastic, metal, paper/cardboard | `MIT` (repo) | `CONFIRMED` usable as supplemental clean/augmented samples (avoid overfitting on white backgrounds). |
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
