"""Run frozen-panel continual Faster R-CNN adaptation with the original CTAOD loop."""
import argparse
import csv
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from legacy_rescore import DATA, HERE, LEGACY, sha_file, write_json


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


FROZEN = HERE / "frozen"
RAW = HERE / "raw"


def initialize_imports(base):
    os.environ.update(DETECTRON2_DATASETS=str(base/"datasets"), WANDB_MODE="disabled",
                      MPLCONFIGDIR=str(HERE/".mpl"), PYTHONDONTWRITEBYTECODE="1")
    sys.path[:0] = [str(base/"tools"), str(base)]
    from legacy_torch import allow_numpy_checkpoint_types
    allow_numpy_checkpoint_types()


class Inputs:
    def __init__(self, cfg, base, rows, protocol):
        from detectron2.data import DatasetMapper, transforms
        from detectron2.data.detection_utils import read_image
        self.mapper = DatasetMapper(cfg, is_train=False)
        self.resize = transforms.ResizeShortestEdge(cfg.INPUT.MIN_SIZE_TEST, cfg.INPUT.MAX_SIZE_TEST, "choice")
        self.read_image = read_image
        self.format = cfg.INPUT.FORMAT
        self.fog = base / "datasets/coco/val2017-fog"
        self.rows = {r["id"]: r for r in rows}
        self.archive_path = DATA / "val2017.zip"
        self.clean_verified = (FROZEN / "clean_archive.json").exists()
        self.archive = ZipFile(self.archive_path) if self.clean_verified else None
        self.protocol = protocol

    def image(self, identity, condition):
        import numpy as np
        import torch
        from PIL import Image, ImageOps
        row = self.rows[identity]
        result = dict(image_id=identity, height=row["height"], width=row["width"])
        if condition["pixel_source"] == "historical_fog":
            return self.mapper(dict(**result, file_name=str(self.fog/row["file_name"])))
        if self.archive is None:
            raise FileNotFoundError("Verified clean COCO archive is required for this condition")
        with Image.open(io.BytesIO(self.archive.read("val2017/"+row["file_name"]))) as image:
            rgb = np.array(ImageOps.exif_transpose(image).convert("RGB"))
        if rgb.shape[:2] != (row["height"], row["width"]):
            raise ValueError(f"Clean dimensions differ from COCO identity {identity}")
        if condition["corruption"]:
            from controlled_corruption import transform_rgb
            rgb = transform_rgb(rgb, condition["corruption"], condition["severity"], identity, self.protocol)
        if self.format == "BGR":
            rgb = rgb[:, :, ::-1].copy()
        rgb = self.resize.get_transform(rgb).apply_image(rgb)
        return dict(**result, image=torch.as_tensor(np.ascontiguousarray(rgb.transpose(2, 0, 1))))


def configuration(base, batch, destination, lr=None, architecture="R50", setting=None):
    from detectron2.config import get_cfg
    cfg = get_cfg()
    cfg.merge_from_file(str(base/f"configs/TTA/COCO_{architecture}.yaml"))
    suffix = "r50" if architecture == "R50" else "swinT"
    cfg.MODEL.WEIGHTS = str(base/f"source_model/faster_rcnn_{suffix}_coco.pth")
    cfg.TEST.ADAPTATION.SOURCE_FEATS_PATH = str(base/f"feature_stats/COCO_{architecture}_stats.pt")
    cfg.TEST.ADAPTATION.WHERE = "adapter"
    cfg.TEST.ADAPTATION.CONTINUAL = True
    cfg.SOLVER.IMS_PER_BATCH_TEST = batch
    cfg.SOLVER.CLIP_GRADIENTS.CLIP_VALUE = 1.0
    cfg.DATALOADER.NUM_WORKERS = 0
    if lr is not None:
        cfg.SOLVER.BASE_LR = lr
    if setting and "foreground_weight" in setting:
        cfg.TEST.ADAPTATION.ALPHA_FOREGROUND = setting["foreground_weight"]
    cfg.SEED = 42
    cfg.OUTPUT_DIR = str(destination)
    cfg.freeze()
    return cfg


