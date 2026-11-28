# Seven-Class Dataset Acquisition & Readiness Report (V0.2)

## 1. Sources Acquired

All data remains stored locally under `.tools/datasets/` and `.tools/datasets/reviewed-sources/`. Neither third-party datasets nor `CC BY-SA` web photographs are redistributed in Git.

| Source ID | Provenance & Record | License | Canonical Classes Covered | Disjoint vs Frozen E2 |
|---|---|---|---|---|
| `recybat24-v3-trainval` | RecyBat24 v3 (`zenodo.org/records/15232653`), `train` + `val` splits only; `48` visual near-duplicates to reserved E2 cohorts excluded | `CC-BY-4.0` | `li_ion_cell`, `pouch_battery` | Strictly disjoint (E2 `battery-v1` `test2017` & `recybat_prismatic` reserved) |
| `web-hazards-commons-v1` | Visually reviewed Wikimedia Commons photographs across cylindrical Li-ion (`18650`/`21700`/`CR123A`), pouch batteries, vapes/disposables, and powerbanks (`315` images, `422` boxes verified via contact sheets + 10%-grid coordinate sheets) | `CC-BY-SA-4.0` / `CC-BY-4.0` / `CC0` / `Public domain` (per-image metadata preserved) | `li_ion_cell` (`33`), `pouch_battery` (`109`), `vape_device` (`80`), `powerbank` (`93`) | Strictly disjoint (`0` reservation exclusions) |
| `drinking-waste-cc0-mit-v1` | Hugging Face / DrinkingWaste (`introvoyz041/opencv_recyclablewaste_detection`), SHA-256 deduplicated (`163` identical re-indexed pairs removed), greedy background-session grouped (`125` clusters) | `CC0-1.0` (images) / `MIT` (boxes) | `pet_bottle` (`615`), `metal_can` (`461`) | Strictly disjoint |
| `bangladesh-recyclable-paper-v1` | Zenodo `22043339` (`bangladesh_recyclable_waste_dataset.zip`), `Paper`-only images, EXIF normalized, dHash grouped (`225` clusters) | `CC-BY-4.0` | `paper_cardboard` (`767` images, `1,035` boxes) | Strictly disjoint |
| `bangladesh-recyclable-bottle-v1` | Zenodo `22043339`, `Plastic Bottle`-only images (`205` clusters) | `CC-BY-4.0` | `pet_bottle` (`751` images, `1,271` boxes) | Strictly disjoint |
| `bangladesh-recyclable-bag-negative-v1` | Zenodo `22043339`, `Plastic bag`-only images containing zero canonical hazards or recyclables (`194` clusters, `negative_scope: "canonical_empty"`) | `CC-BY-4.0` | `canonical_empty` negatives (`389` images) | Strictly disjoint |

No ZeroWaste (`CC BY-NC 4.0`) or unverified Roboflow (`ROBOFLOW_API_KEY` unset) data was used. All six E2 reservation manifests (`battery-v1/MANIFEST.json`, `cerbea_terminal`, `mixed_waste_unlabeled`, `realwaste_packaging`, `recybat_prismatic`, `xbat_closed_devices`) were enforced via `ml/prepare_seven_class.py --require-e2-reservations` with **0 reservation collisions**.

## 2. Frozen Grouped Split (`.tools/datasets/seven-class-v1`)

Generated deterministically (`seed=42`) across `1,055` connected specimen/session/near-duplicate components (`5,088` real images, `5,623` boxes, `389` verified `canonical_empty` negatives):

| Class / Partition | Train (`3,498` imgs, `287` neg) | Val (`794` imgs, `51` neg) | Test (`796` imgs, `51` neg) |
|---|---|---|---|
| `li_ion_cell` | `256` imgs (`299` boxes) | `59` imgs (`76` boxes) | `69` imgs (`71` boxes) |
| `pouch_battery` | `1,070` imgs (`1,081` boxes) | `233` imgs (`233` boxes) | `245` imgs (`247` boxes) |
| `vape_device` | `51` imgs (`92` boxes) | `14` imgs (`20` boxes) | `15` imgs (`19` boxes) |
| `powerbank` | `67` imgs (`73` boxes) | `14` imgs (`15` boxes) | `12` imgs (`15` boxes) |
| `pet_bottle` | `896` imgs (`1,322` boxes) | `244` imgs (`280` boxes) | `226` imgs (`284` boxes) |
| `metal_can` | `336` imgs (`336` boxes) | `54` imgs (`54` boxes) | `71` imgs (`71` boxes) |
| `paper_cardboard` | `535` imgs (`725` boxes) | `125` imgs (`155` boxes) | `107` imgs (`155` boxes) |

