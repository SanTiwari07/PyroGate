# Detector integration

The `Detector` protocol in [backend/app/services/detector.py](../backend/app/services/detector.py) accepts a decoded RGB frame and returns canonical class detections, confidences, and optional normalized boxes. The pipeline validates detector output before evaluating the deterministic gate. V0.1 ships with an unavailable detector and a separate set of labeled, deterministic policy fixtures.

## Windows CUDA environment

V0.2 uses Apache-2.0 YOLOX-nano and Python 3.12. The training environment is separate from the FastAPI `.venv`. Run from the repository root. [Detector decision](../planning/DECISION_LOG.md#adr-007-object-detector-architecture--open-source-license-alignment)

```powershell
py -3.12 -m venv .venv-ml
$mlPython = '.\.venv-ml\Scripts\python.exe'
& $mlPython -m pip install torch==2.11.0+cu128 torchvision==0.26.0+cu128 --index-url https://download.pytorch.org/whl/cu128
& $mlPython -m pip install -r ml/requirements-win-cu128.txt
& $mlPython -m pip check
& $mlPython ml/check_cuda.py
```

If the exact CUDA wheels are already installed in your Python 3.12 interpreter, you can create the venv with `--system-site-packages` and start at the requirements install. This is how the local RTX 5060 Laptop GPU was verified. The CUDA check runs a forward pass, backward pass, and optimizer step on a tensor. Model training uses a separate smoke test on audited images.

To verify that the pinned YOLOX trainer imports in the ML environment, run these commands in a dedicated PowerShell session. The upstream source stays in `.tools`.

```powershell
git clone https://github.com/Megvii-BaseDetection/YOLOX.git .tools/yolox
git -C .tools/yolox checkout --detach 6ddff4824372906469a7fae2dc3206c7aa4bbaee
$env:PYTHONPATH = (Resolve-Path .tools/yolox).Path
& $mlPython .tools/yolox/tools/train.py --help
```

Connect an ONNX model after verifying dataset provenance, seven-class metadata, tensor parity, and held-out hazard recall and latency. [Dataset status](../planning/DATASET.md)

## Experimental training

Run from the repository root in the pinned Windows environment above.

```powershell
$mlPython = '.\.venv-ml\Scripts\python.exe'
$env:PYTHONPATH = (Resolve-Path .tools/yolox).Path
& $mlPython ml/prepare_batteries.py .tools/datasets/battery-v1 --archive .tools/datasets/RecyBat24-v3-originals.tar.gz
& $mlPython ml/prepare_batteries.py .tools/datasets/battery-v1
& $mlPython -u ml/train_batteries.py .tools/datasets/battery-v1 .tools/battery-smoke --epochs 1 --steps 8
& $mlPython -u ml/train_batteries.py .tools/datasets/battery-v1 .tools/battery-run --epochs 8 2>&1 | Tee-Object .tools/battery-run.log
```

The trainer validates file and annotation hashes, trains one local CUDA process from random initialization, evaluates on the validation split each epoch, and atomically replaces latest.pth. It saves best.pth and per-epoch validation metrics. The target epoch, batch size, and validation patience are configurable. To continue this run, repeat the command with the same data, run directory, and batch size, add --resume, and set --epochs above the completed epoch count.

## Export, evaluate, and run the model

```powershell
& $mlPython -m pip install -r ml/requirements-export.txt
& $mlPython ml/export_batteries.py .tools/datasets/battery-v1 .tools/battery-run/best.pth .tools/battery-onnx
& $mlPython ml/evaluate_batteries.py .tools/datasets/battery-v1 .tools/battery-onnx .tools/battery-test-metrics.json
$env:PYROGATE_MODEL_DIR = (Resolve-Path .tools/battery-onnx).Path
.\start.ps1 -BackendPort 8180 -FrontendPort 5183
```

Export verifies the native/ONNX outputs on 12 validation images before creating model metadata. The held-out evaluator reports two-class COCO AP, class precision/recall and confusion at IoU 0.5 and confidence 0.55, aggregate battery localization recall, and warmed CPU P95 for preprocessing, model and NMS on two threads. Select checkpoints and thresholds on validation. The test images contain only documented battery specimens.

## Model recovery

The historical baseline and ONNX bundle remain in .tools/battery-run and .tools/battery-onnx. Review the audit and experiment results before generating a new export. The validation plots use Matplotlib 3.11.2 in the ML environment. The recovery tools read train and validation only.

```powershell
$mlPython = '.\.venv-ml\Scripts\python.exe'
$env:PYTHONPATH = (Resolve-Path .tools/yolox).Path
& $mlPython ml/audit_recovery_data.py .tools/datasets/battery-v1 .tools/battery-audit
& $mlPython ml/test_battery_evaluation.py
& $mlPython -u ml/overfit_batteries.py .tools/datasets/battery-v1 .tools/battery-e1-pair
& $mlPython -u ml/overfit_batteries.py .tools/datasets/battery-v1 .tools/battery-e1-pair --steps 480 --resume-unclipped
.\ml\train_experiment.ps1 -Name battery-e2 -Epochs 8 -GradientLimit 0
& $mlPython ml/diagnose_validation.py .tools/datasets/battery-v1 .tools/battery-e2/best.pth .tools/battery-e2-diagnostics
```

Choose unused run directories for fresh experiments. The launcher pins the existing YOLOX checkout and appends log output to training.log in the named run. Use -Resume with the same batch, gradient limit and data when extending a run. Use a different run directory to change fixed training settings.

[Model diagnostics](MODEL_DIAGNOSTICS.md) · [Experiment results](EXPERIMENT_RESULTS.md)

The selected E2 candidate can be exported and checked on validation without using the historical holdout. Use the output directory below for the recovered graph.

```powershell
& $mlPython ml/export_batteries.py .tools/datasets/battery-v1 .tools/battery-e2/best.pth .tools/battery-e2-onnx
& $mlPython ml/evaluate_batteries.py .tools/datasets/battery-v1 .tools/battery-e2-onnx .tools/battery-e2-onnx/validation-metrics.json --split val
$env:PYROGATE_MODEL_DIR = (Resolve-Path .tools/battery-e2-onnx).Path
.\start.ps1 -BackendPort 8180 -FrontendPort 5183
```

## Independent E2 benchmark

Run from the root with the existing ML environment and pinned YOLOX on PYTHONPATH. The registered cohort manifests are immutable inputs. Use a new output path to reproduce a score.

```powershell
$mlPython = '.\.venv-ml\Scripts\python.exe'
$env:PYTHONPATH = (Resolve-Path .tools/yolox).Path
& $mlPython ml/evaluate_frozen.py .tools/datasets/battery-v1 .tools/battery-e2-onnx .tools/e2-historical-reproduction.json
& $mlPython ml/evaluate_frozen.py .tools/datasets/battery-v1 .tools/battery-e2-onnx .tools/e2-cerbea-reproduction.json --external .tools/e2-cohorts/cerbea_terminal
```

The local cohort preparation reads the two CERBEA files in .tools/datasets/14878726, the resized XBAT+ RGB test ZIP in .tools/datasets/18022530, the existing RecyBat24 originals, the 20 numbered FORTH JPEG members in .tools/datasets/10972941, and the 20 fixed RealWaste Cardboard JPEG members in .tools/datasets/realwaste-cardboard. See the preregistration for source identifiers and selection. Full archive downloads can be used to recover those members without the range-based acquisition shortcut. Do not include any of these evaluation images in future training.

[Independent evaluation and release decision](INDEPENDENT_EVALUATION.md) · [Dataset acquisition handoff](DATA_ACQUISITION.md)
