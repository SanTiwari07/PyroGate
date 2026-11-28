# Detector integration

The `Detector` protocol in [backend/app/services/detector.py](../backend/app/services/detector.py) accepts a decoded RGB frame and returns canonical class detections, confidences, and optional normalized boxes. The pipeline validates detector output before evaluating the deterministic gate. V0.1 ships with an unavailable detector and a separate set of labeled, deterministic policy fixtures.

Before connecting an ONNX model, resolve ADR-007, document model and dataset licenses, verify the seven-class metadata and tensor contract, and measure hazard recall and latency on a held-out set. [Detector decisions](../planning/DECISION_LOG.md)
