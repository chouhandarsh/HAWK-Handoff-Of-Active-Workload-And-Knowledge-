"""Score completed predictions offline and validate frozen matches and handoffs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import importlib
import json
import time
from unittest.mock import patch

import numpy as np

from common import HERE, read_csv, sha_file, write_json
from freeze import inputs as inventory, label_path, select
import kaho_source
from kaho_source import coco_metrics
from kaho_tta import decode_payload
from run import FROZEN, RAW, read_predictions


OUTPUT = HERE / "scored"
BOOT = importlib.import_module("07_bootstrap")


class AllAreaCOCO(kaho_source.COCOeval):
    """Keep upstream matches and AP accumulation for the one reported area and cap."""
    def __init__(self, ground, detections, iou_type):
        super().__init__(ground, detections, iou_type)
        self.params.areaRng = self.params.areaRng[:1]
        self.params.areaRngLbl = self.params.areaRngLbl[:1]
        self.params.maxDets = [100]

    def evaluateImg(self, img_id, cat_id, area, limit):
        ground = self._gts[img_id, cat_id]
        detections = self._dts[img_id, cat_id]
        if not ground and not detections:
            return None
        if (any(g["ignore"] or g["iscrowd"] or not area[0] <= g["area"] <= area[1] for g in ground)
                or any(not area[0] <= d["area"] <= area[1] for d in detections)):
            return super().evaluateImg(img_id, cat_id, area, limit)
        detections = sorted(detections, key=lambda d: -d["score"])[:limit]
        gt_ids = [g["id"] for g in ground]
        dt_ids = [d["id"] for d in detections]
        ious = self.ious[img_id, cat_id]
        thresholds = self.params.iouThrs
        gt_matches = np.zeros((len(thresholds), len(gt_ids)), dtype=np.int64)
        dt_matches = np.zeros((len(thresholds), len(dt_ids)), dtype=np.int64)
        if gt_ids and dt_ids and len(ious):
            best = ious.max(axis=1)
            for ti, threshold in enumerate(thresholds):
                for di in np.flatnonzero(best >= threshold):
                    overlap = ious[di]
                    viable = (overlap >= threshold) & (gt_matches[ti] == 0)
                    if np.any(viable):
                        # The upstream greedy loop picks the last ground-truth
                        # entry on an IoU tie. Argmax over reversed entries does so too.
                        gi = len(gt_ids)-1-np.argmax(np.where(viable, overlap, -1)[::-1])
                        gt_matches[ti, gi] = dt_ids[di]
                        dt_matches[ti, di] = gt_ids[gi]
        return dict(image_id=img_id, category_id=cat_id, aRng=area, maxDet=limit, dtIds=dt_ids, gtIds=gt_ids,
                    dtMatches=dt_matches, gtMatches=gt_matches, dtScores=[d["score"] for d in detections],
                    gtIgnore=np.zeros(len(gt_ids), dtype=bool), dtIgnore=np.zeros(dt_matches.shape, dtype=bool))

    def summarize(self):
        precision = self.eval["precision"][:, :, :, 0, 0]
        at_50 = precision[self.params.iouThrs == .50]
        self.stats = np.array([values[values > -1].mean() for values in (precision, at_50)])


def metrics(labels, predictions):
    boxes = sum(map(len, labels))
    if not boxes:
        detections = sum(np.count_nonzero(array[:, 4] >= 0.25) for array in predictions)
        return dict(map50=None, map50_95=None, precision=0., recall=None, tp=0, detections=int(detections),
                    fp=int(detections), fn=0, boxes=0)
    scores = coco_metrics(labels, predictions)
    return dict(**scores, fp=scores["detections"] - scores["tp"], fn=boxes - scores["tp"], boxes=boxes)


def truth_arrays(rows):
    prepared = json.loads((HERE / "offline_truth.json").read_text())
    hashes_path = FROZEN / "label_hashes.json"
    if (prepared["image_manifest"], prepared["label_hashes"]) != (sha_file(FROZEN / "images.json"), sha_file(hashes_path)):
        raise ValueError("Offline truth does not match the frozen manifest")
    hashes = json.loads(hashes_path.read_text())
    truth = {}
    for row in rows:
        path = label_path(row["image"])
        if sha_file(path) != hashes[row["parent"]]:
            raise ValueError(f"Frozen annotation changed: {path}")
        truth[row["parent"]] = [np.array([box.split() for box in boxes], dtype=np.float32).reshape(-1, 5)
                                for boxes in prepared["labels"][row["parent"]]]
    return truth


def jackknife(pairs, panel, groups, score):
    counts = np.array(list(map(len, panel)))
    names = sorted(set(groups))
    weights = np.array([[int(group != omitted) for group in groups] for omitted in names])
    cache = {}
    by_group = []
    for left, right in pairs:
        for key in (left, right):
            if key in cache:
                continue
            match = BOOT.cached_matches(panel, score(key, predictions=True))
            expected = score(key)
            observed = BOOT.ap(match, np.ones_like(counts), counts.sum())
            np.testing.assert_allclose(observed, [expected["map50"], expected["map50_95"]], rtol=0, atol=1e-12)
            cache[key] = np.array([BOOT.ap(match, w, w @ counts)[1] for w in weights])
        by_group.append(cache[left] - cache[right])
    omissions = 100 * np.mean(by_group, axis=0)
    estimate = 100 * np.mean([score(left)["map50_95"] - score(right)["map50_95"] for left, right in pairs])
    n = len(omissions)
    se = float(np.sqrt((n - 1) / n * ((omissions - omissions.mean())**2).sum()))
    if n != 8:
        raise ValueError("Unexpected spatial degrees of freedom")
    critical = 2.364624251  # Student t 0.975 with seven degrees of freedom.
    return dict(estimate=float(estimate), lo=float(estimate - critical*se), hi=float(estimate + critical*se),
                n_groups=n, se=se, omitted=dict(zip(names, omissions.tolist())), alternate_ap_checks=len(cache))


def score_event(event, verify=False, full_coco=False):
    if full_coco:
        return score_event_inner(event, verify)
    # Compare the exact same detector arrays with and without the unused COCO
    # area bins before scoring this event with the smaller evaluation pass.
    frozen = json.loads((FROZEN / "images.json").read_text())
    rows = [r for r in frozen if r["event"] == event and r["role"] == "panel"]
    truth = truth_arrays(rows)
    panel = [tile for row in rows for tile in truth[row["parent"]]]
    reference = next(iter(sorted((RAW / event / "panel").glob("*.npz"))))
    sample = read_predictions(reference)["panel"]
    expected = metrics(panel, sample)
    with patch.object(kaho_source, "COCOeval", AllAreaCOCO):
        if metrics(panel, sample) != expected:
            raise ValueError(f"All-area COCO results changed for the direct reference: {event}")
        return score_event_inner(event, verify)


def score_event_inner(event, verify):
    protocol = json.loads((FROZEN / "protocol.json").read_text())
    outfile = OUTPUT / f"{event}.json"
    if outfile.exists() and not verify:
        return event, "already scored"
    rows = [r for r in json.loads((FROZEN / "images.json").read_text()) if r["event"] == event]
    orders = read_csv(FROZEN / "orders.csv")
    truth = truth_arrays(rows)
    panel_rows = [row for row in rows if row["role"] == "panel"]
    panel = [item for row in panel_rows for item in truth[row["parent"]]]
    groups = [row["group"] for row in panel_rows for _ in truth[row["parent"]]]
    if not sum(map(len, panel)) or len(set(groups)) != protocol["panel_groups"]:
        raise ValueError(f"Invalid offline evaluation panel: {event}")
    panels, hashes = {}, {}
    root = RAW / event

    def score(key, predictions=False):
        file = root / "panel" / f"{key}.npz"
        if predictions:
            return read_predictions(file)["panel"]
        if key not in panels:
            panels[key] = metrics(panel, read_predictions(file)["panel"])
        return panels[key]

    raw_records, survey = [], []
    pairs = []
    base = None
    adapter = None
    for scenario, setting in protocol["scenarios"].items():
        for seed in protocol["seeds"]:
            n = max(setting["configurations"]) * setting["interval"] // 4
            expected = [r["parent"] for r in orders if r["event"] == event and int(r["seed"]) == seed][:n]
            runs = {}
            for policy in protocol["policies"]:
                folder = root / scenario / str(seed) / policy
                record = json.loads((folder / "measurements.json").read_text())
                base, adapter = base or record["base"], adapter or record["initial_adapter"]
                if ((record["event"], record["seed"], record["policy"], record["parents"], record["base"], record["initial_adapter"])
                        != (event, seed, policy, expected, base, adapter)):
                    raise ValueError(f"Unmatched run: {folder}")
                for name, digest in record["artifacts"].items():
                    path = (folder / name).resolve()
                    if path not in hashes:
                        hashes[path] = sha_file(path)
                    if hashes[path] != digest:
                        raise ValueError(f"Changed raw artifact: {path}")
                for handoff in record["handoffs"]:
                    step = handoff["images"] // 4
                    if handoff["independent"] != (policy != "P4"):
                        raise ValueError("Missing independent receiver evidence")
                    if handoff["optimizer_reset"] != (policy in ("P1", "P3")):
                        raise ValueError("Unexpected optimizer reset")
                    if policy in ("P0", "P1") and handoff["after"] != adapter:
                        raise ValueError("Cold detector did not reset to source")
                    if policy in ("P2", "P3"):
                        payload = (folder / handoff["payload"]).read_bytes()
                        decoded = decode_payload(payload)
                        contributors = [row["parent"] for row in record["updates"][:step] if row["updated"]][-8:]
                        if (decoded["seed"], decoded["step"], decoded["parents"]) != (seed, step, contributors):
                            raise ValueError("Handoff payload has wrong contributors")
                        if handoff["before"] != handoff["after"] or handoff["tiles"] != handoff["equal_tiles"]:
                            raise ValueError("Handoff fidelity mismatch")
                    before, after = [score(handoff[k]) for k in ("panel_before", "panel_after")]
                    handoff.update(ap50_change_pp=100*(after["map50"]-before["map50"]),
                                   ap5095_change_pp=100*(after["map50_95"]-before["map50_95"]))
                    if policy in ("P0", "P2", "P3", "P4") and handoff["ap5095_change_pp"] != 0:
                        raise ValueError("Expected exact AP across boundary")
                for point in record["checkpoints"]:
                    point.update(score(point["panel"]))
                predictions = read_predictions(folder / "survey.npz")
                if list(predictions) != expected or any(len(p) != 4 for p in predictions.values()):
                    raise ValueError("Unmatched prequential prediction order")
                for count in setting["configurations"]:
                    prefix = expected[:count * setting["interval"] // 4]
                    labels = [tile for parent in prefix for tile in truth[parent]]
                    results = [tile for parent in prefix for tile in predictions[parent]]
                    survey.append(dict(event=event, scenario=scenario, seed=seed, policy=policy, uavs=count,
                                       images=len(labels), **metrics(labels, results)))
                record.update(scenario=scenario)
                raw_records.append(record)
                runs[policy] = record
            steps = setting["interval"] // 4
            baseline = runs["P1"]["updates"][:steps]
            for policy in ("P2", "P3", "P4"):
                if [r["adapter"] for r in runs[policy]["updates"][:steps]] != [r["adapter"] for r in baseline]:
                    raise ValueError("Adaptation policies disagree before any replacement")
            for policy, record in runs.items():
                first = record["updates"][steps-1]["adapter"]
                for update in record["updates"]:
                    segment = update["segment"]
                    active = policy in ("P1", "P3", "P4") or (policy == "P2" and segment == 1)
                    if update["opportunity"] != active or (not active and update["updated"]):
                        raise ValueError("Unmatched update opportunities")
                    if update["instance"] != (1 if policy == "P4" else segment):
                        raise ValueError("Detector instance schedule violated")
                    if (policy == "P2" and segment > 1 and update["adapter"] != first) or (policy == "P0" and update["adapter"] != adapter):
                        raise ValueError("Frozen adapter changed")
            if scenario == "main":
                pairs.extend((a["panel_after"], b["panel_after"]) for a, b in zip(runs["P3"]["handoffs"], runs["P1"]["handoffs"]))
    intervals = jackknife(pairs, panel, groups, score)
    result = dict(event=event, panel_tiles=len(panel), panel_boxes=sum(map(len, panel)),
                  panel_groups=len(set(groups)), base=base, initial_adapter=adapter,
                  panel_states=len(panels), verified_raw_files=len(hashes), records=raw_records,
                  survey=survey, geography_interval=intervals)
    if verify:
        existing = json.loads(outfile.read_text())
        if result != existing:
            raise ValueError(f"Offline rescoring differs for {event}")
    else:
        write_json(outfile, result)
    return event, len(panels), len(survey), intervals["estimate"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", action="append")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--full-coco", action="store_true", help="Run all standard COCO area bins before extracting the same reported metrics")
    readiness = parser.add_mutually_exclusive_group()
    readiness.add_argument("--ready", action="store_true", help="Score only events with all raw run artifacts present")
    readiness.add_argument("--watch", action="store_true", help="Score each event when all its raw artifacts arrive")
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    protocol = json.loads((FROZEN / "protocol.json").read_text())
    for path, digest in protocol["pins"].items():
        if sha_file(path) != digest:
            raise ValueError(f"Frozen input changed: {path}")
    audit, selected = select(inventory())
    if [{key: str(value) for key, value in row.items()} for row in audit] != read_csv(FROZEN / "eligibility.csv"):
        raise ValueError("Independent geographic selection disagrees with freeze")
    if [row["event"] for row, _, _ in selected] != protocol["events"]:
        raise ValueError("Independent event eligibility disagrees with freeze")
    events = args.event or protocol["events"]
    def ready(e):
        measured = all((RAW/e/s/str(seed)/p/"measurements.json").exists()
                       for s in protocol["scenarios"] for seed in protocol["seeds"] for p in protocol["policies"])
        return measured and (not args.verify or (OUTPUT / f"{e}.json").exists())
    if args.ready:
        events = [e for e in events if ready(e)]
    if not events:
        print("No event is ready for offline scoring", flush=True)
        return
    with ProcessPoolExecutor(max_workers=min(args.workers, len(events))) as pool:
        pending = events.copy()
        jobs = {}
        while pending or jobs:
            launch = [e for e in pending if not args.watch or ready(e)]
            for event in launch:
                jobs[pool.submit(score_event, event, args.verify, args.full_coco)] = event
                pending.remove(event)
            for job in list(jobs):
                if job.done():
                    print(job.result(), flush=True)
                    del jobs[job]
            if pending or jobs:
                time.sleep(3)
    if args.verify:
        name = "full_coco_rescore.json" if args.full_coco else "same_evaluator_rescore.json"
        write_json(OUTPUT / name, dict(events=events, identical=True,
                   files={e: sha_file(OUTPUT/f"{e}.json") for e in events}))


if __name__ == "__main__":
    main()
