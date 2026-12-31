"""Score matched replacement runs and first observed recovery with censoring."""
import argparse

from legacy_rescore import HERE, LEGACY, sha_file
from score import ANALYSIS, RAW, coco_score, read_json, save_csv


def main(base):
    ANALYSIS.mkdir(exist_ok=True)
    protocol = read_json(HERE/"frozen/protocol.json")
    annotation_path = base/"datasets/coco/annotations/instances_val2017.json"
    if sha_file(annotation_path) != protocol["source_inputs"]["datasets/coco/annotations/instances_val2017.json"]:
        raise ValueError("COCO labels changed")
    annotation = read_json(annotation_path)
    rows, recoveries = [], []
    for manifest in sorted((RAW/"transfer").glob("*/*/*/complete.json")):
        run = read_json(manifest)
        directory = manifest.parent
        donor = coco_score(annotation, run["panel"], HERE/run["donor_prediction"])
        cache = {}
        by_policy = {}
        for trace in run["observations"]:
            n, policy = trace["n"], trace["policy"]
            predictions = directory/f"{policy}_{n:04d}.json"
            key = trace["predictions_sha256"]
            if sha_file(predictions) != key:
                raise ValueError(f"Transfer predictions changed: {predictions}")
            if key not in cache:
                cache[key] = coco_score(annotation, run["panel"], predictions)
            record = read_json(directory/f"{policy}_{n:04d}_measurement.json")
            record.pop("estimated_link_seconds", None)
            record.update(phase=run["phase"], condition=run["condition"], seed=run["seed"], donor_AP=donor["AP"],
                          **cache[key], ap_minus_donor_pp=cache[key]["AP"]-donor["AP"])
            if policy in ("P2", "P3", "P4") and n == 0 and record["ap_minus_donor_pp"] != 0:
                raise ValueError("Exact incoming inference must preserve AP")
            by_policy.setdefault(policy, []).append(record)
            rows.append(record)
        for policy, points in by_policy.items():
            for tolerance in protocol["recovery_tolerance_pp"]:
                match = next((r for r in points if r["ap_minus_donor_pp"] >= -tolerance), None)
                recoveries.append(dict(phase=run["phase"], condition=run["condition"], seed=run["seed"], policy=policy,
                                  tolerance_pp=tolerance, recovery_n=match["n"] if match else None,
                                  recovery_s=match["wall_s"] if match else None,
                                  recovery_updates=match["updates"] if match else None, reached=match is not None,
                                  censored_at=points[-1]["n"], final_gap_pp=points[-1]["ap_minus_donor_pp"],
                                  donor_AP=donor["AP"]))
    save_csv(ANALYSIS/"transfer_checkpoints.csv", rows)
    save_csv(ANALYSIS/"recovery.csv", recoveries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=type(LEGACY), default=LEGACY)
    args = parser.parse_args()
    main(args.legacy.resolve())
