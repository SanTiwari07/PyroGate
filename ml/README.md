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
