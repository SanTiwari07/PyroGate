"""Compare pinned pretrained weights with YOLOX on the existing validation split."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import torch
from torchvision.ops import batched_nms, box_convert
from transformers import AutoConfig, AutoModelForZeroShotObjectDetection, AutoProcessor

from app.services.onnx_detector import OnnxBatteryDetector
from app.services.yolox import CANONICAL_CLASSES
from battery_model import match_boxes, match_predictions
from prepare_batteries import sha256, write_json
from train_seven_class import validate_seven_class


PROMPTS = (
    ("cylindrical battery", "cylindrical lithium ion cell"),
    ("pouch battery", "flat lithium polymer battery"),
    ("electronic cigarette", "disposable vape", "vape pen"),
    ("portable powerbank", "portable battery charger"),
    ("plastic beverage bottle",),
    ("metal beverage can", "aluminum can"),
    ("paper sheet", "cardboard box"),
)
THRESHOLDS = (0.15, 0.25, 0.35, 0.45)
DATA_LABELS = tuple(label if label != "pet_bottle" else "plastic_bottle_proxy" for label in CANONICAL_CLASSES)
ARTIFACTS = {
    "grounding-dino-tiny": (
        "a2bb814dd30d776dcf7e30523b00659f4f141c71",
        "1a2412ef99bd74bcd3c2a246fa1e48581f8889a1300c9051974741314fc042f3",
    ),
    "owlv2-base-patch16-ensemble": (
        "cfd3195ba4ea9592eec887ded089f4c08eff231d",
        "e1e130b9e404cf91a75ad45644c1da9d7fa5284085eecc864266a6923efb99e7",
    ),
}


class PromptDetector:
    def __init__(self, path, device):
        self.device = device
        self.processor = AutoProcessor.from_pretrained(path, local_files_only=True, trust_remote_code=False)
        config = AutoConfig.from_pretrained(path, local_files_only=True, trust_remote_code=False)
        self.grounding = config.model_type == "grounding-dino"
        if self.grounding:
            config.disable_custom_kernels = True
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(
            path, config=config, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        ).to(device).eval()
        self.phrases = [phrase for phrases in PROMPTS for phrase in phrases]
        self.class_indices = [i for i, phrases in enumerate(PROMPTS) for _ in phrases]
        if self.grounding:
            self.caption = ". ".join(self.phrases) + "."
            offsets = self.processor.tokenizer(self.caption, return_offsets_mapping=True).offset_mapping
            spans = [self.caption.index(phrase) for phrase in self.phrases]
            self.token_groups = [
                [i for i, (a, b) in enumerate(offsets) if start <= a < b <= start + len(phrase)]
                for start, phrase in zip(spans, self.phrases)
            ]
            if not all(self.token_groups):
                raise ValueError("A prompt has no text tokens")

    @torch.inference_mode()
    def detect(self, rgb):
        height, width = rgb.shape[:2]
        if self.grounding:
            inputs = self.processor(
                images=rgb, text=self.caption, size={"shortest_edge": 480, "longest_edge": 800},
                return_tensors="pt",
            ).to(self.device)
            output = self.model(**inputs)
            token_probs = output.logits[0].sigmoid()
            phrase_scores = torch.stack([token_probs[:, indices].mean(1) for indices in self.token_groups], dim=1)
            scores, queries = phrase_scores.max(dim=1)
            boxes = box_convert(output.pred_boxes[0], "cxcywh", "xyxy")
            boxes = boxes * boxes.new_tensor([width, height, width, height])
        else:
            inputs = self.processor(images=rgb, text=[self.phrases], return_tensors="pt").to(self.device)
            output = self.model(**inputs)
            result = self.processor.post_process_object_detection(
                output, target_sizes=[(height, width)], threshold=min(THRESHOLDS),
            )[0]
            scores, queries, boxes = result["scores"], result["labels"], result["boxes"]
        labels = queries.new_tensor(self.class_indices)[queries]
        boxes[:, 0::2].clamp_(0, width)
        boxes[:, 1::2].clamp_(0, height)
        valid = (scores >= min(THRESHOLDS)) & (boxes[:, 2:] > boxes[:, :2]).all(1)
        boxes, scores, labels = boxes[valid], scores[valid], labels[valid]
        keep = batched_nms(boxes, scores, labels, 0.5)[:100]
        return list(zip(labels[keep].tolist(), scores[keep].tolist(), boxes[keep].tolist()))


def summary(samples, threshold):
    matches, positives = Counter(), Counter()
    localized = 0
    negatives, negative_alarms = 0, 0
    for truth, proposals in samples:
        predictions = [row for row in proposals if row[1] >= threshold]
        matches.update(match_predictions(truth, predictions, class_aware=True))
        positives.update(label for label, _ in truth)
        pairs, _ = match_boxes(truth, predictions)
        localized += sum(index is not None for _, index in pairs)
        negatives += not truth
        negative_alarms += not truth and any(label < 4 for label, _, _ in predictions)
    classes = {}
    for i, name in enumerate(DATA_LABELS):
        tp, fp, fn = matches[i, i], matches["background", i], matches[i, "background"]
        classes[name] = dict(tp=tp, fp=fp, fn=fn, precision=tp / (tp + fp) if tp + fp else None,
                             recall=tp / (tp + fn) if tp + fn else None)
    return dict(per_class=classes, localized_boxes=localized, truth_boxes=sum(positives.values()),
                negative_frames=negatives, negative_frames_with_hazard_observation=negative_alarms)


def timed(function, rgb):
    start = perf_counter()
    result = function(rgb)
    return result, 1000 * (perf_counter() - start)


def latency(values):
    return {"samples": len(values), "p50_ms": float(np.percentile(values, 50)),
            "p95_ms": float(np.percentile(values, 95))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path, help="Local directory named for the pinned candidate")
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, help="Evenly spaced validation images for a smoke run")
    parser.add_argument("--cpu-samples", type=int, default=20)
    args = parser.parse_args()
    if args.output.exists() or args.cpu_samples < 1 or (args.limit is not None and args.limit < 1):
        parser.error("Use a fresh output file and positive sample counts")
    artifact = ARTIFACTS.get(args.candidate.name)
    if artifact is None:
        parser.error("Choose a local directory named for a pinned candidate")
    if not torch.cuda.is_available():
        parser.error("A CUDA device is required for the paired benchmark")
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    cv2.setNumThreads(1)
    digest = sha256(args.candidate / "model.safetensors")
    revision, expected = artifact
    if digest != expected:
        parser.error("Candidate weight checksum mismatch")
    manifest = validate_seven_class(args.dataset, splits=("val",))
    annotation = args.dataset / "annotations" / "instances_val2017.json"
    coco = json.loads(annotation.read_bytes())
    records = {row["file"]: row for row in manifest["splits"]["val"]["files"]}
    annotations = defaultdict(list)
    for row in coco["annotations"]:
        x, y, w, h = row["bbox"]
        annotations[row["image_id"]].append((row["category_id"], (x, y, x + w, y + h)))
    images = coco["images"]
    if args.limit and args.limit < len(images):
        images = [images[i] for i in np.linspace(0, len(images) - 1, args.limit, dtype=int)]
    timing_indices = set(np.linspace(0, len(images) - 1, min(args.cpu_samples, len(images)), dtype=int))

    def image(record):
        path = args.dataset / "val2017" / record["file_name"]
        if sha256(path) != records[record["file_name"]]["sha256"]:
            raise ValueError(f"Validation checksum mismatch: {path}")
        return cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)

    baseline = OnnxBatteryDetector(args.baseline)

    def predict_baseline(rgb):
        h, w = rgb.shape[:2]
        return [(CANONICAL_CLASSES.index(item.label), item.conf,
                 [v * size for v, size in zip(item.bbox, (w, h, w, h))]) for item in baseline.detect(rgb)]

    probe = image(images[0])
    torch.cuda.reset_peak_memory_stats()
    candidate = PromptDetector(args.candidate, "cuda")
    loaded_memory = torch.cuda.memory_allocated()
    for _ in range(3):
        predict_baseline(probe)
        candidate.detect(probe)
    baseline_samples, candidate_samples = [], []
    baseline_times, gpu_times, paired_gpu_times = [], [], []
    for index, record in enumerate(images):
        rgb = image(record)
        truth = annotations[record["id"]]
        before, baseline_ms = timed(predict_baseline, rgb)
        after, candidate_ms = timed(candidate.detect, rgb)
        baseline_times.append(baseline_ms)
        gpu_times.append(candidate_ms)
        if index in timing_indices:
            paired_gpu_times.append(baseline_ms + candidate_ms)
        baseline_samples.append((truth, before))
        candidate_samples.append((truth, after))
        if (index + 1) % 100 == 0:
            print(f"Compared {index + 1}/{len(images)} validation frames", flush=True)
    peak_memory = torch.cuda.max_memory_allocated()
    del candidate
    torch.cuda.empty_cache()

    candidate_cpu = PromptDetector(args.candidate, "cpu")
    for _ in range(3):
        candidate_cpu.detect(probe)
    cpu_times, paired_cpu_times = [], []
    for index in sorted(timing_indices):
        rgb = image(images[index])
        _, baseline_ms = timed(predict_baseline, rgb)
        _, candidate_ms = timed(candidate_cpu.detect, rgb)
        cpu_times.append(candidate_ms)
        paired_cpu_times.append(baseline_ms + candidate_ms)

    report = dict(
        split="val", images=len(images), iou=0.5, baseline_model=baseline.version,
        baseline_sha256=sha256(args.baseline / "model.onnx"),
        manifest_sha256=sha256(args.dataset / "MANIFEST.json"), annotation_sha256=sha256(annotation),
        pretrained=dict(model=args.candidate.name, revision=revision, sha256=digest,
                        weight_bytes=(args.candidate / "model.safetensors").stat().st_size),
        prompts=dict(zip(DATA_LABELS, PROMPTS)), cpu_threads=dict(yolox=2, pretrained=4),
        gpu=torch.cuda.get_device_name(), torch_version=torch.__version__,
        gpu_loaded_bytes=loaded_memory, gpu_peak_allocated_bytes=peak_memory,
        baseline_at_055=summary(baseline_samples, 0.55),
        pretrained_by_threshold={str(t): summary(candidate_samples, t) for t in THRESHOLDS},
        latency=dict(baseline_cpu=latency(baseline_times), pretrained_cpu=latency(cpu_times),
                     pretrained_gpu=latency(gpu_times), sequential_cpu_pair=latency(paired_cpu_times),
                     sequential_cpu_gpu_pair=latency(paired_gpu_times)),
    )
    write_json(args.output, report)


if __name__ == "__main__":
    main()
