"""Reduce paired offline scores, preserving event and checkpoint resolution."""
from collections import defaultdict
import json
import statistics

import numpy as np

from common import HERE, write_csv, write_json, sha_file


POLICIES = ("P0", "P1", "P2", "P3", "P4")
METRICS = ("map50", "map50_95")
CONTRASTS = (("P3", "P1"), ("P2", "P1"), ("P3", "P4"), ("P2", "P4"))
OUTPUT = HERE / "analysis"


def mean(values):
    return float(np.mean(list(values)))


def summarize(rows, keys, values, event_order, draws):
    """Average matched rows within events, then resample whole events."""
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        fields = tuple(row[k] for k in keys)
        groups[fields][row["event"]].append([row[k] for k in values])
    results = []
    for fields, events in sorted(groups.items()):
        if set(events) != set(event_order):
            raise ValueError(f"Incomplete event coverage for {fields}")
        event_means = np.array([np.mean(events[event], axis=0) for event in event_order])
        low, high = np.percentile(event_means[draws].mean(axis=1), [2.5, 97.5], axis=0)
        result = dict(zip(keys, fields))
        result.update(events=len(events), matched_rows=sum(map(len, events.values())))
        for i, key in enumerate(values):
            result.update({key: float(event_means[:, i].mean()), key+"_lo": float(low[i]), key+"_hi": float(high[i])})
        results.append(result)
    return results


def mission_average(points, key, horizon):
    x = np.array([point["images"] for point in points])
    y = np.array([point[key] for point in points])
    if x[0] != 0 or x[-1] != horizon or np.any(np.diff(x) < 0):
        raise ValueError("Invalid checkpoint integration horizon")
    return float(np.sum(np.diff(x)*(y[:-1]+y[1:])/2) / horizon)


