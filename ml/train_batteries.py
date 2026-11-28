"""Train the experimental YOLOX-nano model using the prepared COCO splits."""

import argparse
import json
import math
from pathlib import Path
import random
import subprocess

import numpy as np
import torch
from torch.utils.data import DataLoader
from yolox.data import COCODataset, TrainTransform

from battery_model import evaluate, make_experiment, native_predictor
from prepare_batteries import SEED, sha256, validate, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--patience", type=int, default=8)
    parser.add_argument("--steps", type=int, help="Maximum training steps per epoch for a smoke test.")
    parser.add_argument("--gradient-limit", type=float, default=10.0, help="Maximum gradient norm. Use 0 for upstream-style unclipped SGD.")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if min(args.epochs, args.batch, args.patience, args.steps if args.steps is not None else 1) < 1:
        parser.error("epochs, batch, patience, and steps must be positive")
    if not math.isfinite(args.gradient_limit) or args.gradient_limit < 0:
        parser.error("Gradient limit must be finite and nonnegative")
    max_norm = args.gradient_limit or float("inf")
    if not torch.cuda.is_available():
        parser.error("This training configuration requires CUDA")
    validate(args.dataset, splits=("train", "val"))
    manifest = sha256(args.dataset / "MANIFEST.json")
    args.run.mkdir(parents=True, exist_ok=True)
    latest = args.run / "latest.pth"
    if args.resume != latest.is_file():
        parser.error("Use --resume with an existing run, or choose a new run directory")

    torch.manual_seed(SEED)
    torch.backends.cudnn.benchmark = False
    exp = make_experiment()
    model = exp.get_model().cuda()
    exp.warmup_epochs = 0
    optimizer = exp.get_optimizer(args.batch)
    dataset = COCODataset(data_dir=str(args.dataset), json_file="instances_train2017.json",
                          name="train2017", img_size=exp.input_size,
                          preproc=TrainTransform(max_labels=20, flip_prob=0.5, hsv_prob=0.5))
    if args.batch > len(dataset):
        parser.error("Batch size exceeds the training data")
    latest_epoch, best_ap, stale = 0, -1.0, 0
    training_plan = {"batch": args.batch, "steps": args.steps, "seed": SEED, "manifest_sha256": manifest}
    if args.gradient_limit != 10.0:
        training_plan["gradient_limit"] = args.gradient_limit
    code_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if args.resume:
        checkpoint = torch.load(latest, map_location="cuda", weights_only=True)
        if checkpoint["plan"] != training_plan:
            parser.error("Resume requires the same dataset, batch size, step limit and gradient limit")
        model.load_state_dict(checkpoint["model"], strict=True)
        optimizer.load_state_dict(checkpoint["optimizer"])
        latest_epoch, best_ap, stale = checkpoint["epoch"], checkpoint["best_ap"], checkpoint["stale"]
    if latest_epoch >= args.epochs:
        parser.error("Target epochs must exceed the completed epochs when resuming")
    if stale >= args.patience:
        parser.error("Increase the patience to resume an early-stopped run")

    for epoch in range(latest_epoch, args.epochs):
        model.train()
        random.seed(SEED + epoch)
        np.random.seed(SEED + epoch)
        torch.manual_seed(SEED + epoch)
        generator = torch.Generator().manual_seed(SEED + epoch)
        batches = DataLoader(dataset, batch_size=args.batch, shuffle=True, num_workers=0,
                             pin_memory=True, drop_last=True, generator=generator)
        losses = []
        for batch, (images, targets, _, _) in enumerate(batches):
            if args.steps is not None and batch >= args.steps:
                break
            images = images.cuda(non_blocking=True)
            targets = targets.cuda(non_blocking=True)
            loss = model(images, targets)["total_loss"]
            value = float(loss.detach())
            if not math.isfinite(value):
                raise RuntimeError(f"Non-finite loss at epoch {epoch + 1}, batch {batch + 1}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm, error_if_nonfinite=True)
            optimizer.step()
            losses.append(value)
            if batch == 0 or (batch + 1) % 50 == 0:
                print(f"epoch={epoch + 1} step={batch + 1} loss={value:.4f} grad_norm={float(norm):.4f} lr={optimizer.param_groups[0]['lr']:.6f}", flush=True)

        metrics = evaluate(args.dataset, "val", native_predictor(model, "cuda"))
        improved = metrics["map50_95"] > best_ap
        best_ap = max(best_ap, metrics["map50_95"])
        stale = 0 if improved else stale + 1
        metrics.update(epoch=epoch + 1, steps=len(losses), mean_loss=sum(losses) / len(losses),
                       peak_cuda_mb=round(torch.cuda.max_memory_allocated() / 2**20, 1))
        write_json(args.run / f"validation-{epoch + 1:03d}.json", metrics)
        checkpoint = {"epoch": epoch + 1, "model": model.state_dict(), "optimizer": optimizer.state_dict(),
                      "best_ap": best_ap, "stale": stale, "plan": training_plan, "git_revision": code_revision}
        for path in (latest, args.run / "best.pth") if improved else (latest,):
            temp = path.with_suffix(".tmp")
            torch.save(checkpoint, temp)
            temp.replace(path)
        print(json.dumps({k: metrics[k] for k in ("epoch", "steps", "mean_loss", "map50", "map50_95", "peak_cuda_mb")}),
              flush=True)
        if stale >= args.patience:
            print("Early stopping on validation mAP50–95", flush=True)
            break


if __name__ == "__main__":
    main()
