# Pretrained detector benchmark

[Documentation index](../docs/README.md) | [Current implementation checkpoint](../planning/PROTOTYPE_STATUS.md)


This was an offline comparison on the existing seven-class validation split. The historical internal holdout and fresh external cohorts were outside the comparison.

## Candidate artifacts

| Candidate | Artifact and terms | Disposition |
| --- | --- | --- |
| Grounding DINO Tiny | Publisher model card lists Apache-2.0 and zero-shot object detection. Revision `a2bb814dd30d776dcf7e30523b00659f4f141c71`. Verified SHA-256 against publisher LFS metadata. Safetensors weights are 689,359,096 bytes. Retain the upstream license and applicable notices for redistribution. [Pinned model card](https://huggingface.co/IDEA-Research/grounding-dino-tiny/tree/a2bb814dd30d776dcf7e30523b00659f4f141c71) · [Upstream license](https://github.com/IDEA-Research/GroundingDINO/blob/main/LICENSE) | Local benchmark |
| OWLv2 base patch16 ensemble | Google lists Apache-2.0 and a research intended use. Revision `cfd3195ba4ea9592eec887ded089f4c08eff231d`. Verified Safetensors weights are 619,918,824 bytes. Retain the upstream license and applicable notices for redistribution. [Pinned model card](https://huggingface.co/google/owlv2-base-patch16-ensemble/tree/cfd3195ba4ea9592eec887ded089f4c08eff231d) | Local benchmark |
| YOLO11n Waste Sorting | Publisher card identifies AGPL-3.0. The 19-class map includes paper, aluminum can, generic bottle, generic battery and conventional cigarette. It lacks separately defined vape, powerbank, pouch and cylindrical classes. The repository ships `best.pt` at 5,485,018 bytes. [Pinned model card](https://github.com/siyad23/waste-sorting-model/blob/ddac13e4a0485e2a84b95d039290c53fd3228988/MODEL_CARD.md) · [Class map](https://github.com/siyad23/waste-sorting-model/blob/ddac13e4a0485e2a84b95d039290c53fd3228988/metadata/classes.json) | Screened. ADR-007 and the checkpoint format constrain integration. |
| E-cigarette Object Detection | Hugging Face has CC BY 4.0 metadata and an empty model card. The only published weights are `ecig-objdet-vfnet.pth` at 787,334,756 bytes. Intended use, model configuration and class mapping are undocumented there. [Pinned files](https://huggingface.co/e-cigarette-marketing-ml/e-cigarette-object-detection/tree/9dc63c416101b6f1ee03b926cf41a33740704da0) | Screened. Checkpoint execution was deferred. |
| Electronic Products Detection | Roboflow lists a Power bank class and a hosted YOLO26 endpoint. The catalog license entry does not establish a downloadable locally authorized weight artifact. The listed inference path requires an API key. [Roboflow catalog](https://universe.roboflow.com/s-workspace-upys1/electronic-products) | Screened. No private artifact or hosted endpoint used. |

## Method

- Use the same 794 validation images and 833 labeled boxes for the frozen YOLOX-Nano graph and each pretrained candidate. Validate dataset and model hashes. Score one-to-one matches at IoU 0.50, with class-aware precision and recall and class-agnostic localization. The pretrained models' source data may overlap public imagery in this validation set.
- Query electronic cigarette, disposable vape, vape pen, portable powerbank, portable battery charger, plastic beverage bottle, paper sheet and cardboard box. Include phrases for cylindrical cells, pouch batteries and metal cans. Score generic bottle detections against the historical proxy labels for appearance only. This cannot confirm PET material.
- Grounding DINO uses a single caption at a 480-pixel short edge and 800-pixel long-edge cap. For each proposed box, average the token scores for each phrase and assign the highest phrase score to its category. OWLv2 uses the publisher's 960 × 960 processor and the highest-scoring text query. Clip boxes to frame bounds and apply class-wise NMS at 0.50. The score sweep is exploratory. Scores from the two models have no shared calibration.
- Time preprocessing, model inference and box decoding after warm-up. Use 794 frames for baseline CPU and auxiliary GPU timings. Use 30 evenly spaced frames for auxiliary CPU and paired measurements. Pair times add the baseline CPU and auxiliary executions on the same frame. These are measurements of both observation stages, before any fusion, routing, API or transport overhead. GPU memory is peak allocated PyTorch memory.

## Validation results

Each cell reports precision and recall, followed by true positives, false positives and false negatives. The 0.35 column is a fixed comparison point for each pretrained model. The previous YOLOX deployment threshold remained 0.55.

| Class | YOLOX at 0.55 | Grounding DINO at 0.35 | OWLv2 at 0.35 |
| --- | --- | --- | --- |
| Cylindrical Li-ion cell | 87.5% / 64.5% · 49/7/27 | 2.4% / 3.9% · 3/120/73 | 90.5% / 50.0% · 38/4/38 |
| Pouch battery | 96.6% / 96.6% · 225/8/8 | 84.0% / 38.2% · 89/17/144 | 97.2% / 45.5% · 106/3/127 |
| Vape | 33.3% / 5.0% · 1/2/19 | 4.5% / 30.0% · 6/127/14 | 26.1% / 30.0% · 6/17/14 |
| Powerbank | 50.0% / 26.7% · 4/4/11 | 0.0% / 0.0% · 0/32/15 | 40.0% / 66.7% · 10/15/5 |
| Plastic bottle proxy | 88.9% / 71.8% · 201/25/79 | 72.8% / 86.1% · 241/90/39 | 96.3% / 74.6% · 209/8/71 |
| Metal can | 91.1% / 75.9% · 41/4/13 | 0.0% / 0.0% · 0/7/54 | 71.4% / 74.1% · 40/16/14 |
| Paper/cardboard | 84.5% / 38.7% · 60/11/95 | 21.6% / 32.9% · 51/185/104 | 33.7% / 21.9% · 34/67/121 |

At those comparison points, class-agnostic localization was 599/833 boxes for YOLOX, 574/833 for Grounding DINO and 508/833 for OWLv2. Their raw hazard proposals appeared on 0/51, 17/51 and 0/51 labeled negative frames respectively. This counts detector observations at the reported thresholds. The safety gate also handles uncertainty and image quality.

Grounding DINO found no correct powerbanks at any of the four thresholds. At 0.25 it recalled 53.5% of paper/cardboard at 10.7% precision. OWLv2 at 0.45 recovered 6/20 vape boxes and 8/15 powerbanks with 37.5% and 47.1% precision respectively. At 0.15, OWLv2 recalled 12/15 powerbanks and generated 79 false powerbank boxes. Those are meaningful class-level leads from small cohorts. They do not establish calibrated confidence, physical independence or material identity. [Grounding DINO measurements](evidence/grounding-dino-tiny-validation.json) · [OWLv2 measurements](evidence/owlv2-base-validation.json)

| Execution path | Grounding DINO run P50 / P95 | OWLv2 run P50 / P95 |
| --- | ---: | ---: |
| YOLOX CPU baseline | 23.17 / 33.74 ms | 22.18 / 34.52 ms |
| Auxiliary CPU | 1,893.12 / 2,632.93 ms | 5,763.56 / 6,973.73 ms |
| Auxiliary RTX 5060 Laptop GPU | 113.19 / 150.01 ms | 344.52 / 407.94 ms |
| Sequential YOLOX CPU and auxiliary CPU | 1,918.28 / 2,674.75 ms | 5,800.90 / 7,009.00 ms |
| Sequential YOLOX CPU and auxiliary GPU | 141.54 / 161.64 ms | 366.75 / 425.65 ms |
| Peak allocated auxiliary GPU memory | 1.16 GiB | 1.82 GiB |

The paired CPU observations alone exceed the 150 ms target by about 18× for Grounding DINO and 47× for OWLv2. Additional normalization, calibration, arbitration and application overhead would still be needed in a deployed hybrid. Keep both auxiliary models in benchmark-only use and the frozen seven-class YOLOX model in the local quarantine-or-hold profile. For a focused qualification MVP, prioritize cylindrical Li-ion cells, pouch batteries and metal cans with fresh representative evaluation. Continue to use diagnostic fixtures for recycling.

## Reproduce locally

Use the existing Windows CUDA environment and local authorized validation files. Fetch the pinned revisions into separate local directories using their exact model names. Download `model.safetensors`, processor/tokenizer files and model configuration. The benchmark rejects mismatched pretrained weight checksums. It loads local files only and disallows remote code.

```powershell
$mlPython = '.\.venv-ml\Scripts\python.exe'
& $mlPython -m pip install 'transformers==4.57.6' 'safetensors==0.7.0'
$env:PYTHONPATH = (Resolve-Path '.tools/yolox').Path + ';' + (Resolve-Path 'backend').Path + ';' + (Resolve-Path '.venv/Lib/site-packages').Path
$env:HF_HUB_OFFLINE = '1'
& $mlPython ml/benchmark_pretrained.py .tools/datasets/seven-class-train-mix .tools/seven-class-run2-best-onnx .tools/pretrained-benchmark/grounding-dino-tiny .tools/pretrained-benchmark/grounding-validation-recheck.json --cpu-samples 30
& $mlPython ml/benchmark_pretrained.py .tools/datasets/seven-class-train-mix .tools/seven-class-run2-best-onnx .tools/pretrained-benchmark/owlv2-base-patch16-ensemble .tools/pretrained-benchmark/owlv2-validation-recheck.json --cpu-samples 30
```