def analyze(protocol, scored):
    events = protocol["events"]
    draws = np.random.default_rng(protocol["bootstrap_seed"]).integers(len(events), size=(protocol["bootstrap_reps"], len(events)))
    checkpoint, handoffs, effort, recoveries, survey = [], [], [], [], []
    primary_points, post, event_intervals = [], [], []
    by_run = {}
    for event in scored:
        event_id = event["event"]
        interval = event["geography_interval"]
        event_intervals.append(dict(event=event_id, estimate=interval["estimate"], lo=interval["lo"],
                                    hi=interval["hi"], units=interval["n_groups"], unit="geographic_group"))
        for run in event["records"]:
            scenario, seed, policy = (run[k] for k in ("scenario", "seed", "policy"))
            settings = protocol["scenarios"][scenario]
            tag = dict(event=event_id, scenario=scenario, seed=seed, policy=policy)
            by_run[event_id, scenario, seed, policy] = run
            checkpoint.extend(dict(**tag, **row) for row in run["checkpoints"])
            for h in run["handoffs"]:
                handoffs.append(dict(**tag, **{k: v for k, v in h.items() if k != "contributors"}))
                if policy == "P4":
                    continue
                previous = next(r for r in run["checkpoints"] if r["segment"] == h["boundary"] and r["phase"] == "end")
                observed = [p for p in run["checkpoints"] if p["segment"] == h["boundary"] + 1]
                for delta in protocol["recovery_tolerance_pp"]:
                    recovery = next((p["offset"] for p in observed if 100*(p["map50_95"]-previous["map50_95"]) >= -delta - 1e-12), None)
                    recoveries.append(dict(**tag, boundary=h["boundary"], tolerance_pp=delta, recovered=recovery is not None,
                                           recovery_images=recovery, censor_images=settings["interval"],
                                           outgoing_ap5095=previous["map50_95"]))
            for n in settings["configurations"]:
                horizon = n * settings["interval"]
                points = [p for p in run["checkpoints"] if p["segment"] <= n]
                updates = [r for r in run["updates"] if r["segment"] <= n]
                replacements = [h for h in run["handoffs"] if h["boundary"] < n]
                effort.append(dict(**tag, uavs=n, images=horizon, updates=sum(r["updated"] for r in updates),
                                   opportunities=sum(r["opportunity"] for r in updates),
                                   adapt_ms=sum(r["adapt_ms"] for r in updates),
                                   payload_bytes=sum(h["payload_bytes"] for h in replacements),
                                   serialize_ms=sum(h["serialize_ms"] for h in replacements),
                                   load_ms=sum(h["decode_ms"]+h["restore_ms"] for h in replacements),
                                   average_map50=mission_average(points, "map50", horizon),
                                   average_map50_95=mission_average(points, "map50_95", horizon),
                                   mean_checkpoint_map50=mean(point["map50"] for point in points),
                                   mean_checkpoint_map50_95=mean(point["map50_95"] for point in points)))
        survey.extend(event["survey"])
    for event in events:
        for scenario, settings in protocol["scenarios"].items():
            for seed in protocol["seeds"]:
                for policy, comparator in CONTRASTS:
                    left, right = (by_run[event, scenario, seed, p]["checkpoints"] for p in (policy, comparator))
                    for a, b in zip(left, right):
                        if (a["images"], a["segment"], a["phase"]) != (b["images"], b["segment"], b["phase"]):
                            raise ValueError("Unmatched checkpoints in paired analysis")
                        if a["segment"] == 1:
                            continue
                        delta = dict(event=event, scenario=scenario, seed=seed, policy=policy, comparator=comparator,
                                     boundary=a["segment"]-1, offset=a["offset"], images=a["images"],
                                     map50_pp=100*(a["map50"]-b["map50"]), map50_95_pp=100*(a["map50_95"]-b["map50_95"]))
                        post.append(delta)
                        if a["offset"] == 0 and scenario == "main" and (policy, comparator) == ("P3", "P1"):
                            primary_points.append(delta)

    primary = summarize(primary_points, ("policy", "comparator"), ("map50_pp", "map50_95_pp"), events, draws)[0]
    event_intervals.append(dict(event="Event-equal mean", estimate=primary["map50_95_pp"], lo=primary["map50_95_pp_lo"],
                                hi=primary["map50_95_pp_hi"], units=len(events), unit="disaster_event"))
    signs = [dict(**p, beneficial=float(p["map50_95_pp"] > protocol["neutral_tolerance_pp"]),
                  harmful=float(p["map50_95_pp"] < -protocol["neutral_tolerance_pp"]))
             for p in post if p["offset"] == 0 and p["comparator"] == "P1"]
    for row in signs:
        row["neutral"] = 1. - row["beneficial"] - row["harmful"]
    files = ("beneficial", "neutral", "harmful")
    outcome_summary = summarize(signs, ("scenario", "policy", "comparator"), files, events, draws)
    outcome = next(r for r in outcome_summary if r["scenario"] == "main" and r["policy"] == "P3")
    labels = defaultdict(list)
    for row in signs:
        labels[row["event"], row["scenario"], row["policy"]].append(row)
    event_outcomes = [dict(event=event, scenario=scenario, policy=policy, comparisons=len(rows),
                           **{key: sum(int(row[key]) for row in rows) for key in files})
                      for (event, scenario, policy), rows in sorted(labels.items())]

    def paired_mission(rows, keys):
        values = {(r["event"], r["scenario"], r["seed"], r["uavs"], r["policy"]): r for r in rows}
        pairs = []
        for (event, scenario, seed, n, policy), row in values.items():
            for candidate, reference in CONTRASTS:
                if policy != candidate:
                    continue
                comparator = values[event, scenario, seed, n, reference]
                if any(row[k] is None or comparator[k] is None for k in keys):
                    raise ValueError("Undefined mission AP in a paired event")
                pairs.append(dict(event=event, scenario=scenario, seed=seed, uavs=n, policy=policy, comparator=reference,
                                  **{k+"_pp": 100*(row[k]-comparator[k]) for k in keys}))
        return summarize(pairs, ("scenario", "uavs", "policy", "comparator"), tuple(k+"_pp" for k in keys), events, draws)

    checkpoint_curve = summarize([r for r in checkpoint if r["scenario"] == "main"],
                                 ("policy", "segment", "offset", "images", "phase"), METRICS, events, draws)
    changes = summarize([r for r in handoffs if r["scenario"] == "main"], ("policy", "boundary", "images"),
                        ("ap50_change_pp", "ap5095_change_pp"), events, draws)
    gains = summarize(post, ("scenario", "policy", "comparator", "offset"), ("map50_pp", "map50_95_pp"), events, draws)
    sensitivity_rows = [r for r in post if r["offset"] == 0 and r["boundary"] <= 2]
    sensitivity = summarize(sensitivity_rows, ("scenario", "policy", "comparator"), ("map50_pp", "map50_95_pp"), events, draws)
    average_fields = ("average_map50", "average_map50_95", "mean_checkpoint_map50", "mean_checkpoint_map50_95", "updates", "adapt_ms")
    averages = summarize(effort, ("scenario", "uavs", "policy"), average_fields, events, draws)
    survey_summary = summarize(survey, ("scenario", "uavs", "policy"), METRICS, events, draws)
    mission_pairs = paired_mission(effort, ("average_map50", "average_map50_95"))
    survey_pairs = paired_mission(survey, METRICS)

    recovery_curve = []
    for r in recoveries:
        if r["scenario"] != "main":
            continue
        for offset in [0, *protocol["scenarios"]["main"]["milestones"]]:
            recovery_curve.append(dict(event=r["event"], policy=r["policy"], tolerance_pp=r["tolerance_pp"],
                                       offset=offset, cumulative=float(r["recovered"] and r["recovery_images"] <= offset)))
    recovery_summary = summarize(recovery_curve, ("policy", "tolerance_pp", "offset"), ("cumulative",), events, draws)
    for row in recovery_summary:
        row["unrecovered_fraction"] = 1. - row["cumulative"] if row["offset"] == protocol["scenarios"]["main"]["interval"] else None

    transfers = [h for h in handoffs if h["policy"] in ("P2", "P3")]
    if any(h["equal_tiles"] != h["tiles"] for h in transfers):
        raise ValueError("Transfer fidelity mismatch")
    timing = dict(count=len(transfers), prediction_tiles=sum(h["tiles"] for h in transfers),
                  detections=sum(h["detections"] for h in transfers), bytes_min=min(h["payload_bytes"] for h in transfers),
                  bytes_max=max(h["payload_bytes"] for h in transfers))
    for name, values in (("serialize_ms", [h["serialize_ms"] for h in transfers]),
                         ("load_ms", [h["decode_ms"]+h["restore_ms"] for h in transfers]),
                         ("receiver_init_ms", [h["receiver_init_ms"] for h in transfers])):
        timing[name] = dict(median=statistics.median(values), p05=float(np.percentile(values, 5)), p95=float(np.percentile(values, 95)))

    tables = dict(checkpoints=checkpoint, handoffs=handoffs, effort=effort, survey=survey, recovery=recoveries,
                  paired_checkpoints=post, primary_pairs=primary_points, event_effects=event_intervals,
                  outcome_summary=outcome_summary, outcomes_by_event=event_outcomes,
                  checkpoint_curve=checkpoint_curve, immediate_changes=changes, replacement_gains=gains,
                  recovery_curve=recovery_summary, mission_averages=averages, survey_summary=survey_summary,
                  interval_sensitivity=sensitivity, paired_missions=mission_pairs, paired_survey=survey_pairs)
    for name, rows in tables.items():
        write_csv(OUTPUT / f"{name}.csv", rows)
    write_json(OUTPUT / "summary.json", dict(primary=primary, outcome=outcome, timing=timing,
               recovered=[r for r in recovery_summary if r["offset"] == protocol["scenarios"]["main"]["interval"]],
               scenario_runs=sum(len(r["records"]) for r in scored), panel_states=sum(r["panel_states"] for r in scored),
               survey_rows=len(survey), events=[dict(event=e["event"], tiles=e["panel_tiles"], boxes=e["panel_boxes"], groups=e["panel_groups"])
               for e in scored], source_adapter=scored[0]["initial_adapter"], base_state=scored[0]["base"],
               score_sha={e: sha_file(HERE/"scored"/f"{e}.json") for e in events}))


def main():
    protocol = json.loads((HERE / "frozen/protocol.json").read_text())
    scored = [json.loads((HERE / "scored" / f"{e}.json").read_text()) for e in protocol["events"]]
    if len({e["base"] for e in scored}) != 1 or len({e["initial_adapter"] for e in scored}) != 1:
        raise ValueError("Different source states across events")
    OUTPUT.mkdir(exist_ok=True)
    analyze(protocol, scored)


if __name__ == "__main__":
    main()
