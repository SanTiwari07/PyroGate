# Seven-class acquisition handoff

[Documentation index](../docs/README.md) | [Current implementation checkpoint](../planning/PROTOTYPE_STATUS.md)


Release-qualified additions are still needed for the seven-class pool. Preserve the historical evaluation reservations. The authorized COCO export commands and required source records are in [Required inputs for the next intake](#required-inputs-for-the-next-intake).

| Class | Verified source evidence | Required intake |
| --- | --- | --- |
| vape_device | Roboflow `david-workspace/battery-and-vape/1` advertises relevant boxes and CC BY 4.0. Original image rights and specimen groups could not be established from catalog data. | Authorized COCO export, depositor and base-image rights records, source device IDs, and a review of vape boxes. Team-owned inert shells with session IDs are an alternative. |
| powerbank | Roboflow `electronic-waste/electronic-waste-dataset/5` advertises a powerbank class and CC BY 4.0. XBAT+ RGB uses enclosed WEEE categories and cannot replace it. | Authorized COCO export, original image permissions, sample and session IDs, and a review for powerbanks versus other electronics. |
| pet_bottle | FORTH RECLAIM explicitly documents PET in conveyor imagery. A ranged inspection found 5,000 JPEG files and no annotation files. The Bangladesh source uses generic Plastic Bottle labels. | Obtain box and PET material labels tied to image IDs plus sequence/capture records. Generic visually similar plastic is insufficient. |
| metal_can | FORTH documents aluminum imagery in its conveyor release. Original RealWaste photographs include a broad metal category under CC BY 4.0. V2 verified the author's pinned JPEGs and reviewed 81 beverage- and food-can views. Independent item and capture IDs are unavailable. | Review verified separate metal images for actual cans, annotate boxes, and establish physical-item or capture grouping. Keep a separate reserved can-negative set. |
| paper_cardboard | The original RealWaste collection is CC BY 4.0, and 20 publisher cardboard/packaging images were CRC-verified and visually reviewed as negative controls. Bangladesh provides paper annotations and a CC BY 4.0 source record. | Hold the reviewed 20 files out of training. For new samples, verify the object is paper/cardboard, inspect boxes, and record capture provenance and groups. |

Do not infer rights from a label on a republished collection. Record the photographer/depositor, source version, original image rights, training permission, redistribution terms, image checksum, physical item aliases and capture session. Different views or exports of the same item keep the same stable specimen ID. For photos created by the team, use inert demonstration objects and store a signed attribution/permission record with the original images.

## Preparing the next pool

The importer expects one reviewed COCO JSON and one source manifest per source. A manifest declares:

- Source fields `source_id`, `record_url`, `license`, `attribution`, `provenance`, `redistribution_terms`, `training_permission_verified: true`, and `purpose: "training_pool"`.
- Relative `image_dir` and `annotations`, `annotation_sha256`, and a `class_map` from original COCO category names to observed canonical classes.
- An `images` object keyed by COCO file name. Each entry records `sha256`, `specimens` (array of stable IDs), `session` (stable capture ID), `rights_verified: true` and `boxes_verified: true`. Use globally namespaced IDs and resolve known cross-source aliases. Convert authorized YOLO boxes to pixel-space COCO xywh during source preparation and retain the original export.

Pass the historical battery test and every registered evaluation manifest with `--reserve`. The importer checks image and box integrity, prevents reuse by hash and grouping IDs, screens exact and near duplicates, and keeps linked specimens and sessions in the same approximate 70/15/15 partition. It emits YOLOX-compatible COCO files and refuses to write a seven-class dataset until every split can contain all seven classes. The structural minimum of three groups per class is an integrity check. Adequate training coverage requires further review.

```powershell
$mlPython = '.\.venv-ml\Scripts\python.exe'
$sourceManifests = Get-ChildItem .tools/datasets/reviewed-sources -Recurse -Filter source.json
$reserveArgs = @('--reserve', '.tools/datasets/battery-v1/MANIFEST.json')
Get-ChildItem .tools/e2-cohorts -Recurse -Filter manifest.json | ForEach-Object {
    $reserveArgs += @('--reserve', $_.FullName)
}
& $mlPython ml/prepare_seven_class.py .tools/seven-class-intake.json @($sourceManifests.FullName) --profile seven --audit-only --require-e2-reservations @reserveArgs
```

[FORTH RECLAIM](https://zenodo.org/records/10972941) · [RealWaste, Single, Iranmanesh and Raad](https://doi.org/10.24432/C5SS4G) · [Bangladesh Recyclable Waste](https://zenodo.org/records/22043339)

## Dataset V2 acquisition and review

| Source | Verified intake | Limits and rights |
| --- | --- | --- |
| [CERBEA Zenodo record 14878726](https://zenodo.org/records/14878726) | Publisher checksums verified for `images.zip` and `Data_cells.csv`. Seeded per-brand sampling selected 45 distinct 18650 IDs from 318 non-reserved IDs in the source table. The reviewer accepted 89 proposed terminal boxes and omitted `10000012_C.png` after the contour check failed. | CC BY 4.0, attributed to Daniel Hernández de la Iglesia, Carlos Chinchilla Corbacho, Jorge Zakour Dib, Vidal Alonso Secades and Alfonso José López-Rivero. Both annotated variants are end views from one bench. Session IDs were unavailable and one conservative block covers this intake. |
| [RealWaste publisher record](https://doi.org/10.24432/C5SS4G) and [authors' pinned image tree](https://github.com/sam-single/realwaste/tree/156e8e9154eeb163df30fcfd767f55b19633bb06/RealWaste) | Verified Git blob SHA-1 and local SHA-256 for 237 original JPEGs (198 metal and 13 each cardboard, paper and plastic). Visually reviewed all seven contact sheets and accepted 195 battery-free views. Ambiguous objects, including potential aerosol or electronic items, were omitted. | CC BY 4.0, attributed to Sam Single, Saeid Iranmanesh and Raad Raad. The original categories are image-level. Item and session identity, material of generic plastic bottles, and seven-class boxes are unavailable. Keep the intake in one unresolved audit-only block. The 20 reserved packaging filenames were excluded from acquisition. |

For both sources, retain attribution and a license link and describe the added review or annotations when sharing adapted data. The [CERBEA approval roster](evidence/v2-cerbea-review.txt), [RealWaste approval roster](evidence/v2-realwaste-review.csv) and [composition](evidence/v2-composition.json) are versioned. Originals, contact sheets and the generated source manifests stay under `.tools/datasets`.

From the checkout root, this replays V2 with the publisher's `images.zip` and `Data_cells.csv` staged under `.tools/datasets/14878726`. The draft and audit commands expect fresh output paths. Use the frozen cohort paths from the existing independent evaluation.

```powershell
$mlPython = '.\.venv-ml\Scripts\python.exe'
$datasets = '.tools/datasets'
$cohorts = '.tools/e2-cohorts'
& $mlPython ml/fetch_realwaste_v2.py "$datasets/realwaste-v2-originals" "$cohorts/realwaste_packaging/manifest.json"
& $mlPython ml/prepare_v2_review.py cerbea-draft "$datasets/14878726" "$datasets/v2-cerbea" "$cohorts/cerbea_terminal/manifest.json"
& $mlPython ml/prepare_v2_review.py cerbea-reviewed "$datasets/v2-cerbea" ml/evidence/v2-cerbea-review.txt
& $mlPython ml/prepare_v2_review.py realwaste-contact "$datasets/realwaste-v2-originals" "$datasets/v2-realwaste-review"
& $mlPython ml/prepare_v2_review.py realwaste-reviewed "$datasets/realwaste-v2-originals" ml/evidence/v2-realwaste-review.csv "$datasets/v2-realwaste-review"
$reserveArgs = @('--reserve', "$datasets/battery-v1/MANIFEST.json")
Get-ChildItem $cohorts -Directory | Sort-Object Name | ForEach-Object {
    $reserveArgs += @('--reserve', (Join-Path $_.FullName 'manifest.json'))
}
& $mlPython ml/prepare_seven_class.py "$datasets/v2-composition.json" "$datasets/v2-cerbea/source.json" "$datasets/v2-realwaste-review/source.json" --profile battery --audit-only --require-e2-reservations @reserveArgs
Get-FileHash "$datasets/v2-composition.json" -Algorithm SHA256
```

| V2 artifact | SHA-256 |
| --- | --- |
| RealWaste acquisition roster | `12261353046aa51c13c8a2b6d561844b1f20080ad1701aca94e2db6abdaa6e4a` |
| CERBEA reviewed COCO | `4cce6b24834102d675de747918f6eeda58ce6b77c746197b1cfc28aef017f701` |
| RealWaste reviewed COCO | `fb29615a92768a60dc49341a397e04aa35a09c9478927242eed74ac35d228c6c` |
| V2 composition | `78aee641f3899b048f1c9ae51647f898968b9f2d1c866c51d735c6827024a9f7` |

A two-class source may declare `negative_verified: true` and `negative_scope: "battery_free"` only after a reviewer confirms that no battery or unsupported hazard is visible. Use empty annotations and retain any known item and capture IDs. Seven-class negatives require `canonical_empty` and no visible canonical targets. A source with unresolved capture identity can use `purpose: "review_candidate"` for audit only. The two audited V2 cohorts have this status. Use `training_pool` after resolving rights, annotations and grouping. If negatives are present, the splitter requires one or more independent negative groups in each partition.

### Required inputs for the next intake

- **Vape and powerbank.** An account with download access should supply the authorized COCO exports and original image rights and provenance. Include the source license and attribution, original filename-to-specimen and session mapping, and reviewed vape or powerbank boxes. Use the commands below for the exact [Battery and Vape v1](https://universe.roboflow.com/david-workspace/battery-and-vape/dataset/1) and [Electronic Waste Dataset v5](https://universe.roboflow.com/electronic-waste/electronic-waste-dataset/dataset/5) versions.
- **Cylindrical, pouch and mixed scenes.** Provide links to existing original research images or authorized archives and reviewed COCO boxes under `.tools/datasets/reviewed-sources/<source-id>/`. No external pouch source with verified identity, rights, and adequate grouping was admitted. Supply side and oblique cylindrical views across sizes, scales, wrapper designs, clutter, occlusion and lighting, independently photographed genuine pouch cells and labeled battery-plus-recyclable scenes. Provide original per-image specimen and capture IDs and permissions, and identify a separate untouched source or capture cohort for release evaluation. Use existing photographs for real batteries and mark inert demonstration props distinctly.
- **Cans, paper and PET.** Supply additional authorized images and the original physical item and session IDs using the same folder layout. Include an independently grouped mix of intact and crushed cans, tubes, packaging, caps, reflective objects, empty trays/chutes and recycling clutter. The reviewed RealWaste candidates cover 81 can views toward the proposed 200 and have unknown item independence. Supply pixel-space boxes for all visible paper, cardboard, metal cans and verified PET bottles. Include material evidence for PET. The [FORTH RECLAIM record](https://zenodo.org/records/10972941) is a lead for PET, pending image-level boxes, PET identity and capture sequence records. The [Bangladesh record](https://zenodo.org/records/22043339) has paper labels and generic plastic bottle labels. TACO and TrashNet remain subject to their earlier image-level rights and grouping review. [Source audit](../planning/DATASET.md#7-v02-acquisition-audit--2026-11-28)

Run the authorized exports in a Python environment with the Roboflow SDK. Keep the key in the local PowerShell session.

```powershell
$env:ROBOFLOW_API_KEY = Read-Host -MaskInput 'Roboflow API key'
try {
    python -c 'import os; from roboflow import Roboflow; rf=Roboflow(api_key=os.environ["ROBOFLOW_API_KEY"]); rf.workspace("david-workspace").project("battery-and-vape").version(1).download("coco", location=".tools/datasets/vape-v1")'
    python -c 'import os; from roboflow import Roboflow; rf=Roboflow(api_key=os.environ["ROBOFLOW_API_KEY"]); rf.workspace("electronic-waste").project("electronic-waste-dataset").version(5).download("coco", location=".tools/datasets/powerbank-v5")'
} finally {
    Remove-Item Env:ROBOFLOW_API_KEY
}
```

After writing reviewed `source.json` and COCO files, run the [intake validation command](#preparing-the-next-pool) with `--profile seven` for full canonical labels or `--profile battery` for verified two-class sources. Pass the frozen E2 reservations plus any new test reservations. Review the composition and capture blocks before producing the grouped split.

### Release intake handoff · 2026-11-28

No Roboflow key or authorized exports were available. Both versioned catalogs display CC BY 4.0. The published descriptions of the additional e-waste candidates checked during this pass lack dedicated vape and powerbank classes. No source was admitted. [Battery and Vape v1](https://universe.roboflow.com/david-workspace/battery-and-vape/dataset/1) · [Electronic Waste v5](https://universe.roboflow.com/electronic-waste/electronic-waste-dataset/dataset/5) · [Custom Bangladeshi E-Waste](https://data.mendeley.com/datasets/77383kmdnw/1) · [MMEWaste](https://zenodo.org/records/17239217)

1. Have a team member with download access use the COCO commands above and retain the original files and export version. Request the original photographer and image URL or archive path, the original-image and annotation grants, model redistribution terms, and the mapping from exported images to parent originals, physical items and capture sessions. Hold any unresolved records for review.
2. Build the training intake around new vape and powerbank products, capture sessions, views and scales. Aim for 150–300 useful real photos per weak hazard class and for paper/cardboard, plus broader cylindrical views and roughly 100 real mixed photographs where feasible. Record unique specimens and sessions alongside image counts. Review all boxes and negative labels. Use only existing licensed research photography for genuine battery scenes when available and label team-collected inert prop scenes separately.
3. Collect a separate final cohort before predictions, including material-confirmed PET with evidence tied to each physical item. Aim for at least 50 independent specimens per weak hazard class where practical. Reserve the cohort and the historical holdout against training and validation. Keep camera bursts and all views sharing a physical item or capture session together. [Evaluation intake and freeze protocol](INDEPENDENT_EVALUATION.md#fresh-external-cohort--release-protocol)
4. Run the existing importer into a new versioned directory. Screen exact hashes and perceptual near-duplicates against every preserved reservation, then review source aliases, re-encodes and crops. Record parent IDs for any new synthetic derivatives and use training parents only. [Source provenance and PET disposition](SEVEN_CLASS_DATA_READINESS.md#5-release-qualification-follow-up--2026-11-28)

### Bounded autonomous review · 2026-11-28

Two original CC0 photographs were retrieved for review outside Git. Both decoded successfully and their exact hashes were absent from the historical seven-class pool. Bounding boxes, near-duplicate screening and independent specimen identity remain unverified. Neither was admitted for training or evaluation.

| Photo | Rights and origin | SHA-256 |
| --- | --- | --- |
| Une cigarette électronique | Benoît Prieur, own work, CC0. [File record](https://commons.wikimedia.org/wiki/File:Une_cigarette_%C3%A9lectronique.jpg) | `7cfa316d19348fb5890dfbff575b1b911b8084bebe55624aaec289d07938d7e8` |
| IMG of power bank | حسين ادم حسين, own work, CC0. [File record](https://commons.wikimedia.org/wiki/File:IMG_of_power_bank.jpg) | `2033787e0a333344b1b84b2b5dba59af6964cf1f7fca49827a82b8278ac80587` |

- KNR–PET–7 is a CC BY 4.0 candidate with publisher-declared industrial PET labels and YOLO boxes. The public file listing returned HTTP 502 and the item-level evidence and physical grouping could not be checked. FORTH's updated RGB and hyperspectral PET record also needs specimen-linked material and grouping evidence. [KNR–PET–7](https://data.mendeley.com/datasets/5x9bzrk9ch/1) · [FORTH RECLAIM](https://zenodo.org/records/11504415)
- SpectralWaste is a CC BY 4.0 cardboard candidate with semantic masks and continuous conveyor capture. The sample API returned HTTP 500. No evidence established specimen independence or instances from the paper/cardboard masks for this intake. SortWaste includes cardboard and PET labels, with product grouping and training rights still unverified in this review. Neither candidate provides a documented mixed battery-and-recyclable test cohort. [SpectralWaste](https://zenodo.org/records/10880544) · [SortWaste](https://sortwaste.di.ubi.pt/)
- The e-cigarette screen study draws from retail images and a Roboflow source and releases its data on request. This did not establish reuse rights for original retail images. The earlier Roboflow access audit remains the record for the two original candidates. [Research paper](https://doi.org/10.1093/ntr/ntag125)

The Bangladesh archive MD5 matched the Zenodo publisher record. The preparation script uses the pinned record's Shazzad Hossain Mazumder attribution for new review outputs. It respects the cached export's YAML class order, retains generic bottle labels and avoids certifying bag images as canonical negatives. Visual clusters are labeled as such. The frozen training and evaluation manifests remain historical inputs. [Bangladesh publisher record](https://zenodo.org/records/22043339)

Excluding Drinking Waste and unresolved Commons material leaves the documented RecyBat24 battery coverage plus recyclable candidates such as Bangladesh paper. This subset lacks verified vape, powerbank, PET, can and genuine mixed-scene coverage for a seven-class release. The two CC0 photographs do not change that conclusion. The historic ONNX distribution decision remains open. [Lineage review](SEVEN_CLASS_DATA_READINESS.md#5-release-qualification-follow-up--2026-11-28)
