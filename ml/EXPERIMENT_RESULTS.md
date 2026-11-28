# PyroGate battery detector recovery

Measurements at confidence 0.55 and IoU 0.50 unless stated. Recall, precision, misses and false positives in the table count class-agnostic battery localizations. Per-class metrics use class-aware matching. E0 and E2 use specimen-disjoint validation for checkpoint comparison. E1 fits and scores the same small diagnostic sample.

| Experiment | Architecture and initialization | Data / duration | SGD strategy | mAP50 | mAP50–95 | Hazard recall | Precision | FN | FP | CPU P95 | ONNX size | Status |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| E0 validation rerun | YOLOX-nano, random | Battery v1, 8 epochs | Constant 0.00125, clip 10 | 3.12% | 0.54% | 0.30% | 3.70% | 328 | 26 | — | — | Historical comparison on the same validation split |
| E0 historical held-out | YOLOX-nano, random | Battery v1, 8 epochs | Constant 0.00125, clip 10 | 3.57% | 0.63% | 0% | 0% | 344 | 34 | 32.86 ms | 3.73 MB | Preserved historical result, 13 held-out specimens |
| E1 clipped | YOLOX-nano, random | 24 training images, 160 updates | Constant 0.00125, clip 10 | 0% | 0% | 0% | Undefined | 25 | 0 | — | — | Control for the clipping comparison |
| E1 unclipped | YOLOX-nano, random | Same 24 training images, 480 updates including resume | Constant 0.00125, unclipped | 99.66% | 47.71% | 96% | 96% | 1 | 1 | — | — | Demonstrates learning on the training sample |
| E2 | YOLOX-nano, random | Battery v1 | Constant 0.00125, unclipped | — | — | — | — | — | — | — | — | Running the matched eight-epoch comparison |
| E3 | YOLOX-nano, pretrained | — | — | — | — | — | — | — | — | — | — | Weight licensing unresolved |
| E4 | — | — | — | — | — | — | — | — | — | — | — | Pending a specific validation finding |

A dash indicates an unmeasured or inapplicable result. The E0 validation rerun uses CPU native evaluation. Its COCO figures differ slightly from the original GPU validation (3.12% and 0.52%). The historical held-out report is preserved in [battery-v1-evaluation.json](battery-v1-evaluation.json).

## Training-sample evidence

At the shared 160-update checkpoint, E1's unclipped arm reached 19.48% AP50 while the clipped arm stayed at 0%. At E1 step 480 the per-class precision/recall were 100%/100% for cylindrical cells and 91.67%/91.67% for pouch cells. Loss traces, validation snapshots and checkpoints are under .tools/battery-e1-pair. The resumed checkpoint begins at update 161.

Green shows ground truth and orange shows model predictions. The montage resizes and annotates the original images for review. Source photographs are from RecyBat24 v3 by Ximena Carolina Acaro Chacón, Fabrizio Lo Scudo, Gregorio Cappuccino, and Carmine Dodaro, under CC BY 4.0. [RecyBat24 originals and license](https://zenodo.org/records/15232653)

![Train and validation ground truth](evidence/recovery-ground-truth.jpg)

![E1 training sample examples](evidence/e1-training-predictions.jpg)