def build(cfg, stages=None):
    from detectron2.modeling.configure_adaptation_model import configure_model
    from detectron2.utils.env import seed_all_rng
    from train_net import Trainer
    seed_all_rng(cfg.SEED)
    model, optimizer, teacher = configure_model(cfg, Trainer)
    if teacher is not None or cfg.TEST.ADAPTATION.SKIP_REDUNDANT is not None:
        raise ValueError("Resume instrumentation expects the published ungated adapter method")
    if stages:
        chosen = set()
        for key, value in model.named_parameters():
            if value.requires_grad:
                active = key.split(".")[2] in stages
                value.requires_grad_(active)
                if active:
                    chosen.add(id(value))
        for group in optimizer.param_groups:
            group["params"] = [value for value in group["params"] if id(value) in chosen]
        optimizer.param_groups[:] = [group for group in optimizer.param_groups if group["params"]]
    trainable = [key for key, value in model.named_parameters() if value.requires_grad]
    if not trainable or any(".adapter." not in key for key in trainable):
        raise ValueError("Expected only original backbone adapter parameters to be trainable")
    return model, optimizer


def adapter_state(model):
    return {key: value.detach().cpu().clone() for key, value in model.named_parameters() if value.requires_grad}


def frozen_detector_digest(model):
    digest = hashlib.sha256()
    active = {key for key, p in model.named_parameters() if p.requires_grad}
    for key, value in model.state_dict().items():
        if key not in active:
            digest.update(key.encode("utf-8") + b"\n")
            digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def restore(model, payload):
    import torch
    expected = {key: p for key, p in model.named_parameters() if p.requires_grad}
    if expected.keys() != payload.keys():
        raise ValueError("Adapter payload keys differ from the independent source detector")
    with torch.no_grad():
        for key, tensor in payload.items():
            target = expected[key]
            if tensor.shape != target.shape or tensor.dtype != target.dtype or not torch.isfinite(tensor).all():
                raise ValueError(f"Invalid adapter tensor {key}")
            target.copy_(tensor.to(target.device))
            if not torch.equal(target, tensor.to(target.device)):
                raise ValueError(f"Failed adapter restore {key}")


def inspect_predictions(model, inputs, panel, condition, batch=1):
    import torch
    from detectron2.data.datasets.builtin_meta import _get_builtin_metadata
    from detectron2.evaluation.coco_evaluation import instances_to_coco_json
    rev = {v: k for k, v in _get_builtin_metadata("coco")["thing_dataset_id_to_contiguous_id"].items()}
    records = []
    before = model.online_adapt
    try:
        model.online_adapt = False
        with torch.no_grad():
            for i in range(0, len(panel), batch):
                ids = panel[i:i+batch]
                batch_inputs = [inputs.image(identity, condition) for identity in ids]
                for identity, result in zip(ids, model.inference(batch_inputs)):
                    predictions = instances_to_coco_json(result["instances"].to("cpu"), identity)
                    for row in predictions:
                        row["category_id"] = rev[row["category_id"]]
                    records.extend(predictions)
    finally:
        model.online_adapt = before
    return records


def panel_at_start(model, inputs, panel, setting, cfg, phase, architecture, variant):
    if variant.startswith("smoke"):
        return inspect_predictions(model, inputs, panel, setting, cfg.SOLVER.IMS_PER_BATCH_TEST)
    common = RAW/"source_panels"/phase/architecture/f"batch{cfg.SOLVER.IMS_PER_BATCH_TEST}"
    common.mkdir(parents=True, exist_ok=True)
    filename = common/(setting["name"]+".json")
    if filename.exists():
        return read_json(filename)
    predictions = inspect_predictions(model, inputs, panel, setting, cfg.SOLVER.IMS_PER_BATCH_TEST)
    write_json(filename, predictions)
    return predictions


def device_timed(action):
    import torch
    torch.cuda.synchronize()
    start = time.perf_counter()
    result = action()
    torch.cuda.synchronize()
    return result, (time.perf_counter()-start)*1000


def save_payload(model, path):
    import torch
    def serialize():
        buffer = io.BytesIO()
        torch.save(adapter_state(model), buffer)
        return buffer.getvalue()
    payload, elapsed = device_timed(serialize)
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)
    return len(payload), elapsed


class AdaptStream:
    """Measure and checkpoint after the unchanged evaluator consumes each batch."""
    def __init__(self, ids, batch, inputs, condition, on_batch):
        self.ids, self.batch, self.inputs = ids, batch, inputs
        self.condition, self.on_batch = condition, on_batch
        self.device_s = self.wall_s = 0.
        self.peak = 0

    def __len__(self):
        return (len(self.ids)+self.batch-1)//self.batch

    def __iter__(self):
        import torch
        for i in range(0, len(self.ids), self.batch):
            names = self.ids[i:i+self.batch]
            start_wall = time.perf_counter()
            images = [self.inputs.image(identity, self.condition) for identity in names]
            torch.cuda.reset_peak_memory_stats()
            start = torch.cuda.Event(enable_timing=True)
            end = torch.cuda.Event(enable_timing=True)
            start.record()
            yield images
            end.record()
            end.synchronize()
            self.device_s += start.elapsed_time(end)/1000
            self.wall_s += time.perf_counter()-start_wall
            self.peak = max(self.peak, torch.cuda.max_memory_allocated())
            self.on_batch(i+len(names), self)


