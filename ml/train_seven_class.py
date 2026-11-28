"""Train or fine-tune a seven-class YOLOX-nano detector on local CUDA."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
import subprocess
from time import perf_counter

import numpy as np
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler
from yolox.data import COCODataset, TrainTransform
from yolox.utils import LRScheduler

from battery_model import evaluate, make_experiment, native_predictor
from prepare_batteries import SEED, sha256, write_json
from app.services.yolox import CANONICAL_CLASSES, HAZARD_CLASSES


def validate_seven_class(data: Path, splits=("train", "val")):
    manifest = json.loads((data / "MANIFEST.json").read_text(encoding="utf-8"))
    if manifest.get("classes") != list(CANONICAL_CLASSES):
        raise ValueError(f"Expected classes {list(CANONICAL_CLASSES)}, got {manifest.get('classes')}")
    for split in splits:
        if split not in manifest["splits"]:
            raise ValueError(f"Missing split {split} in MANIFEST.json")
        anno = data / f"annotations/instances_{split}2017.json"
        if sha256(anno) != manifest["splits"][split]["annotation_sha256"]:
            raise ValueError(f"Annotation checksum mismatch for {anno}")
    return manifest


def seven_class_summary(metrics: dict, obs_rows: list[tuple[list, list]]) -> dict:
    """Compute hazard-routing and metal-can false-positive metrics from validation predictions."""
    hazard_ids = {i for i, c in enumerate(CANONICAL_CLASSES) if c in HAZARD_CLASSES}
    metal_can_id = CANONICAL_CLASSES.index("metal_can")
    threshold = metrics["confidence"]

    haz_total = 0
    haz_caught_any = 0
    haz_caught_exact = 0
    can_images = 0
    can_fp_hazard = 0
    neg_images = 0
    neg_fp = 0

    for expected, detections in obs_rows:
        preds = [d for d in detections if d[1] >= threshold]
        if not expected:
            neg_images += 1
            if preds:
                neg_fp += 1
            continue
        has_can_only = all(tcls == metal_can_id for tcls, _ in expected)
        if has_can_only:
            can_images += 1
            if any(pcls in hazard_ids for pcls, _, _ in preds):
                can_fp_hazard += 1

        # Hazard recall at IoU >= 0.5 (any hazard box counts for quarantine safety; exact also tracked)
        for tcls, tbox in expected:
            if tcls not in hazard_ids:
                continue
            haz_total += 1
            tx1, ty1, tx2, ty2 = tbox
            ta = max(1e-6, (tx2 - tx1) * (ty2 - ty1))
            matched_any = False
            matched_exact = False
            for pcls, _, (px1, py1, px2, py2) in preds:
                if pcls not in hazard_ids:
                    continue
                inter = max(0.0, min(tx2, px2) - max(tx1, px1)) * max(0.0, min(ty2, py2) - max(ty1, py1))
                pa = max(1e-6, (px2 - px1) * (py2 - py1))
                if inter / (ta + pa - inter) >= 0.5:
                    matched_any = True
                    if pcls == tcls:
                        matched_exact = True
            if matched_any:
                haz_caught_any += 1
            if matched_exact:
                haz_caught_exact += 1

    return {
        "hazard_recall_any_hazard": haz_caught_any / haz_total if haz_total else None,
        "hazard_recall_exact_class": haz_caught_exact / haz_total if haz_total else None,
        "hazard_boxes": haz_total,
        "metal_can_fp_hazard_rate": can_fp_hazard / can_images if can_images else None,
        "metal_can_only_images": can_images,
        "negative_fp_rate": neg_fp / neg_images if neg_images else None,
        "negative_images": neg_images,
    }


def validation_rank(metrics):
    """Rank experimental checkpoints at the unchanged 0.55 operating point."""
    classes = metrics["per_class"]
    hazard_recall = [classes[name]["recall"] for name in HAZARD_CLASSES]
    routing = metrics["metal_can_fp_hazard_rate"]
    aggregate = metrics["hazard_recall_any_hazard"]
    return (
        routing is not None and routing <= 0.15 and aggregate is not None and aggregate >= 0.80,
        min(hazard_recall),
        sum(hazard_recall) / len(hazard_recall),
        -(routing if routing is not None else 1.0),
        metrics["map50_95"],
    )


def balanced_weights(data, manifest, ids):
    """Boost real minority views while retaining every scene and bounding repeats."""
    base_manifest = data.parent / Path(manifest["base_dataset"]).name / "MANIFEST.json"
    if sha256(base_manifest) != manifest["base_manifest_sha256"]:
        raise ValueError("The original grouped training manifest must match the mixed dataset")
    base = json.loads(base_manifest.read_bytes())
    records = {row["file"]: row for row in base["splits"]["train"]["files"]}
    coco = json.loads((data / "annotations/instances_train2017.json").read_bytes())
    images = {row["id"]: row["file_name"] for row in coco["images"]}
    boxes = defaultdict(Counter)
    for ann in coco["annotations"]:
        boxes[ann["image_id"]][CANONICAL_CLASSES[ann["category_id"]]] += 1
    boost = {"vape_device": 3.0, "powerbank": 3.0, "li_ion_cell": 1.8, "paper_cardboard": 1.6}
    groups = Counter(records[name]["session"] for name in images.values() if name in records)
    weights = []
    expected_boxes = Counter()
    expected_scenes = Counter()
    for image_id in ids:
        record = records.get(images[image_id])
        labels = boxes[image_id]
        if record is None:
            weight, kind = 0.65, "synthetic"
        elif not labels:
            weight, kind = 1.15, "negative"
        else:
            ceiling = max((boost.get(name, 1.0) for name in labels), default=1.0)
            weight = 1 + (ceiling - 1) / math.sqrt(groups[record["session"]])
            kind = "positive_real"
        expected_scenes[kind] += weight
        for name, count in labels.items():
            expected_boxes[name] += weight * count
        weights.append(weight)
    return weights, {
        "real_class_boost": boost,
        "real_session_bonus": "Divide the extra weight by sqrt(session image count)",
        "synthetic_weight": 0.65,
        "negative_weight": 1.15,
        "expected_scenes_per_100_draws": {k: round(100 * v / sum(weights), 2) for k, v in expected_scenes.items()},
        "expected_boxes_per_100_draws": {k: round(100 * v / sum(weights), 2) for k, v in expected_boxes.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--patience", type=int, default=12)
    parser.add_argument("--steps", type=int, help="Maximum training steps per epoch for smoke tests.")
    parser.add_argument("--gradient-limit", type=float, default=0.0, help="0 uses unclipped SGD (matching E2 discovery).")
    parser.add_argument("--warmup-epochs", type=float, default=2.0)
    parser.add_argument("--val-start", type=int, default=2, help="First epoch to run full COCOeval validation.")
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--initialize", type=Path, help="Load weights from a previous full checkpoint with a fresh optimizer.")
    parser.add_argument("--balanced", action="store_true")
    parser.add_argument("--lr-scale", type=float, default=1.0)
    args = parser.parse_args()

    if not torch.cuda.is_available():
        parser.error("CUDA GPU is required for training")
    manifest_sha = sha256(args.dataset / "MANIFEST.json")
    manifest = validate_seven_class(args.dataset, splits=("train", "val"))
    if not 0 < args.lr_scale <= 1:
        parser.error("--lr-scale must be in (0, 1]")
    if args.balanced and not args.resume and args.initialize is None:
        parser.error("Start balanced fine-tuning with --initialize")
    args.run.mkdir(parents=True, exist_ok=True)
    latest = args.run / "latest.pth"
    if args.resume != latest.is_file():
        parser.error("Use --resume with an existing checkpoint directory or start a new run")

    max_norm = args.gradient_limit or float("inf")
    torch.manual_seed(SEED)
    torch.backends.cudnn.benchmark = True
    exp = make_experiment(CANONICAL_CLASSES)
    model = exp.get_model().cuda()
    exp.warmup_epochs = 0
    optimizer = exp.get_optimizer(args.batch)

    dataset = COCODataset(
        data_dir=str(args.dataset),
        json_file="instances_train2017.json",
        name="train2017",
        img_size=exp.input_size,
        preproc=TrainTransform(max_labels=30, flip_prob=0.5, hsv_prob=0.7),
    )
    steps_per_epoch = args.steps if args.steps is not None else len(dataset) // args.batch
    weights, sampling = balanced_weights(args.dataset, manifest, dataset.ids) if args.balanced else (None, None)
    base_lr = exp.basic_lr_per_img * args.batch * args.lr_scale
    scheduler = LRScheduler(
        "yoloxwarmcos",
        base_lr,
        steps_per_epoch,
        args.epochs,
        warmup_epochs=args.warmup_epochs,
        warmup_lr_start=max(1e-5, base_lr * 0.05),
        no_aug_epochs=max(1, min(4, args.epochs // 10)),
        min_lr_ratio=0.05,
    )

    training_plan = {
        "classes": list(CANONICAL_CLASSES),
        "batch": args.batch,
        "epochs": args.epochs,
        "steps": args.steps,
        "seed": SEED,
        "gradient_limit": args.gradient_limit,
        "manifest_sha256": manifest_sha,
    }
    code_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    latest_epoch, best_ap, stale, best_rank = 0, -1.0, 0, None
    if args.resume:
        ckpt = torch.load(latest, map_location="cuda", weights_only=True)
        for k in ("classes", "batch", "seed", "gradient_limit", "manifest_sha256"):
            if ckpt["plan"].get(k) != training_plan[k]:
                parser.error(f"Resume mismatch on training plan field {k}")
        if args.balanced or ckpt["plan"].get("sampling"):
            if not args.balanced or ckpt["plan"].get("sampling") != sampling:
                parser.error("Resume requires the original sampling plan")
            if any(ckpt["plan"].get(k) != v for k, v in {
                "epochs": args.epochs, "steps": args.steps, "base_lr": base_lr,
                "warmup_epochs": args.warmup_epochs, "patience": args.patience, "val_start": args.val_start,
            }.items()):
                parser.error("Resume requires the original fine-tuning schedule")
            training_plan = ckpt["plan"]
        model.load_state_dict(ckpt["model"], strict=True)
        optimizer.load_state_dict(ckpt["optimizer"])
        latest_epoch, best_ap, stale = ckpt["epoch"], ckpt["best_ap"], ckpt["stale"]
        best_rank = ckpt.get("best_rank")
    elif args.initialize:
        ckpt = torch.load(args.initialize, map_location="cpu", weights_only=True)
        if (ckpt["plan"]["manifest_sha256"] != manifest_sha
                or ckpt["plan"]["classes"] != list(CANONICAL_CLASSES)
                or ckpt["plan"].get("steps") is not None):
            parser.error("Initialization requires a full checkpoint trained on this dataset and class order")
        model.load_state_dict(ckpt["model"], strict=True)
        training_plan.update(initial_sha256=sha256(args.initialize), initial_epoch=ckpt["epoch"])
    if not args.resume:
        training_plan.update(
            sampling=sampling, base_lr=base_lr, warmup_epochs=args.warmup_epochs,
            patience=args.patience, val_start=args.val_start, optimizer="SGD",
            checkpoint_selection="validation safety rank at 0.55" if args.balanced else "validation mAP50-95",
        )
        write_json(args.run / "training-plan.json", training_plan)
    if latest_epoch >= args.epochs:
        parser.error("Target epochs must exceed completed epochs when resuming")

    for epoch in range(latest_epoch, args.epochs):
        t0 = perf_counter()
        model.train()
        random.seed(SEED + epoch)
        np.random.seed(SEED + epoch)
        torch.manual_seed(SEED + epoch)
        generator = torch.Generator().manual_seed(SEED + epoch)
        sampler = WeightedRandomSampler(weights, len(dataset), generator=generator) if weights else None
        loader = DataLoader(
            dataset,
            batch_size=args.batch,
            shuffle=sampler is None,
            sampler=sampler,
            num_workers=args.workers,
            pin_memory=True,
            drop_last=True,
            generator=generator,
        )
        losses = []
        for step, (images, targets, _, _) in enumerate(loader):
            if args.steps is not None and step >= args.steps:
                break
            global_iter = epoch * steps_per_epoch + step
            lr = scheduler.update_lr(global_iter)
            for pg in optimizer.param_groups:
                pg["lr"] = lr
            images = images.cuda(non_blocking=True)
            targets = targets.cuda(non_blocking=True)
            loss = model(images, targets)["total_loss"]
            val = float(loss.detach())
            if not math.isfinite(val):
                raise RuntimeError(f"Non-finite loss at epoch {epoch + 1}, step {step + 1}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm, error_if_nonfinite=True)
            optimizer.step()
            losses.append(val)
            if step == 0 or (step + 1) % 75 == 0:
                print(
                    f"epoch={epoch + 1} step={step + 1}/{steps_per_epoch} "
                    f"loss={val:.4f} grad_norm={float(norm):.3f} lr={lr:.6f}",
                    flush=True,
                )

        train_sec = round(perf_counter() - t0, 1)
        run_val = (epoch + 1) >= args.val_start or (epoch + 1) == args.epochs
        if run_val:
            t_val = perf_counter()
            obs_rows = []
            metrics = evaluate(
                args.dataset,
                "val",
                native_predictor(model, "cuda"),
                classes=CANONICAL_CLASSES,
                observe=lambda _r, _bgr, exp_b, dets: obs_rows.append((exp_b, dets)),
            )
            metrics.update(seven_class_summary(metrics, obs_rows))
            val_sec = round(perf_counter() - t_val, 1)
        else:
            metrics = {
                "split": "val", "confidence": 0.55, "map50": 0.0, "map50_95": 0.0,
                "hazard_recall_any_hazard": 0.0, "metal_can_fp_hazard_rate": 0.0,
            }
            val_sec = 0.0
        metrics.update(
            epoch=epoch + 1,
            steps=len(losses),
            mean_loss=sum(losses) / len(losses),
            train_seconds=train_sec,
            val_seconds=val_sec,
            epoch_seconds=round(perf_counter() - t0, 1),
            peak_cuda_mb=round(torch.cuda.max_memory_allocated() / 2**20, 1),
        )
        score = float(metrics["map50_95"] or 0.0)
        rank = validation_rank(metrics) if run_val and args.balanced else None
        improved = run_val and (score > best_ap if rank is None else best_rank is None or rank > best_rank)
        if run_val:
            best_ap = max(best_ap, score)
            stale = 0 if improved else stale + 1
            if improved:
                best_rank = rank

        write_json(args.run / f"validation-{epoch + 1:03d}.json", metrics)
        ckpt = {
            "epoch": epoch + 1,
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "best_ap": best_ap,
            "best_rank": best_rank,
            "stale": stale,
            "plan": training_plan,
            "git_revision": code_revision,
        }
        for path in (latest, args.run / "best.pth") if improved else (latest,):
            tmp = path.with_suffix(".tmp")
            torch.save(ckpt, tmp)
            tmp.replace(path)

        print(
            json.dumps({
                "epoch": metrics["epoch"],
                "train_s": train_sec,
                "val_s": val_sec,
                "loss": round(metrics["mean_loss"], 4),
                "map50": round(metrics["map50"] or 0.0, 4),
                "map50_95": round(metrics["map50_95"] or 0.0, 4),
                "haz_rec": round(metrics["hazard_recall_any_hazard"] or 0.0, 4),
                "can_fp": round(metrics["metal_can_fp_hazard_rate"] or 0.0, 4),
            }),
            flush=True,
        )
        if run_val and stale >= args.patience:
            print("Early stopping on the validation selection criterion", flush=True)
            break


if __name__ == "__main__":
    main()
