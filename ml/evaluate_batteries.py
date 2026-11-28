"""Measure the exported experimental detector on one prepared split."""

import argparse
import json
from pathlib import Path

import numpy as np

from battery_model import evaluate, INPUT_SIZE
from export_batteries import cpu_session
from prepare_batteries import sha256, validate, write_json


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", choices=("val", "test"), default="test")
    parser.add_argument("--confidence", type=float, default=0.55)
    args = parser.parse_args()
    if not 0.001 <= args.confidence <= 1:
        parser.error("Confidence must be between 0.001 and 1")
    manifest = validate(args.dataset, splits=(args.split,))
    graph = args.model / "model.onnx"
    metadata = json.loads((args.model / "metadata.json").read_text(encoding="utf-8"))
    if (sha256(graph) != metadata["onnx_sha256"]
            or sha256(args.dataset / "MANIFEST.json") != metadata["training_plan"]["manifest_sha256"]):
        parser.error("Export or dataset checksum does not match the model's metadata")
    session = cpu_session(graph)

    def predict(tensor):
        return session.run(["predictions"], {"images": tensor})[0]

    for _ in range(5):
        predict(np.full((1, 3, INPUT_SIZE, INPUT_SIZE), 114, dtype=np.float32))
    metrics = evaluate(args.dataset, args.split, predict, threshold=args.confidence)
    metrics.update(specimens=manifest["splits"][args.split]["specimens"], model_bytes=graph.stat().st_size,
                   model_version=metadata["model_version"], cpu_threads=2)
    write_json(args.output, metrics)
    print(json.dumps(metrics, indent=2))