class UnlabeledEvaluator:
    """The archived CTAOD evaluator expects the domain-name callback argument."""
    def reset(self):
        pass

    def process(self, inputs, outputs):
        pass

    def evaluate(self, domain_name=None):
        return {}


def save_resume(path, model, optimizer, step, counters):
    import torch
    temporary = path.with_suffix(".tmp")
    means = {branch: {key: mean.detach().cpu() for key, (mean, covariance) in stats.items() if covariance is None}
             for branch, stats in model.t_stats.items()}
    torch.save(dict(adapter=adapter_state(model), optimizer=optimizer.state_dict(), moving_means=means,
                    ema_n=model.ema_n, step=step, counters=counters, rng=torch.get_rng_state(),
                    cuda_rng=torch.cuda.get_rng_state()), temporary)
    temporary.replace(path)


def load_resume(path, model, optimizer):
    import torch
    snapshot = torch.load(path, map_location="cpu", weights_only=True)
    restore(model, snapshot["adapter"])
    optimizer.load_state_dict(snapshot["optimizer"])
    means = snapshot.get("moving_means")
    if means is None:
        means = {branch: {key: mean for key, (mean, covariance) in stats.items() if covariance is None}
                 for branch, stats in snapshot["stats"].items()}
    for branch, values in means.items():
        for key, mean in values.items():
            if mean.shape != model.t_stats[branch][key][0].shape:
                raise ValueError(f"Unexpected alignment state shape {branch}/{key}")
            model.t_stats[branch][key] = (mean.to(model.device), None)
    model.ema_n = snapshot["ema_n"]
    torch.set_rng_state(snapshot["rng"])
    torch.cuda.set_rng_state(snapshot["cuda_rng"])
    return snapshot["step"], snapshot["counters"]


