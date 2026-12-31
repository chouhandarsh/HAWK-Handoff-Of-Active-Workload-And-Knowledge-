"""Reproduce both historical single-handoff runs without changing their archives."""
import importlib
from pathlib import Path
import sys

from common import HERE, read_csv, sha_file, write_json, load_detector_environment


def main():
    import kaho_source
    version = load_detector_environment()
    import numpy as np
    import torch

    destination = HERE / "reproduction"
    destination.mkdir(exist_ok=True)
    finished = destination / "verification.json"
    if finished.exists():
        print(f"Verified replay already exists at {finished}")
        return
    records = []
    for module_name, archive, models in (
        ("07_transfer", "knowledge_transfer", ("A", "B", "C_before", "C_after")),
        ("08_stream", "replacement", ("conventional", "kaho", "uninterrupted")),
    ):
        module = importlib.import_module(module_name)
        module.out = destination / archive
        historical = Path("results") / archive
        names = ["results.csv", "differences.csv"]
        names += ["test_order.csv"] if archive == "knowledge_transfer" else ["order.csv", "updates.csv"]
        archives = [f"{seed}_{model}.npz" for seed in (1729, 2718, 31415) for model in models]
        before = {name: sha_file(historical / name) for name in names + archives}
        if not (module.out / "summary.json").exists():
            module.main()
        for name in names:
            if read_csv(module.out / name) != read_csv(historical / name):
                raise ValueError(f"Historical table differs: {archive}/{name}")
        count = matches = 0
        for name in archives:
            with np.load(module.out / name) as new, np.load(historical / name) as old:
                if new.files != old.files:
                    raise ValueError(f"Prediction archive keys differ: {name}")
                for key in old.files:
                    np.testing.assert_array_equal(new[key], old[key], err_msg=f"{name}/{key}")
                    count += 1
                    matches += len(old[key])
        if before != {name: sha_file(historical / name) for name in before}:
            raise ValueError(f"Historical files changed during replay: {archive}")
        records.append(dict(archive=archive, prediction_arrays=count, detections=matches,
                            scoring_rows=len(read_csv(historical / "results.csv")),
                            identical_tables=names, historical_sha256=before))
    write_json(finished, dict(runs=records, torch=str(torch.__version__), ultralytics=version,
                              python=sys.version, gpu=torch.cuda.get_device_name()))
    print(f"Exact historical replay verified at {finished}")


if __name__ == "__main__":
    main()
