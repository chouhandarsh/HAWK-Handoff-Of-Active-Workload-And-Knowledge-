"""Paired delete-group jackknife for frozen-panel AP gains at 1,000 images."""
import argparse
from pathlib import Path

import numpy as np

from legacy_rescore import HERE, LEGACY, sha_file, write_json
from score import ANALYSIS, RAW, coco_score, read_json


def estimate(annotation, panel, paired):
    unique = {}
    for p, q in paired:
        for file in (p, q):
            key = sha_file(file)
            if key not in unique:
                unique[key] = read_json(file)
    identifiers = [(sha_file(p), sha_file(q)) for p, q in paired]
    shuffled = np.random.default_rng(24601).permutation(sorted(panel))
    blocks = np.array_split(shuffled, 10)

    def difference(kept):
        kept = set(kept)
        scored = {key: coco_score(annotation, kept, [r for r in rows if r["image_id"] in kept])["AP"]
                  for key, rows in unique.items()}
        return float(np.mean([scored[p]-scored[q] for p, q in identifiers]))

    observed = difference(panel)
    deleted = np.array([difference(set(panel)-set(block)) for block in blocks])
    standard_error = float(np.sqrt(0.9*np.sum((deleted-np.mean(deleted))**2)))
    critical_t = 2.262157163
    return dict(gain_pp=observed, lo_pp=observed-critical_t*standard_error, hi_pp=observed+critical_t*standard_error,
                delete_block_gains_pp=deleted.tolist(), groups=10, images=len(panel), orders=len(paired), standard_error=standard_error)


def main(base, requested):
    protocol = read_json(HERE/"frozen/protocol.json")
    path = base/"datasets/coco/annotations/instances_val2017.json"
    if sha_file(path) != protocol["source_inputs"]["datasets/coco/annotations/instances_val2017.json"]:
        raise ValueError("Frozen evaluation labels changed")
    annotation = read_json(path)
    selected = read_json(ANALYSIS/"selection.json")["selected"]
    pairs = [("dev", protocol["primary_condition"])]
    if selected:
        pairs.extend([(phase, selected) for phase in ("dev", "confirm") if (phase, selected) not in pairs])
    intervals = []
    for phase, condition in pairs:
        if requested and condition not in requested:
            continue
        scripts = [RAW/"maturity"/phase/condition/"published"/str(seed) for seed in protocol["order_seeds"]]
        if not all((directory/"complete.json").exists() for directory in scripts):
            continue
        ledgers = [read_json(directory/"complete.json") for directory in scripts]
        if any(run["panel"] != ledgers[0]["panel"] for run in ledgers):
            raise ValueError("Order repeats must share one fixed evaluation panel")
        for kind in ("target", "clean"):
            files = [(directory/f"1000_{kind}.json", directory/f"0000_{kind}.json") for directory in scripts]
            if all(p.exists() and q.exists() for p, q in files):
                interval = estimate(annotation, ledgers[0]["panel"], files)
                intervals.append(dict(phase=phase, condition=condition, panel=kind, **interval))
                print(phase, condition, kind, interval["gain_pp"], interval["lo_pp"], interval["hi_pp"], flush=True)
    write_json(ANALYSIS/"paired_intervals.json", intervals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--condition", action="append")
    args = parser.parse_args()
    main(args.legacy.resolve(), args.condition)
