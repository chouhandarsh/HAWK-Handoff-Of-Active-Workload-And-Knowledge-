"""Recompute the historical 5,000-image fog result from the archived predictions."""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import math
from pathlib import Path
import re
import sys


CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[1]
HERE = ROOT / "results/02_knowledge_value"          # frozen inputs, raw records and results
DATA = Path(os.environ.get("HAWK_DATA", ROOT / "data"))   # datasets and the Yoo et al. code
LEGACY = DATA / "ContinualTTA_ObjectDetection"
FIELDS = ("AP", "AP50", "AP75", "APs", "APm", "APl", "AR1", "AR10", "AR100", "ARs", "ARm", "ARl")
ARCHIVES = {
    "source": ("baseline_fog", "coco_instances_results.json", "log.txt"),
    "online": ("adapt_fog", "coco_instances_results_fog.json", "run.log"),
    "restored_final": ("uav_b_v2", "coco_instances_results.json", "log.txt"),
}


def sha_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, result):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def metrics(annotation, predictions, image_ids):
    if sys.platform == "win32":
        sys.path.insert(0, str(ROOT / ".cache/metrics"))
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture):
        truth = COCO(str(annotation))
        detections = truth.loadRes(str(predictions))
        evaluator = COCOeval(truth, detections, "bbox")
        evaluator.params.imgIds = sorted(image_ids)
        evaluator.evaluate()
        evaluator.accumulate()
        evaluator.summarize()
    return dict(zip(FIELDS, (100 * float(v) for v in evaluator.stats))), capture.getvalue()


def reported_metrics(log, arm):
    if arm == "online":
        line = next(line for line in log.splitlines() if line.startswith("Final results:"))
        return {key: float(re.search(rf"'{key}': ([0-9.]+)", line)[1]) for key in FIELDS[:6]}
    lines = re.findall(r"copypaste: ([\d.,]+)\s*$", log, re.M)
    return dict(zip(FIELDS[:6], map(float, lines[-1].split(","))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    args = parser.parse_args()
    base = args.legacy.resolve()
    annotation = base / "datasets/coco/annotations/instances_val2017.json"
    fog = base / "datasets/coco/val2017-fog"
    dataset = json.loads(annotation.read_bytes())
    ids = {r["id"] for r in dataset["images"]}
    expected = {r["file_name"] for r in dataset["images"]}
    actual = {path.name for path in fog.glob("*.jpg")}
    if len(ids) != 5000 or actual != expected:
        raise ValueError("Archived fog files do not match the complete COCO validation catalog")
    destination = HERE / "raw/legacy_rescore"
    destination.mkdir(parents=True, exist_ok=True)
    metrics_rows, audits = [], []
    for arm, (folder, name, log_name) in ARCHIVES.items():
        source = base / "outputs" / folder
        path = source / "inference" / name
        log = source / log_name
        log_metrics = reported_metrics(log.read_text(encoding="utf-8", errors="replace"), arm)
        predictions = json.loads(path.read_bytes())
        if {row["image_id"] for row in predictions} - ids or any(not math.isfinite(r["score"]) for r in predictions):
            raise ValueError(f"Invalid prediction archive {arm}")
        inputs = {p.relative_to(base).as_posix(): sha_file(p) for p in (annotation, path, log, source / "config.yaml")}
        result_path = destination / (arm + ".json")
        if result_path.exists():
            result = json.loads(result_path.read_text())
            historical_inputs = {name.replace("\\", "/"): digest for name, digest in result["sha256"].items()}
            if historical_inputs != inputs:
                raise ValueError(f"Historical input changed: {arm}")
            if result["sha256"] != inputs:
                result["sha256"] = inputs
                write_json(result_path, result)
        else:
            computed, transcript = metrics(annotation, path, ids)
            discrepancy = {key: computed[key]-value for key, value in log_metrics.items()}
            tolerance = 1e-9 if arm == "online" else 0.000051
            if max(map(abs, discrepancy.values())) > tolerance:
                raise ValueError(f"Archive rescore differs from historical {arm}: {discrepancy}")
            result = dict(arm=arm, metrics=computed, historical_log_metrics=log_metrics, difference=discrepancy,
                          sha256=inputs, images=len(ids), categories=len(dataset["categories"]),
                          predicted_images=len({r["image_id"] for r in predictions}), detections=len(predictions))
            (destination / (arm + "_cocoeval.txt")).write_text(transcript, encoding="utf-8")
            write_json(result_path, result)
        metrics_rows.append(dict(arm=arm, **result["metrics"]))
        audits.append(result)
        print(arm, result["metrics"]["AP"], flush=True)
    with (destination / "metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(metrics_rows[0]))
        writer.writeheader()
        writer.writerows(metrics_rows)
    frozen, adapted, restored = (r["AP"] for r in metrics_rows)
    write_json(destination / "summary.json", dict(images=len(ids), AP_units="percentage points on a 0 to 100 scale",
               online_gain_pp=adapted-frozen, online_relative_percent=100*(adapted-frozen)/frozen,
               restored_gain_pp=restored-frozen, modes=audits))


if __name__ == "__main__":
    main()
