# Seven-class acquisition handoff

The five missing classes are still gated for training. Keep supported battery-only coverage and external evaluation read-only. The existing [Roboflow acquisition audit](../planning/DATASET.md#7-v02-acquisition-audit--2026-11-28) records the two versioned COCO download commands. No authorized API key is present in this workspace. Set the key in a local PowerShell session with `$env:ROBOFLOW_API_KEY = Read-Host -MaskInput 'Roboflow API key'`, run only after confirming workspace download access, then clear it with `Remove-Item Env:ROBOFLOW_API_KEY`. Save the exports outside Git.

| Class | Verified source evidence | Required intake |
| --- | --- | --- |
| vape_device | Roboflow `david-workspace/battery-and-vape/1` advertises relevant boxes and CC BY 4.0. Original image rights and specimen groups could not be established from catalog data. | Authorized COCO export, depositor and base-image rights records, source device IDs, and a review of vape boxes. Team-owned inert shells with session IDs are an alternative. |
| powerbank | Roboflow `electronic-waste/electronic-waste-dataset/5` advertises a powerbank class and CC BY 4.0. XBAT+ RGB uses enclosed WEEE categories and cannot replace it. | Authorized COCO export, original image permissions, sample and session IDs, and a review for powerbanks versus other electronics. |
| pet_bottle | FORTH RECLAIM explicitly documents PET in conveyor imagery. A ranged inspection found 5,000 JPEG files and no annotation files. The Bangladesh source uses generic Plastic Bottle labels. | Obtain box and PET material labels tied to image IDs plus sequence/capture records. Generic visually similar plastic is insufficient. |
| metal_can | FORTH documents aluminum imagery in its conveyor release. Original RealWaste photographs include a broad metal category under CC BY 4.0. Its UCI archive ignored the suffix byte range and only the cardboard prefix was inspected. | Review verified separate metal images for actual cans, annotate boxes, and establish physical-item or capture grouping. Keep a separate reserved can-negative set. |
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
& $mlPython ml/prepare_seven_class.py .tools/pyrogate-seven-v1 @($sourceManifests.FullName) @reserveArgs
```

[FORTH RECLAIM](https://zenodo.org/records/10972941) · [RealWaste, Single, Iranmanesh and Raad](https://doi.org/10.24432/C5SS4G) · [Bangladesh Recyclable Waste](https://zenodo.org/records/22043339)
