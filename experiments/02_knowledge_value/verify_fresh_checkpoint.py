"""Explain which historical and fresh fog replay inputs and tensors agree."""
import re

from legacy_rescore import HERE, LEGACY, sha_file, write_json
from legacy_torch import allow_numpy_checkpoint_types


def main():
    import torch

    allow_numpy_checkpoint_types()
    torch.set_num_threads(2)
    base = LEGACY.resolve()
    previous = base/"outputs/adapt_fog"
    current = HERE/"raw/fresh_replay/online"
    configs = [(d/"config.yaml").read_text(encoding="utf-8") for d in (previous, current)]
    configs = [re.sub(r"^OUTPUT_DIR:.*$", "OUTPUT_DIR: <experiment output>", text, flags=re.M) for text in configs]
    if configs[0] != configs[1]:
        raise ValueError("Archived and regenerated detector settings differ")
    initial = [torch.load(d/"initial_adapters.pth", map_location="cpu", weights_only=True) for d in (previous, current)]
    state_files = [d/"adapted_model.pth" for d in (previous, current)]
    state = [torch.load(path, map_location="cpu", weights_only=True)["model"] for path in state_files]
    keys = initial[0].keys()
    if keys != initial[1].keys() or state[0].keys() != state[1].keys():
        raise ValueError("Archive and regenerated model structures differ")
    changed = {key: (state[1][key]-state[0][key]).double() for key in keys}
    logs = [(previous/"run.log").read_text(encoding="utf-8"), (current/"command.log").read_text(encoding="utf-8")]
    cudnn = {arm: re.search(r"^\s*- CuDNN ([0-9.]+)", log, re.M)[1] for arm, log in zip(("archived", "fresh"), logs)}
    report = dict(configs_identical_except_output=True, cudnn_runtime=cudnn,
                  initial_adapter_tensors_exact=sum(torch.equal(initial[0][key], initial[1][key]) for key in keys),
                  total_adapter_tensors=len(keys), final_frozen_tensors_exact=sum(
                      torch.equal(state[0][key], state[1][key]) for key in state[0].keys()-keys),
                  total_frozen_tensors=len(state[0].keys()-keys), final_adapter_tensors_exact=sum(
                      not bool(tensor.count_nonzero()) for tensor in changed.values()),
                  final_adapter_max_abs=float(max(tensor.abs().max() for tensor in changed.values())),
                  final_adapter_l2_between_runs=float(sum(tensor.square().sum() for tensor in changed.values()).sqrt()),
                  archived_saved_state_sha256=sha_file(state_files[0]), fresh_saved_state_sha256=sha_file(state_files[1]))
    write_json(HERE/"raw/fresh_replay/checkpoint_comparison.json", report)
    print(report, flush=True)


if __name__ == "__main__":
    main()