## 3. Train-Only Multi-Scale Mixed Supplement (`.tools/datasets/seven-class-train-mix`)

To balance minority web hazard classes (`vape_device`, `powerbank`, external side-view `li_ion_cell`) and address scale skew (`powerbank` median real crop area `0.70` vs intake scale `0.03-0.30`) without touching held-out data, `ml/augment_train_mixed.py` synthesized `1,200` composite `640x640` scenes **exclusively from `train2017` crops and `train2017` backgrounds** (`+2,236` mixed boxes, bringing `train2017` to `4,698` images / `6,164` boxes).

Both `val2017` (`794` images) and `test2017` (`796` images) remain **100% pure unmodified real photographs**.

## 4. Release provenance audit

Run 1 consumed the expanded `seven-class-train-mix` manifest. The base and expanded manifests, annotation files and original image bytes agree. Totals are 5,088 original images and 5,623 boxes, plus 1,200 training-only composites and 2,236 additional boxes. All 5,088 stored originals matched their source-manifest hashes. The partitions share no recorded image hashes, source-file keys, specimen IDs or session IDs. Every one of the 26 stored near-duplicate links stays within a partition. The importer audit replay returned 5,088 images in 1,055 components with zero collisions against the six frozen E2 reservations. These checks depend on the source identities and similarity thresholds already recorded.

- [RecyBat24 v3](https://zenodo.org/records/15232653) lists CC BY 4.0. Attribute Ximena Carolina Acaro Chacón, Fabrizio Lo Scudo, Gregorio Cappuccino and Carmine Dodaro. The source uses identifiable RecyBat specimens. Coverage is concentrated in its imaging setup.
- The 315 Wikimedia Commons records carry individual file links, artist and license fields under `.tools/datasets/reviewed-sources/web-hazards-v1/source.json`. The inventory includes CC BY-SA 4.0 (155), CC BY-SA 3.0 (61), CC BY 2.0 (37), CC0 (36), public domain (10), CC BY 4.0 (7), CC BY 3.0 (5), CC BY-SA 2.0 (3), and CC BY 2.0 Germany (1). Those are the saved per-file metadata values. File-specific notices and potential image derivatives need review before distributing an artifact. Commons grouping uses creator and normalized title strings, which are inferred groups.
- The [Drinking Waste original](https://www.kaggle.com/datasets/arkadiyhacks/drinking-waste-classification) and [relabeled mirror](https://github.com/PDooDP/opencv_RecyclableWastes_Detection) identify Arkadiy Serezhkin and the relabeler PDooDP. The archived Hugging Face card lists MIT. The imported VOC label is generic `BOTTLE`, and this audit has no per-image join to the original material-specific class labels. The greedy background clusters and per-file specimen strings do not establish physical independence.
- [Shazzad Hossain Mazumder's Bangladesh dataset](https://zenodo.org/records/22043339) lists CC BY 4.0. The archive describes the broad Plastic Bottle class as covering PET beverage bottles, detergent containers and oil jars. Its 751 selected images cannot all be certified PET from the source label. The importer used the class index from the exported YAML and dHash clusters. The groups do not establish physical specimen or capture-session identity. The `canonical_empty` negatives are a plastic-bag cohort, with generic upstream annotations that do not establish absence of every PyroGate class.
- The compositor selects all foreground pixels and backgrounds from `train2017`. The holdout and validation copies retain the base digests. The generator did not record per-composite parent IDs. Cross-source exact byte checks and the stored perceptual links offer partial screening. Crops, re-encodes, and independently uploaded views can still conceal aliases.

The holdout contains 796 photos, 862 labeled boxes, 51 negative scenes, 411 manifest specimen IDs and 246 manifest session IDs. Some IDs represent visual or per-file proxies. A verified physical specimen count is unavailable. Any evaluation on this cohort is an internal grouped holdout and cannot certify PET material accuracy or external generalization. Model redistribution and automated recycling remain gated. Resolve the original-to-mirror bottle mapping, review the Commons file terms, and collect a new rights-cleared holdout with documented specimens, sessions, material IDs, mixed scenes and hard negatives.
