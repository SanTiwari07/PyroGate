"""Compare legacy and unclipped SGD on the same 24 training images."""

import argparse
import json
from pathlib import Path
import random
import shutil

import cv2
import numpy as np
import torch
from yolox.data import COCODataset, TrainTransform

from battery_model import evaluate, make_experiment, native_predictor
from prepare_batteries import SEED, validate, write_json


def prepare_sample(source, target):
    manifest = validate(source, splits=("train",))
    training = manifest["splits"]["train"]["files"]
    rng = random.Random(SEED)
    files = set()
    for label in sorted({row["class"] for row in training}):
        specimens = sorted({row["specimen"] for row in training if row["class"] == label})
        for specimen in rng.sample(specimens, 12):
            files.add(rng.choice([row["file"] for row in training if row["specimen"] == specimen]))
    coco = json.loads((source / "annotations/instances_train2017.json").read_text())
    coco["images"] = [row for row in coco["images"] if row["file_name"] in files]
    ids = {row["id"] for row in coco["images"]}
    coco["annotations"] = [row for row in coco["annotations"] if row["image_id"] in ids]
    (target / "annotations").mkdir(parents=True)
    (target / "val2017").mkdir()
    for name in sorted(files):
        shutil.copyfile(source / "train2017" / name, target / "val2017" / name)
    write_json(target / "annotations/instances_val2017.json", coco)


def run(data, output, steps, max_norm, resume):
    output.mkdir(exist_ok=resume)
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.backends.cudnn.benchmark = False
    exp = make_experiment()
    exp.warmup_epochs = 0
    model = exp.get_model().cuda().train()
    optimizer = exp.get_optimizer(8)
    dataset = COCODataset(data_dir=str(data), json_file="instances_val2017.json", name="val2017",
                          img_size=exp.input_size, preproc=TrainTransform(flip_prob=0, hsv_prob=0))
    records = [dataset[index] for index in range(len(dataset))]
    images = torch.from_numpy(np.stack([row[0] for row in records])).cuda()
    labels = torch.from_numpy(np.stack([row[1] for row in records])).cuda()
    generator = torch.Generator().manual_seed(SEED)
    completed = 0
    if resume:
        checkpoint = torch.load(output / "diagnostic.pth", map_location="cuda", weights_only=True)
        model.load_state_dict(checkpoint["model"], strict=True)
        optimizer.load_state_dict(checkpoint["optimizer"])
        completed = checkpoint["step"]
        if completed >= steps:
            raise ValueError("Target steps must exceed the checkpoint step")
    with (output / "steps.jsonl").open("a" if resume else "x", encoding="utf-8", buffering=1) as history:
        for step in range(1, steps + 1):
            if (step - 1) % 3 == 0:
                order = torch.randperm(len(dataset), generator=generator)
            if step <= completed:
                continue
            selection = order[((step - 1) % 3) * 8:((step - 1) % 3 + 1) * 8]
            optimizer.zero_grad(set_to_none=True)
            losses = model(images[selection], labels[selection])
            if not torch.isfinite(losses["total_loss"]):
                raise RuntimeError(f"Non-finite loss at {step}")
            losses["total_loss"].backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm, error_if_nonfinite=True)
            optimizer.step()
            row = {name: float(value.detach()) if torch.is_tensor(value) else float(value)
                   for name, value in losses.items()}
            row.update(step=step, grad_norm=float(norm), lr=optimizer.param_groups[0]["lr"])
            history.write(json.dumps(row) + "\n")
            if step % 40 == 0 or step == steps:
                metrics = evaluate(data, "val", native_predictor(model, "cuda"))
                metrics.update(step=step, **{name: value for name, value in row.items() if name != "step"})
                write_json(output / f"metrics-{step:04d}.json", metrics)
                torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(), "step": step},
                           output / "diagnostic.pth")
                print(output.name, step, "loss", round(row["total_loss"], 3),
                      "AP50", round(metrics["map50"], 4), "recall", round(metrics["hazard_localization_recall"], 4),
                      flush=True)
                model.train()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--steps", type=int, default=160)
    parser.add_argument("--resume-unclipped", action="store_true")
    args = parser.parse_args()
    if args.steps < 1 or not torch.cuda.is_available():
        parser.error("A positive step limit and CUDA are required")
    cv2.setNumThreads(1)
    images = args.output / "sample"
    if args.resume_unclipped:
        run(images, args.output / "unclipped", args.steps, float("inf"), resume=True)
    else:
        args.output.mkdir(parents=True)
        prepare_sample(args.dataset, images)
        for name, norm in (("clipped", 10.0), ("unclipped", float("inf"))):
            run(images, args.output / name, args.steps, norm, resume=False)
