# Three-class dataset profile

[Documentation index](../docs/README.md) | [Current implementation checkpoint](../planning/PROTOTYPE_STATUS.md)


**Status on 2026-11-28** · Candidate inventory verified. The dataset is blocked before assembly and training. The class order for a future dedicated head is `li_ion_cell`, `pouch_battery`, `metal_can`.

| Local source | Verified inventory | Focused disposition |
| --- | --- | --- |
| RecyBat24 v3 reviewed originals | 1,790 photos, 378 cylindrical boxes and 1,441 pouch boxes. | Battery core. Use the already grouped development partitions below. Preserve attribution to Ximena Carolina Acaro Chacón, Fabrizio Lo Scudo, Gregorio Cappuccino and Carmine Dodaro under CC BY 4.0. [Publisher](https://zenodo.org/records/15232653) |
| CERBEA terminal review | 89 boxes on 89 photos of 45 identified cells outside the registered terminal evaluation IDs. | Candidate cylindrical supplement from one unresolved capture block. Keep the block together. Preserve the CC BY 4.0 notices and local box changes. [Publisher](https://zenodo.org/records/14878726) · [Review](evidence/v2-composition.json) |
| Commons battery review | 33 cylindrical photos with 68 boxes and 109 pouch photos with 120 boxes. | Keep outside the focused training pool until individual file terms, attribution and physical or conservative grouping are reviewed. Existing creator/title groups are proxies. Vape and powerbank photographs remain research challenges. [Source audit](SEVEN_CLASS_DATA_READINESS.md#4-release-provenance-audit) |
| Drinking Waste mirror | 461 historical can boxes on 461 photos. | Exclude. The image-to-original mapping, upstream rights and annotation grant remain unresolved. Its visual groups are insufficient for specimen and session independence. [Relabeler](https://github.com/PDooDP/opencv_RecyclableWastes_Detection) · [Rights review](SEVEN_CLASS_DATA_READINESS.md#5-release-qualification-follow-up--2026-11-28) |
| RealWaste reviewed originals | 195 photos screened for visible batteries, including 51 beverage-can and 30 food-can candidate views. Zero can boxes and zero established specimen IDs. | CC BY 4.0 images by Sam Single, Saeid Iranmanesh and Raad Raad. Keep the can views out of the clean-negative pool. Review and box eligible cans, review the other 114 views against all supported and unsupported hazards, and keep this unresolved capture block together. [Publisher](https://archive.ics.uci.edu/dataset/908/realwaste) · [Review](evidence/v2-composition.json) |
| Bangladesh and historical composites | 389 reviewed bag photos in the legacy source and 1,200 historical training-only composites. | Exclude from the focused pool. The bag review does not establish suitability as focused clean negatives. Composites lack per-image parent IDs and cannot satisfy genuine mixed-scene coverage. [Source audit](SEVEN_CLASS_DATA_READINESS.md) |

The RecyBat24 core uses the existing seven-class base assignments. This preserves the frozen test partition and the upstream specimen IDs. The source and split annotation hashes and the listed image hashes were checked locally. The RecyBat24 partitions share zero recorded specimen IDs or session keys. The session keys describe the controlled setup per specimen.

| Existing partition | Images | Cylindrical boxes | Pouch boxes | Specimens |
| --- | ---: | ---: | ---: | ---: |
| Training candidates | 1,208 | 247 | 976 | 50 |
| Validation candidates | 280 | 67 | 225 | 12 |
| Reserved historical test | 302 | 64 | 240 | 13 |

The five external E2 manifest hashes, battery-v1 reservation manifest and seven-class test manifest and annotation hashes matched their registrations. Keep every frozen reservation and its known specimen, session and near-duplicate exclusions. The RecyBat24 core inherits the reviewed reservation exclusions from the grouped import. Any later intake must also check against both historical test rosters. Use the [reviewed source preparation](DATA_ACQUISITION.md) and existing manifests to preserve licenses, box verification, image digests and group information. Keep unknown specimen or session IDs unresolved and reserve an entire unresolved capture block together.

There are zero admitted focused can boxes, zero admitted focused hard-negative scenes, zero verified genuine battery-and-can scenes and zero new independent evaluation specimens. The focused profile has no assembled train, validation or test dataset. Collect or document independent can boxes, broader battery views, representative hard negatives and real mixed and occluded scenes before assembling the splits. Explicitly label unsupported-hazard challenge images and keep them outside training background. Freeze a separate evaluation roster by specimen and capture session before training. Start one bounded YOLOX-Nano run from random initialization only after these checks pass. Model weight distribution remains gated by lineage and attribution review. [ADR-019](../planning/DECISION_LOG.md#adr-019--focused-three-class-demonstration-and-qualification)
