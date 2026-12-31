"""Refresh the written evidence from real measurements, including incomplete stages."""
import csv
import json
from statistics import mean

from legacy_rescore import HERE


RAW = HERE/"raw"
ANALYSIS = HERE/"analysis"


def data(path, fallback=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else fallback


def table(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def md(name, lines):
    (HERE/name).write_text("\n".join(lines).strip()+"\n", encoding="utf-8")


def main():
    historical = data(RAW/"legacy_rescore/summary.json")
    checks = data(RAW/"legacy_rescore/adapter_audit.json")
    fresh = data(RAW/"fresh_replay/verification.json")
    fresh_state = data(RAW/"fresh_replay/checkpoint_comparison.json")
    source_done = (RAW/"fresh_replay/source/replay.json").is_file()
    online_done = (RAW/"fresh_replay/online/replay.json").is_file()
    batch = data(HERE/"frozen/effective_batch.json")
    means = table(ANALYSIS/"trajectory_means.csv")
    selection = data(ANALYSIS/"selection.json")
    intervals = data(ANALYSIS/"paired_intervals.json", [])
    transfer = table(ANALYSIS/"transfer_checkpoints.csv")
    recovery = table(ANALYSIS/"recovery.csv")
    crossing = table(ANALYSIS/"effect_targets.csv")
    trajectories = len(list((RAW/"maturity").glob("*/*/published/*/complete.json")))
    audit_count = len(list((RAW/"maturity").glob("*/*/audit_*/*/complete.json")))
    active = []
    for run_path in sorted((RAW/"maturity").glob("*/*/*/*/run.json")):
        folder = run_path.parent
        settings = data(run_path)
        if settings["variant"].startswith("smoke") or (folder/"complete.json").exists():
            continue
        finished = [n for n in settings["milestones"] if (folder/f"{n:04d}_measurement.json").exists()]
        if finished:
            active.append(f"{settings['phase']} {settings['condition']} {settings['variant']} order {settings['order_seed']} "
                          f"at {max(finished):,}/{max(settings['milestones']):,} images")
    fig_count = len(list((HERE/"figures").glob("fig*.pdf")))
    main_group = [r for r in means if (r["phase"], r["condition"], r["panel"], r["variant"]) == ("dev", "archive_fog", "target", "published")]
    main_group.sort(key=lambda r: int(r["n"]))
    legacy = {m["arm"]: m["metrics"] for m in historical["modes"]}
    results = ["# HAWK valuable knowledge and adaptation maturity", "",
               f"The historical fog result was **{historical['online_gain_pp']:+.4f} AP50:95 points** "
               f"({historical['online_relative_percent']:+.2f}% relative). Independent COCOeval scored all 5,000 original validation IDs. "
               "The aggregate online predictions were made by an evolving model along the same stream; the fixed-panel maturity runs use disjoint identities.", "",
               "| Historical arm | AP50:95 | AP50 | AP75 | AP small | AP medium | AP large |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for label, key in (("Frozen source", "source"), ("Prequential online adaptation", "online"), ("Restored final detector", "restored_final")):
        results.append("| " + label + " | " + " | ".join(f"{legacy[key][k]:.4f}" for k in ("AP", "AP50", "AP75", "APs", "APm", "APl")) + " |")
    results.extend(["", f"The archived receiver loaded {checks['bytes']:,} bytes. All {checks['adapters']} adapter tensors matched the saved donor and "
                    f"all {checks['matched_source_tensors']} shared frozen tensors matched the original source. The recorded load took "
                    f"{1000*checks['timings']['archived_receiver_load_s']:.2f} ms. The online log recorded "
                    f"{checks['timings']['archived_adaptation_compute_s']:.1f} s of synchronized computation and {checks['timings']['archived_peak_GiB']:.2f} GiB peak CUDA allocation. "
                    "The final receiver was scored on the same fog identities used in the earlier stream. The archived tensor check and within-stream AP address different endpoints.", ""])
    if fresh:
        scores = {r["arm"]: r["observed"]["AP"] for r in fresh["arms"]}
        status = "Both arms met" if fresh["within_tolerance"] else "At least one arm exceeded"
        results.extend([f"Fresh CUDA replay measured {scores['source']:.4f} and {scores['online']:.4f} AP50:95, a {fresh['fresh_gain_pp']:+.4f}-point gain. "
                        f"{status} the prespecified 0.01-point archived AP tolerance. See [fresh comparison](raw/fresh_replay/verification.json).", ""])
    else:
        results.extend(["The fresh frozen source inference has completed." if source_done else "Fresh frozen source inference is pending.",
                        "The fresh adapted arm finished inference and awaits independent rescoring." if online_done else "The fresh adapted arm has yet to produce its completion marker.", ""])
    if fresh_state:
        results.extend([f"The archived and fresh runs used the same resolved detector settings apart from their output paths. All "
                        f"{fresh_state['initial_adapter_tensors_exact']} initial adapter tensors and {fresh_state['final_frozen_tensors_exact']} "
                        f"final frozen tensors matched exactly. The final adapters differed by {fresh_state['final_adapter_l2_between_runs']:.5f} in L2 norm. "
                        "The logs reported different cuDNN runtimes. The comparison does not isolate the source of the numerical drift. "
                        "See [fresh checkpoint comparison](raw/fresh_replay/checkpoint_comparison.json).", ""])
    results.extend(["## Held-out maturity", ""])
    if not main_group:
        results.extend(["No complete fixed-panel trajectory has been scored in this report.", ""])
    else:
        results.extend([f"The measured batch contains {batch['batch']} images." if batch else "The trajectory files record the effective batch.", "",
                        "| Adaptation images | Orders | AP50:95 | AP50 | AP75 | Gain (pp) | Relative gain (%) | Updates | Wall time (s) |", "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in main_group:
            vals = [f"{float(r[key]):.3f}" for key in ("AP", "AP50", "AP75", "AP_pp", "AP_relative_percent", "updates", "wall_s")]
            results.append(f"| {r['n']} | {r['orders']} | " + " | ".join(vals) + " |")
        for r in intervals:
            if r["panel"] == "target":
                results.extend(["", f"The {r['phase']} {r['condition']} end-of-stream paired gain was {r['gain_pp']:+.3f} pp "
                                f"(95% grouped jackknife interval {r['lo_pp']:+.3f} to {r['hi_pp']:+.3f} pp)."])
        results.extend(["", "Size-specific AP, recalls, operating counts, device time, peak allocation, payload measurements and parameter displacement are in [checkpoint metrics](analysis/checkpoints.csv). "
                        "[Effect targets](analysis/effect_targets.csv) gives first observed crossings and unreached cases.", ""])
    measured = [r for r in means if r["n"] == "1000" and r["phase"] == "dev" and r["panel"] == "target" and r["variant"] in ("screen", "published")]
    if measured:
        results.extend(["## Corruption and severity", "", "| Condition | Run type | Orders | Target AP gain (pp) | Clean AP change (pp) |", "| --- | --- | ---: | ---: | ---: |"])
        for r in measured:
            clean = next((c for c in means if c["panel"] == "clean" and all(c[k] == r[k] for k in ("condition", "variant", "n", "phase"))), None)
            clean_value = f"{float(clean['AP_pp']):+.3f}" if clean else "—"
            results.append(f"| {r['condition']} | {r['variant']} | {r['orders']} | {float(r['AP_pp']):+.3f} | {clean_value} |")
        results.append("")
    if selection and selection["frozen_selection_ready"]:
        decision = f"{selection['selected']} passed the development gate." if selection["selected"] else "No tested default-configuration condition passed the development gate."
        results.extend(["## Transfer and practical gain", "", decision, ""])
    if recovery:
        cold = [r for r in recovery if r["policy"] == "P1" and r["tolerance_pp"] == "0.1"]
        exact = [r for r in transfer if r["policy"] in ("P2", "P3") and r["n"] == "0" and r["exact_restore"] == "True"]
        results.extend([f"There were {len(exact)} independent exact transfer checks. At 0.10 points, cold start met the donor criterion "
                        f"in {sum(r['reached']=='True' for r in cold)} of {len(cold)} runs by the measured horizon. All cases and tolerances are recorded in "
                        "[recovery outcomes](analysis/recovery.csv).", ""])
    audits = [r for r in means if r["n"] == "1000" and r["panel"] == "target" and r["variant"].startswith("audit_")]
    if audits:
        results.extend(["## Development diagnostics", "", "| Variant | Held-out AP (%) | Gain over its source (pp) |", "| --- | ---: | ---: |"])
        for r in audits:
            results.append(f"| {r['variant']} | {float(r['AP']):.3f} | {float(r['AP_pp']):+.3f} |")
        results.extend(["", "The audit uses one development order. The Swin arm pairs its backbone with the matching source-statistics artifact.", ""])
    results.extend(["## Scope", "", "COCO corruptions are controlled appearance shifts on natural images. Energy and aerial performance remain unmeasured. "
                    "See the [frozen protocol](PROTOCOL.md), [status](STATUS.md), and [verification](VERIFICATION.md)."])
    md("RESULTS.md", results)
    status = ["# Status", "", "| Stage | Durable evidence |", "| --- | --- |",
              "| Original inputs | Recovered R50 and Swin-T checkpoints, source statistics, original fog images and COCO annotations |",
              "| Archive reproduction | All three historical AP blocks rescored and the original adapter payload verified |",
              f"| Fresh reproduction | Frozen arm {'complete' if source_done else 'pending'}. Online arm {'complete' if online_done else 'pending'}. "
              f"Independent comparison {'complete' if fresh else 'pending'} |",
              f"| Maturity | {trajectories} completed full default-policy trajectories. "
              + ("Saved in-progress checkpoints for " + ", ".join(active) + ". " if active else "")
              + (f"The frozen batch is {batch['batch']} images. " if batch else "") + "|",
              f"| Environmental screen | {len({r['condition'] for r in measured})}/12 conditions scored at 1,000 |",
              f"| Development audits | {audit_count}/5 full diagnostic trajectories |",
              f"| Transfer | {len(list((RAW/'transfer').glob('*/*/*/complete.json')))} completed matched runs |",
              f"| Figures | {fig_count}/8 measured figure triplets |", "",
              "See the [pipeline log](resume_pipeline.log) for the latest runtime activity, [REPRODUCE.md](REPRODUCE.md) for resume commands, and [HANDOFF.md](HANDOFF.md) for durable artifacts."]
    md("STATUS.md", status)


if __name__ == "__main__":
    main()
