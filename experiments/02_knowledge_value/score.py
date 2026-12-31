"""Offline COCO scoring, paired gains, and development-to-confirmation selection."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import contextlib
import csv
import io
import json
from pathlib import Path
import sys

import numpy as np

from legacy_rescore import ARCHIVES, FIELDS, HERE, LEGACY, ROOT, sha_file, write_json


RAW = HERE / "raw"
ANALYSIS = HERE / "analysis"
if sys.platform == "win32":
    sys.path.insert(0, str(ROOT/".cache/metrics"))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_csv(path, rows):
    if not rows:
        return
    temp = path.with_suffix(".tmp")
    with temp.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def coco_score(annotation, image_ids, predictions, *, score_cutoff=.50):
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval
    ids = set(image_ids)
    if isinstance(predictions, Path):
        predictions = read_json(predictions)
    if set(row["image_id"] for row in predictions) - ids:
        raise ValueError("Prediction identity outside the evaluation panel")
    with contextlib.redirect_stdout(io.StringIO()):
        gt = COCO()
        gt.dataset = dict(images=[r for r in annotation["images"] if r["id"] in ids],
                          annotations=[r for r in annotation["annotations"] if r["image_id"] in ids],
                          categories=annotation["categories"])
        if len(gt.dataset["images"]) != len(ids):
            raise ValueError("Unknown evaluation image IDs")
        gt.createIndex()
        if predictions:
            dt = gt.loadRes(predictions)
        else:
            dt = COCO()
            dt.dataset = dict(images=gt.dataset["images"], annotations=[], categories=gt.dataset["categories"])
            dt.createIndex()
        ev = COCOeval(gt, dt, "bbox")
        ev.params.imgIds = sorted(ids)
        ev.evaluate()
        ev.accumulate()
        ev.summarize()
    precision = ev.eval["precision"][:, :, :, 0, -1]
    defined_categories = int(np.any(precision >= 0, axis=(0, 1)).sum())
    raw = dict(zip(FIELDS, (100*float(v) if v >= 0 else None for v in ev.stats)))
    tp, fp, objects = 0, 0, 0
    for row in ev.evalImgs:
        if row is None or list(row["aRng"]) != list(ev.params.areaRng[0]):
            continue
        keep = (np.asarray(row["dtScores"]) >= score_cutoff) & ~row["dtIgnore"][0]
        matches = row["dtMatches"][0, keep] > 0
        tp += int(matches.sum())
        fp += int(matches.size - matches.sum())
        objects += int((~row["gtIgnore"].astype(bool)).sum())
    return dict(**raw, score_cutoff=score_cutoff, operating_precision=100*tp/(tp+fp) if tp+fp else None,
                operating_recall=100*tp/objects if objects else None, tp=tp, fp=fp, fn=objects-tp,
                evaluation_images=len(ids), defined_categories=defined_categories)


def score_trajectory(directory, small_annotations):
    run = read_json(directory/"complete.json")
    summary = directory / "scores.json"
    panels = ["target", "clean"] if run["evaluate_clean"] and run["condition"] != "clean" else ["target"]
    files = {f"{n:04d}_{part}.json": sha_file(directory/f"{n:04d}_{part}.json")
             for n in run["milestones"] for part in panels}
    if summary.exists():
        saved = read_json(summary)
        if saved["prediction_hashes"] != files:
            raise ValueError(f"Prediction artifacts changed after scoring: {directory}")
        return saved["rows"]
    annotation = small_annotations[run["phase"]]
    rows = []
    for n in run["milestones"]:
        raw = read_json(directory/f"{n:04d}_measurement.json")
        if (raw["payload_sha256"] != sha_file(directory/f"{n:04d}_adapter.pth")
                or raw["predictions_sha256"] != files[f"{n:04d}_target.json"]):
            raise ValueError(f"Measurement hash mismatch {directory}/{n}")
        for panel in panels:
            metrics = coco_score(annotation, run["panel"], directory/f"{n:04d}_{panel}.json")
            keys = ("phase", "condition", "variant", "order_seed", "model", "batch")
            rows.append(dict(**{k: run[k] for k in keys}, panel=panel, **raw, **metrics))
    for row in rows:
        baseline = next(r for r in rows if r["panel"] == row["panel"] and r["n"] == 0)
        for key in ("AP", "AP50", "AP75", "APs", "APm", "APl"):
            row[key+"_pp"] = row[key]-baseline[key] if row[key] is not None and baseline[key] is not None else None
        row["AP_relative_percent"] = 100*row["AP_pp"]/baseline["AP"] if baseline["AP"] else None
    write_json(summary, dict(prediction_hashes=files, rows=rows))
    print(run["phase"], run["condition"], run["variant"], run["order_seed"], flush=True)
    return rows


def summarize(rows, protocol):
    groups = defaultdict(list)
    for row in rows:
        if not row["variant"].startswith("smoke"):
            groups[(row["phase"], row["condition"], row["variant"], row["panel"], row["n"])].append(row)
    summary = []
    metrics = ("AP", "AP_pp", "AP_relative_percent", "AP50", "AP75", "APs", "APm", "APl", "wall_s", "device_s", "updates",
               "peak", "adapter_l2", "bytes", "serialize_ms", "load_verify_ms")
    for key, points in sorted(groups.items()):
        record = dict(zip(("phase", "condition", "variant", "panel", "n"), key))
        record["orders"] = len(points)
        record.update({k: float(np.mean([r[k] for r in points if r[k] is not None])) if any(r[k] is not None for r in points) else None
                       for k in metrics})
        record["AP_pp_min_order"] = min(r["AP_pp"] for r in points)
        record["AP_pp_max_order"] = max(r["AP_pp"] for r in points)
        summary.append(record)
    trajectories = defaultdict(list)
    for row in rows:
        if row["panel"] == "target" and not row["variant"].startswith("smoke"):
            trajectories[(row["phase"], row["condition"], row["variant"], row["order_seed"])].append(row)
    crossings = []
    for key, points in sorted(trajectories.items()):
        points.sort(key=lambda r: r["n"])
        for target in protocol["practical_targets_pp"]:
            first = next((i for i, p in enumerate(points) if p["AP_pp"] >= target), None)
            p = points[first] if first is not None else None
            crossings.append(dict(**dict(zip(("phase", "condition", "variant", "seed"), key)), target_pp=target,
                                  reached=p is not None, lower_images=points[first-1]["n"] if first else None,
                                  first_observed_images=p["n"] if p else None, updates=p["updates"] if p else None,
                                  wall_s=p["wall_s"] if p else None, device_s=p["device_s"] if p else None,
                                  retained_to_end=all(q["AP_pp"] >= target for q in points[first:]) if p else None,
                                  final_gain_pp=points[-1]["AP_pp"], horizon=points[-1]["n"]))
    return summary, crossings


def select(rows, protocol):
    target = protocol["primary_practical_target_pp"]
    eligible, awaiting = [], []
    for i, condition in enumerate(protocol["environment_conditions"]):
        name = condition["name"]
        final = {(r["order_seed"], r["n"]): r for r in rows if r["phase"] == "dev" and r["condition"] == name
                 and r["panel"] == "target" and r["variant"] == "published" and r["n"] in (512, 1000)}
        screened = [r for r in rows if r["phase"] == "dev" and r["condition"] == name and r["panel"] == "target"
                    and r["variant"] == "screen" and r["n"] in (512, 1000)]
        if len(final) != 6:
            if name == protocol["primary_condition"] or (len(screened) == 2 and min(r["AP_pp"] for r in screened) >= target):
                awaiting.append(name)
            continue
        gain = {n: float(np.mean([final[seed, n]["AP_pp"] for seed in protocol["order_seeds"]])) for n in (512, 1000)}
        if min(gain.values()) >= target and all(final[seed, 1000]["AP_pp"] > 0 for seed in protocol["order_seeds"]):
            eligible.append(dict(condition=name, order_index=i, gain_512_pp=gain[512], gain_1000_pp=gain[1000]))
    eligible.sort(key=lambda r: (-r["gain_1000_pp"], r["order_index"]))
    measured = {r["condition"] for r in rows if r["phase"] == "dev" and r["variant"] in ("published", "screen") and r["n"] == 1000}
    missing = [r["name"] for r in protocol["environment_conditions"] if r["name"] not in measured]
    return dict(target_pp=target, ranked=eligible, need_development_orders=awaiting,
                unscreened=missing, selected=eligible[0]["condition"] if eligible and not awaiting and not missing else None,
                frozen_selection_ready=not awaiting and not missing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--fresh", action="store_true", help="Also compare the completed fresh fog replays against historical AP")
    parser.add_argument("--progress", action="store_true", help="Score available checkpoints of the first fog order without entering the analysis")
    args = parser.parse_args()
    base = args.legacy.resolve()
    ANALYSIS.mkdir(exist_ok=True)
    protocol = read_json(HERE/"frozen/protocol.json")
    catalog = read_json(HERE/"frozen/images.json")
    annotation_path = base/"datasets/coco/annotations/instances_val2017.json"
    if sha_file(annotation_path) != protocol["source_inputs"]["datasets/coco/annotations/instances_val2017.json"]:
        raise ValueError("Evaluation labels differ from the frozen source")
    annotation = read_json(annotation_path)
    small = {}
    for phase in ("dev", "confirm"):
        ids = {r["id"] for r in catalog[phase+"_panel"]}
        small[phase] = dict(images=catalog[phase+"_panel"], categories=annotation["categories"],
                            annotations=[r for r in annotation["annotations"] if r["image_id"] in ids])
    if args.progress:
        condition, seed = protocol["primary_condition"], protocol["order_seeds"][0]
        folder = RAW/"maturity/dev"/condition/"published"/str(seed)
        run = read_json(folder/"run.json")
        points = []
        for n in run["milestones"]:
            measurement = folder/f"{n:04d}_measurement.json"
            if not measurement.exists():
                continue
            proof = read_json(measurement)
            target = folder/f"{n:04d}_target.json"
            if sha_file(target) != proof["predictions_sha256"]:
                raise ValueError(f"Prediction hash disagreement at checkpoint {n}")
            score = coco_score(small["dev"], run["panel"], target)
            points.append(dict(n=n, updates=proof["updates"], wall_s=proof["wall_s"], **score))
        write_json(RAW/"first_trajectory_progress.json", dict(condition=condition, order=seed,
                   scope="first held-out adaptation order, excluded from selection", rows=points))
        print([(r["n"], r["AP"]) for r in points], flush=True)
        return
    if args.fresh:
        from legacy_rescore import metrics
        reference = read_json(RAW/"legacy_rescore/summary.json")
        expected = {r["arm"]: r["metrics"] for r in reference["modes"]}
        fresh = []
        for arm in ("source", "online"):
            path = RAW/"fresh_replay"/arm/"inference"/ARCHIVES[arm][1]
            ledger = read_json(RAW/"fresh_replay"/arm/"replay.json")
            if sha_file(path) != ledger["predictions_sha256"]:
                raise ValueError(f"Fresh prediction file changed: {arm}")
            observed, transcript = metrics(annotation_path, path, [r["id"] for r in annotation["images"]])
            discrepancy = {key: observed[key]-expected[arm][key] for key in FIELDS}
            archived_path = base/"outputs"/ARCHIVES[arm][0]/"inference"/ARCHIVES[arm][1]
            archived, regenerated = read_json(archived_path), read_json(path)
            count_old = Counter(r["image_id"] for r in archived)
            count_new = Counter(r["image_id"] for r in regenerated)
            fresh.append(dict(arm=arm, observed=observed, reference=expected[arm], difference_pp=discrepancy,
                              exact_ordered_prediction_rows=archived == regenerated, archived_predictions=len(archived),
                              fresh_predictions=len(regenerated), images_with_detection_count_changes=sum(
                                  count_old[i] != count_new[i] for i in count_old.keys() | count_new.keys())))
            (RAW/"fresh_replay"/arm/"independent_cocoeval.txt").write_text(transcript, encoding="utf-8")
        write_json(RAW/"fresh_replay/verification.json", dict(arms=fresh, fresh_gain_pp=fresh[1]["observed"]["AP"]-fresh[0]["observed"]["AP"],
                   historical_gain_pp=reference["online_gain_pp"], tolerance_pp=0.01,
                   within_tolerance=all(abs(r["difference_pp"]["AP"]) <= .01 for r in fresh)))
    directories = [path.parent for path in sorted((RAW/"maturity").glob("*/*/*/*/complete.json"))
                   if not path.parent.parent.name.startswith("smoke")]
    if not directories:
        return
    with ProcessPoolExecutor(max_workers=min(args.workers, len(directories))) as worker:
        rows = [row for result in worker.map(score_trajectory, directories, [small]*len(directories)) for row in result]
    summary, crossings = summarize(rows, protocol)
    save_csv(ANALYSIS/"checkpoints.csv", rows)
    save_csv(ANALYSIS/"trajectory_means.csv", summary)
    save_csv(ANALYSIS/"effect_targets.csv", crossings)
    write_json(ANALYSIS/"selection.json", select(rows, protocol))


if __name__ == "__main__":
    main()
