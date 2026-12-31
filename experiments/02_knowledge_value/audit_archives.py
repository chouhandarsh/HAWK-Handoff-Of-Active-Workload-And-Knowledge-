"""Audit the recovered detector assets, legacy sampler and adapter payload."""
import argparse
import math
from pathlib import Path
import re

from legacy_rescore import HERE, LEGACY, sha_file, write_json
from legacy_torch import allow_numpy_checkpoint_types


def main(base):
    import torch
    allow_numpy_checkpoint_types()
    destination = HERE/"raw/legacy_rescore"
    transfer = base/"outputs/adapt_fog"
    payload_path = transfer/"knowledge_payload.pth"
    initial_path = transfer/"initial_adapters.pth"
    donor_path = transfer/"adapted_model.pth"
    source_path = base/"source_model/faster_rcnn_r50_coco.pth"

    def tensors(path):
        return torch.load(path, map_location="cpu", weights_only=True)

    payload, initial, donor, source = [tensors(path) for path in (payload_path, initial_path, donor_path, source_path)]
    donor, source = donor["model"], source.get("model", source)
    if payload.keys() != initial.keys() or len(payload) == 0:
        raise ValueError("Archived adapter payload and initialization disagree on keys")
    if any(not torch.equal(tensor, donor[key]) for key, tensor in payload.items()):
        raise ValueError("An archived transferable tensor differs from the saved donor")
    unchanged = sorted(source.keys() & donor.keys() - payload.keys())
    differences = [key for key in unchanged if not torch.equal(torch.as_tensor(source[key]), donor[key])]
    if differences:
        raise ValueError(f"Changed source tensors outside the adapter payload: {differences[:12]}")
    by_stage = {}
    for key, tensor in payload.items():
        stage = key.split(".")[2]
        residual = tensor-initial[key]
        result = by_stage.setdefault(stage, dict(parameters=0, changed=0, squared_displacement=0.))
        result["parameters"] += tensor.numel()
        result["changed"] += int(residual.count_nonzero())
        result["squared_displacement"] += residual.double().square().sum().item()
    for row in by_stage.values():
        row["l2"] = math.sqrt(row["squared_displacement"])
    log = (transfer/"run.log").read_text(encoding="utf-8", errors="replace")
    receiver_log = (base/"outputs/uav_b_v2/run.log").read_text(encoding="utf-8", errors="replace")
    delta = math.sqrt(sum(r["squared_displacement"] for r in by_stage.values()))
    inference = re.search(r"5000, ([\d.]+)\)", log)[1]
    timings = dict(archived_adaptation_compute_s=float(inference),
                   archived_receiver_load_s=float(re.search(r"Loading time: ([\d.]+)", receiver_log)[1]),
                   archived_peak_GiB=float(re.search(r"Peak GPU memory:\s*([\d.]+)", log)[1]),
                   archived_gate_accepted=5000, archival_serialization_s=None, energy=None)
    asset_checks = {str(path.relative_to(base)): sha_file(path) for path in (payload_path, initial_path, donor_path, source_path)}
    write_json(destination/"adapter_audit.json", dict(adapters=len(payload), bytes=payload_path.stat().st_size,
               full_checkpoint_bytes=donor_path.stat().st_size, matched_source_tensors=len(unchanged),
               uncovered_donor_tensors=sorted(donor.keys()-source.keys()-payload.keys()),
               source_only_tensors=sorted(source.keys()-donor.keys()), displacement_l2=delta,
               changed_parameters=sum(r["changed"] for r in by_stage.values()), stages=by_stage,
               timings=timings, inputs=asset_checks))
    print(f"Verified {len(payload)} archived adapter tensors and {len(unchanged)} common frozen tensors")
    audit_source_statistics(base, destination)


def audit_source_statistics(base, destination):
    import torch
    torch.set_num_threads(2)
    findings = {}
    for model in ("R50", "swinT"):
        path = base/f"feature_stats/COCO_{model}_stats.pt"
        saved = torch.load(path, map_location="cpu", weights_only=True)
        layers = {}
        for part in ("gl", "fg"):
            means, covariances, ridges, errors = [], [], [], []
            for avg, cov in saved[part].values():
                avg, cov = torch.as_tensor(avg), torch.as_tensor(cov)
                if cov.shape != (avg.numel(), avg.numel()) or not torch.isfinite(avg).all() or not torch.isfinite(cov).all():
                    raise ValueError(f"Invalid recovered feature moments {model}/{part}")
                means.append(avg.numel())
                covariances.append(float(cov.diagonal().min()))
                ridges.append(float(cov.max())/30.)
                errors.append(float((cov-cov.T).abs().max()))
            layers[part] = dict(vectors=len(means), dimensions=sorted(set(means)), minimum_diagonal=min(covariances),
                                minimum_operational_ridge=min(ridges), largest_asymmetry=max(errors))
        findings[model] = dict(sha256=sha_file(path), artifact_bytes=path.stat().st_size, top_level_keys=sorted(saved),
                              loss_reference_features=len(saved["kl_div"]), moments=layers)
    write_json(destination/"source_statistics_audit.json", findings)
    print("Recovered R50 and Swin-T source statistics passed shape and finiteness checks", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    args = parser.parse_args()
    main(args.legacy.resolve())
