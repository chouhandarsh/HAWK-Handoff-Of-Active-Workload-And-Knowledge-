"""Independently rescore all saved AP rows using the archived accelerated evaluator."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np


REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "results/01_exact_handoff"
ARCHIVED = Path(__import__("os").environ.get("HAWK_DATA", REPO / "data")) / "fast_coco"   # folder with verify_fast_coco.py, not part of this repository
sys.path.insert(0, str(ARCHIVED))
from verify_fast_coco import coco_ap100


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def predictions(path):
    with np.load(path) as archive:
        box = archive["boxes"]
        by_group = archive["lengths"]
        names = archive["names"]
        tiles = np.split(box, np.cumsum(by_group.ravel())[:-1])
        count = by_group.shape[1]
        return {name: tiles[i*count:(i+1)*count] for i, name in enumerate(names)}


def compare(truth, observed, recorded):
    if not sum(map(len, truth)):
        if recorded["map50"] is not None or recorded["map50_95"] is not None:
            raise ValueError("Expected undefined AP with no ground truth")
        return 0.
    result = coco_ap100(truth, observed)
    for key in ("tp", "detections"):
        if result[key] != recorded[key]:
            raise ValueError(f"Independent COCO count differs: {key}")
    error = max(abs(result[k]-recorded[k]) for k in ("map50", "map50_95", "precision", "recall"))
    if error > 1e-12:
        raise ValueError(f"Independent COCO evaluation differs by {error:.3g}")
    return error


def verify_event(event, metadata, labels):
    path = HERE / "scored" / f"{event}.json"
    run = read(path)
    index = {(p["scenario"], p["seed"], p["policy"]): p for p in run["records"]}
    raw = HERE / "raw" / event
    panel = [tile for r in metadata if r["event"] == event and r["role"] == "panel" for tile in labels[r["parent"]]]
    states = {point["panel"]: point for record in run["records"] for point in record["checkpoints"]}
    if len(states) != run["panel_states"]:
        raise ValueError(f"Missing archived panel states for {event}")
    errors = [compare(panel, predictions(raw/"panel"/f"{key}.npz")["panel"], point) for key, point in states.items()]
    streams = {}
    for row in run["survey"]:
        scenario, seed, policy = key = row["scenario"], row["seed"], row["policy"]
        if key not in streams:
            streams[key] = predictions(raw/scenario/str(seed)/policy/"survey.npz")
        parents = index[key]["parents"][:row["images"]//4]
        truth = [tile for parent in parents for tile in labels[parent]]
        observed = [tile for parent in parents for tile in streams[key][parent]]
        errors.append(compare(truth, observed, row))
    return dict(panel_states=len(states), survey_rows=len(run["survey"]), maximum_absolute_error=max(errors),
                score_sha256=digest(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()
    protocol = read(HERE / "frozen/protocol.json")
    metadata = read(HERE / "frozen/images.json")
    truth = read(HERE / "offline_truth.json")
    if truth["image_manifest"] != digest(HERE / "frozen/images.json") or truth["label_hashes"] != digest(HERE / "frozen/label_hashes.json"):
        raise ValueError("Offline truth provenance changed")
    labels = {parent: [np.array([box.split() for box in boxes], dtype=np.float32).reshape(-1, 5) for boxes in parts]
              for parent, parts in truth["labels"].items()}
    verified = {}
    while len(verified) < len(protocol["events"]):
        for event in protocol["events"]:
            if event in verified or (args.watch and not (HERE / "scored" / f"{event}.json").exists()):
                continue
            verified[event] = verify_event(event, metadata, labels)
            print(event, verified[event], flush=True)
        if len(verified) < len(protocol["events"]):
            time.sleep(5)
    out = HERE / "scored/rescore_verification.json"
    result = dict(events=protocol["events"], independently_verified=True, absolute_tolerance=1e-12,
                  scorer_sha256=digest(ARCHIVED/"verify_fast_coco.py"), per_event=verified,
                  files={event: verified[event]["score_sha256"] for event in protocol["events"]})
    temporary = out.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    temporary.replace(out)


if __name__ == "__main__":
    main()
