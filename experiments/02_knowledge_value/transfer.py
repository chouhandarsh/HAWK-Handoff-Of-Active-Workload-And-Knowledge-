"""Compare cold and checkpoint replacement on frozen, disjoint COCO identities."""
import argparse
import json
import logging
from pathlib import Path

from legacy_rescore import HERE, LEGACY, sha_file, write_json
from maturity import (RAW, Inputs, AdaptStream, UnlabeledEvaluator, build, configuration, device_timed, initialize_imports,
                      inspect_predictions, load_resume, load_study, read_json, restore, adapter_state)


POLICIES = ("P0", "P1", "P2", "P3", "P4")


def check_independent(donor, receiver):
    def storage(model):
        return {value.untyped_storage().data_ptr() for value in model.state_dict().values() if value.numel()}
    if donor is receiver or storage(donor) & storage(receiver):
        raise ValueError("Handoff receiver and donor share detector state")


def run(base, protocol, catalog, orders, condition, phase, seed, batch):
    import torch
    from detectron2.evaluation import inference_on_dataset_online_adaptation
    target = next(r for r in protocol["environment_conditions"] if r["name"] == condition)
    donor_directory = RAW/"maturity"/phase/condition/"published"/str(seed)
    donor_run = read_json(donor_directory/"complete.json")
    donor_point = read_json(donor_directory/"1000_measurement.json")
    payload_file = donor_directory/"1000_adapter.pth"
    if sha_file(payload_file) != donor_point["payload_sha256"]:
        raise ValueError("Donor adapter file differs from its ledger")
    donor_prediction_path = donor_directory/"1000_target.json"
    if sha_file(donor_prediction_path) != donor_point["predictions_sha256"]:
        raise ValueError("Donor predictions differ from their ledger")
    archived = read_json(donor_prediction_path)
    recovery = orders[phase+"_recovery", seed]
    panel = [r["id"] for r in catalog[phase+"_panel"]]
    all_roles = donor_run["stream"] + recovery + panel
    if len(all_roles) != len(set(all_roles)) or panel != donor_run["panel"] or donor_run["batch"] != batch:
        raise ValueError("Transfer measurement requires disjoint donor, recovery, and fixed evaluation identities")
    output = RAW/"transfer"/phase/condition/str(seed)
    output.mkdir(parents=True, exist_ok=True)
    completed = output/"complete.json"
    if completed.exists():
        return
    configured = configuration(base, batch, output)
    inputs = Inputs(configured, base, catalog[phase+"_recovery"]+catalog[phase+"_panel"], protocol)
    donor, donor_optimizer = build(configured)
    full_local = donor_directory/"continuation.pth"
    n, prior = load_resume(full_local, donor, donor_optimizer)
    if n != 1000 or adapter_state(donor).keys() != torch.load(payload_file, weights_only=True, map_location="cpu").keys():
        raise ValueError("Incorrect donor maturation state")
    milestones = sorted({n for n in protocol["checkpoints"] if n <= len(recovery)} | {len(recovery)})
    evidence = []
    source_predictions = None
    for policy in POLICIES:
        if policy == "P4":
            model, optimizer = donor, donor_optimizer
            init_ms = 0.
        else:
            (model, optimizer), init_ms = device_timed(lambda: build(configured))
            check_independent(donor, model)
        restored_ms = 0.
        if policy in ("P2", "P3"):
            if optimizer.state:
                raise ValueError("Receiver optimizer starts with unexpected history")
            _, restored_ms = device_timed(lambda: restore(model, torch.load(payload_file, map_location="cpu", weights_only=True)))
            for key, tensor in model.state_dict().items():
                if not torch.equal(tensor, donor.state_dict()[key]):
                    raise ValueError(f"Transfer failed to reconstruct the donor's model state: {key}")
        opened = inspect_predictions(model, inputs, panel, target, batch)
        if policy == "P0":
            source_predictions = opened
        if policy == "P1" and opened != source_predictions:
            raise ValueError("Cold start differs from the frozen source")
        if policy in ("P2", "P3", "P4") and opened != archived:
            raise ValueError(f"Incoming fixed-panel predictions differ from the donor: {policy}")
        updates = 0

        def count(*_):
            nonlocal updates
            updates += 1

        optimizer.register_step_post_hook(count)
        timing = dict(init_ms=init_ms, restore_ms=restored_ms, payload_bytes=donor_point["bytes"] if restored_ms else 0,
                      serialize_ms=donor_point["serialize_ms"] if restored_ms else 0., exact_restore=policy in ("P2", "P3"),
                      inherited_optimizer=(policy == "P4"))
        if timing["payload_bytes"]:
            timing["estimated_link_seconds"] = {str(rate): 8*timing["payload_bytes"]/(rate*1e6) for rate in (1, 10, 100)}

        def checkpoint(n, stream, predictions=None):
            if n not in milestones:
                return
            path = output/f"{policy}_{n:04d}.json"
            write_json(path, inspect_predictions(model, inputs, panel, target, batch) if predictions is None else predictions)
            row = dict(policy=policy, n=n, wall_s=stream.wall_s, device_s=stream.device_s,
                       updates=updates, peak=stream.peak, predictions_sha256=sha_file(path))
            evidence.append(row)
            write_json(output/f"{policy}_{n:04d}_measurement.json", dict(**row, **timing))
            print(phase, condition, seed, policy, n, updates, flush=True)

        stream = AdaptStream(recovery, batch, inputs, target, checkpoint)
        checkpoint(0, stream, opened)
        if policy in ("P1", "P3", "P4"):
            inference_on_dataset_online_adaptation(configured, model, stream, optimizer, UnlabeledEvaluator(), 0, None,
                                                   is_used=prior["updates"] if policy == "P4" else 0,
                                                   domain_name=condition)
        else:
            for n in milestones[1:]:
                checkpoint(n, stream, opened)
        del model, optimizer
    write_json(completed, dict(phase=phase, condition=condition, seed=seed, batch=batch, panel=panel, recovery=recovery,
               donor_prediction=donor_prediction_path.relative_to(HERE).as_posix(), donor_payload=payload_file.relative_to(HERE).as_posix(),
               donor_updates=prior["updates"], milestones=milestones, observations=evidence))
    if inputs.archive is not None:
        inputs.archive.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--condition", required=True)
    parser.add_argument("--phase", choices=("dev", "confirm"), default="dev")
    parser.add_argument("--seed", type=int, action="append")
    parser.add_argument("--batch", type=int, default=4)
    args = parser.parse_args()
    base = args.legacy.resolve()
    initialize_imports(base)
    logging.basicConfig(level=logging.INFO)
    protocol, catalog, orders = load_study(base)
    for seed in args.seed or protocol["order_seeds"]:
        run(base, protocol, catalog, orders, args.condition, args.phase, seed, args.batch)