def trajectory(base, protocol, catalog, orders, setting, phase, seed, batch, milestones,
               evaluate_clean, variant="published", lr=None, architecture="R50", audit=None):
    import torch
    from detectron2.evaluation import inference_on_dataset_online_adaptation
    condition = setting["name"]
    output = RAW / "maturity" / phase / condition / variant / str(seed)
    output.mkdir(parents=True, exist_ok=True)
    completed = output / "complete.json"
    cfg = configuration(base, batch, output, lr=lr, architecture=architecture, setting=audit)
    if completed.exists():
        previous = read_json(completed)
        if (previous["batch"], previous["milestones"]) != (batch, list(milestones)):
            raise ValueError(f"Completed trajectory budget differs from requested budget: {output}")
        return
    images = orders[phase+"_adapt", seed][:max(milestones)]
    panel = [row["id"] for row in catalog[phase+"_panel"]]
    if variant.startswith("smoke_"):
        panel = panel[:8]
        # Mix the widest and tallest resized inputs in one batch to exercise
        # the shared Detectron2 padding envelope before choosing the budget.
        def resized(row, index):
            sides = (row["height"], row["width"])
            scale = min(cfg.INPUT.MIN_SIZE_TEST / min(sides), cfg.INPUT.MAX_SIZE_TEST / max(sides))
            return sides[index]*scale
        priority = [sorted(catalog[phase+"_adapt"], key=lambda row: (-resized(row, dim), row["id"])) for dim in (0, 1)]
        mixed = [r["id"] for pair in zip(*priority) for r in pair]
        images = list(dict.fromkeys(mixed))[:max(milestones)]
    if set(images) & set(panel) or len(images) != max(milestones):
        raise ValueError("Maturity stream and evaluation panel must have separate image identities")
    if any(n % batch for n in milestones):
        raise ValueError("Checkpoints must be update boundaries")
    inputs = Inputs(cfg, base, catalog[phase+"_adapt"]+catalog[phase+"_panel"], protocol)
    stages = audit.get("adapter_stages") if audit else None
    model, optimizer = build(cfg, stages)
    initial = adapter_state(model)
    frozen_base = frozen_detector_digest(model)
    reserve, unused = build(cfg, stages)
    del unused
    if any(model.state_dict()[key].data_ptr() == tensor.data_ptr() for key, tensor in reserve.state_dict().items()):
        raise ValueError("The restoration probe shares storage with the adaptation model")
    reserve.cpu()
    (output/"resolved_config.yaml").write_text(cfg.dump(), encoding="utf-8")
    freeze = sha_file(FROZEN/"protocol.json")
    run_spec = dict(phase=phase, condition=condition, order_seed=seed, variant=variant, model=architecture,
                    batch=batch, milestones=list(milestones), panel=panel, stream=images, freeze=freeze,
                    evaluate_clean=evaluate_clean, audit=audit)
    run_file = output / "run.json"
    if run_file.exists() and read_json(run_file) != run_spec:
        raise ValueError(f"Existing trajectory has different frozen inputs: {output}")
    write_json(run_file, run_spec)
    local = output / "continuation.pth"
    offset, start = (load_resume(local, model, optimizer) if local.exists() else
                     (0, dict(updates=0, wall_s=0., device_s=0., peak=0)))
    updates = start["updates"]
    trace_path = output/"alignment_trace.json"
    trace = [r for r in read_json(trace_path) if r["processed"] <= offset] if trace_path.exists() else []
    current_losses = {}

    def count_step(*_):
        nonlocal updates
        updates += 1

    optimizer.register_step_post_hook(count_step)

    def observe_losses(_module, _inputs, output):
        if model.online_adapt and isinstance(output, tuple):
            current_losses.update({k: v.detach() for k, v in output[1].items()})

    loss_hook = model.register_forward_hook(observe_losses)
    clean = next(s for s in protocol["environment_conditions"] if s["name"] == "clean")

    def checkpoint(n, stream):
        if n not in milestones:
            return
        state = adapter_state(model)
        predict_batch = cfg.SOLVER.IMS_PER_BATCH_TEST
        predictions = (panel_at_start(model, inputs, panel, setting, cfg, phase, architecture, variant) if n == 0
                       else inspect_predictions(model, inputs, panel, setting, predict_batch))
        write_json(output/f"{n:04d}_target.json", predictions)
        if evaluate_clean and condition != "clean":
            clean_predictions = (panel_at_start(model, inputs, panel, clean, cfg, phase, architecture, variant) if n == 0
                                 else inspect_predictions(model, inputs, panel, clean, predict_batch))
            write_json(output/f"{n:04d}_clean.json", clean_predictions)
        payload_path = output/f"{n:04d}_adapter.pth"
        size, serialization = save_payload(model, payload_path)
        _, receiver_device_ms = device_timed(lambda: reserve.to(model.device))
        _, loading = device_timed(lambda: restore(reserve, torch.load(payload_path, weights_only=True, map_location="cpu")))
        reserve.cpu()
        deltas = [state[key]-initial[key] for key in initial]
        stage_sq = {}
        for key, delta in zip(initial, deltas):
            stage = key.split(".")[2]
            stage_sq[stage] = stage_sq.get(stage, 0.)+delta.double().square().sum().item()
        counters = dict(updates=updates, wall_s=start["wall_s"]+stream.wall_s,
                        device_s=start["device_s"]+stream.device_s, peak=max(start["peak"], stream.peak))
        write_json(output/f"{n:04d}_measurement.json", dict(n=n, **counters, bytes=size, serialize_ms=serialization,
                   load_verify_ms=loading, receiver_device_ms=receiver_device_ms,
                   adapter_l2=float(sum(delta.square().sum() for delta in deltas).sqrt()),
                   changed_adapter_elements=sum(int(delta.count_nonzero()) for delta in deltas),
                   stage_adapter_l2={stage: value**0.5 for stage, value in stage_sq.items()},
                   payload_sha256=sha_file(payload_path), predictions_sha256=sha_file(output/f"{n:04d}_target.json")))
        write_json(trace_path, trace)
        save_resume(local, model, optimizer, n, counters)
        print(phase, condition, variant, seed, n, updates, round(counters["wall_s"], 2), flush=True)

    def record(n, live):
        processed = offset+n
        trace.append(dict(processed=processed, updates=updates,
                          losses={key: float(value.item()) for key, value in current_losses.items()}))
        current_losses.clear()
        checkpoint(processed, live)

    stream = AdaptStream(images[offset:], batch, inputs, setting, record)
    if offset == 0:
        checkpoint(0, stream)
    if len(stream):
        inference_on_dataset_online_adaptation(cfg, model, stream, optimizer, UnlabeledEvaluator(), 0, None, is_used=updates,
                                               domain_name=condition)
    loss_hook.remove()
    if not all((output/f"{n:04d}_measurement.json").exists() for n in milestones):
        raise ValueError(f"Incomplete trajectory or missing checkpoint after resume: {output}")
    if frozen_detector_digest(model) != frozen_base:
        raise ValueError("A detector parameter or buffer outside the trainable adapters changed")
    write_json(completed, dict(**run_spec, torch=str(torch.__version__), cuda=str(torch.version.cuda),
                              gpu=torch.cuda.get_device_name(0), frozen_model_sha256=frozen_base))
    if inputs.archive is not None:
        inputs.archive.close()


def load_study(base):
    protocol = read_json(FROZEN/"protocol.json")
    digest_cache = RAW/"verified_input_files.json"
    previous = read_json(digest_cache) if digest_cache.exists() else {}
    verified = {}
    large_inputs = {base/relative: expected for relative, expected in protocol["source_inputs"].items()}
    if (FROZEN/"clean_archive.json").exists():
        large_inputs[DATA / "val2017.zip"] = read_json(FROZEN/"clean_archive.json")["sha256"]
    for path, expected in large_inputs.items():
        stat = path.stat()
        current = dict(size=stat.st_size, mtime_ns=stat.st_mtime_ns, ctime_ns=stat.st_ctime_ns, digest=expected)
        if previous.get(str(path)) != current or stat.st_size < 10*1024*1024:
            if sha_file(path) != expected or path.stat().st_mtime_ns != stat.st_mtime_ns:
                raise ValueError(f"Frozen input changed: {path}")
        verified[str(path)] = current
    if verified != previous:
        write_json(digest_cache, verified)
    for relative, expected in protocol["study_inputs"].items():
        if sha_file(FROZEN/relative) != expected:
            raise ValueError(f"Frozen study input changed: {relative}")
    catalog = read_json(FROZEN/"images.json")
    orders = {}
    with (FROZEN/"orders.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            orders.setdefault((row["role"], int(row["order_seed"])), []).append(int(row["image_id"]))
    return protocol, catalog, orders


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--condition", action="append")
    parser.add_argument("--phase", choices=("dev", "confirm"), default="dev")
    parser.add_argument("--seed", type=int, action="append")
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--screen", action="store_true", help="Use the common environment screening checkpoints")
    parser.add_argument("--smoke", action="store_true", help="Exercise the full path on 16 images with a separate artifact path")
    parser.add_argument("--lr", type=float)
    parser.add_argument("--architecture", choices=("R50", "swinT"), default="R50")
    parser.add_argument("--audit", action="append", help="Run a frozen development-only ablation")
    args = parser.parse_args()
    base = args.legacy.resolve()
    initialize_imports(base)
    logging.basicConfig(level=logging.INFO)
    protocol, catalog, orders = load_study(base)
    panel_exists = (FROZEN/"clean_archive.json").exists()
    conditions = {r["name"]: r for r in protocol["environment_conditions"]}
    if args.audit:
        if args.phase != "dev" or args.lr is not None or args.architecture != "R50" or args.smoke:
            raise ValueError("Audit variants have a separate frozen development-only plan")
        plan = read_json(FROZEN/"audit_plan.json")
        variants = {item["name"]: item for item in plan["variants"]}
        for item in args.audit:
            audit = variants[item]
            trajectory(base, protocol, catalog, orders, conditions[plan["condition"]], "dev", plan["order_seed"],
                       args.batch, tuple(plan["milestones"]), panel_exists, f"audit_{item}", audit.get("learning_rate"),
                       audit.get("backbone", "R50"), audit)
        raise SystemExit(0)
    seeds = args.seed or ([protocol["environmental_screen_seed"]] if args.screen else protocol["order_seeds"])
    checkpoints = (0, 16) if args.smoke else tuple(protocol["environmental_screen_milestones" if args.screen else "checkpoints"])
    if args.smoke:
        variant = f"smoke_isolated_batch{args.batch}"
    elif args.screen:
        variant = "screen"
    elif args.lr is not None:
        variant = f"{args.architecture}_lr{args.lr:g}"
    else:
        variant = "published" if args.architecture == "R50" else args.architecture
    for condition in args.condition or [protocol["primary_condition"]]:
        for seed in seeds:
            try:
                trajectory(base, protocol, catalog, orders, conditions[condition], args.phase, seed, args.batch,
                           checkpoints, panel_exists, variant, args.lr, args.architecture)
            except RuntimeError as error:
                import torch
                if args.smoke and isinstance(error, torch.cuda.OutOfMemoryError):
                    print(f"CUDA memory preflight failed for batch {args.batch}: {error}", flush=True)
                    raise SystemExit(75) from error
                raise
