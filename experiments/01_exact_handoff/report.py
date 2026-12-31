"""Write the results, verification record and IEEE fragment from measured data."""
from collections import Counter
import json
from pathlib import Path
from statistics import mean

from common import HERE, read_csv, sha_file, write_json


ANALYSIS = HERE / "analysis"
LABELS = dict(P0="Frozen source", P1="Cold-start TTA", P2="Transfer then freeze",
              P3="Transfer and continue TTA", P4="Uninterrupted TTA")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def choose(rows, **match):
    matches = [row for row in rows if all(str(row[key]) == str(value) for key, value in match.items())]
    if len(matches) != 1:
        raise ValueError(f"Expected one result for {match}, got {len(matches)}")
    return matches[0]


def pct(x):
    return f"{100*float(x):.3f}"


def estimate(row, key):
    return f"{float(row[key]):+.3f} [{float(row[key+'_lo']):+.3f}, {float(row[key+'_hi']):+.3f}]"


def text(name, content):
    (HERE / name).write_text(content.strip() + "\n", encoding="utf-8")


def published_files():
    for path in (HERE / "figures").glob("fig*.*"):
        if path.suffix not in (".csv", ".pdf", ".png"):
            continue
        yield path.relative_to(HERE).as_posix(), sha_file(path)


def main():
    protocol = load(HERE / "frozen/protocol.json")
    summary = load(ANALYSIS / "summary.json")
    replay = load(HERE / "reproduction/verification.json")
    rescored = load(HERE / "scored/rescore_verification.json")
    if rescored["events"] != protocol["events"] or not rescored["independently_verified"] or rescored["files"] != summary["score_sha"]:
        raise ValueError("Full independent rescoring has not been verified")
    for source in replay["runs"]:
        for file, digest in source["historical_sha256"].items():
            if sha_file(Path("results")/source["archive"]/file) != digest:
                raise ValueError(f"Historical result changed: {source['archive']}/{file}")
    for file, digest in protocol["pins"].items():
        if sha_file(file) != digest:
            raise ValueError(f"Frozen dependency changed: {file}")
    figures = dict(sorted(published_files()))
    if len(figures) != 21:
        raise ValueError("Seven figure triplets are required")

    primary = summary["primary"]
    outcome = summary["outcome"]
    timing = summary["timing"]
    overlap_file = HERE / "raw/overlap_timing.json"
    overlap = load(overlap_file) if overlap_file.exists() else None
    timing_context = ("Santa Rosa used a separate event process on the same GPU during part of the run. "
                      "The timing measurements reflect the resulting shared-device workload. "
                      "See [execution timing note](raw/overlap_timing.json)." if overlap else "")
    recovered = summary["recovered"]
    mission = read_csv(ANALYSIS/"mission_averages.csv")
    survey = read_csv(ANALYSIS/"survey_summary.csv")
    pairs = read_csv(ANALYSIS/"paired_missions.csv")
    survey_pairs = read_csv(ANALYSIS/"paired_survey.csv")
    events = read_csv(ANALYSIS/"event_effects.csv")
    recovery_rows = read_csv(ANALYSIS/"recovery.csv")
    sensitivity = read_csv(ANALYSIS/"interval_sensitivity.csv")
    gains = read_csv(ANALYSIS/"replacement_gains.csv")
    points = read_csv(ANALYSIS/"checkpoints.csv")
    evidence = read_csv(ANALYSIS/"handoffs.csv")
    immediate = read_csv(ANALYSIS/"primary_pairs.csv")
    effect = float(primary["map50_95_pp"])
    if float(primary["map50_95_pp_lo"]) > 0:
        inference = "The event-bootstrap interval is entirely positive in this study."
    elif float(primary["map50_95_pp_hi"]) < 0:
        inference = "The event-bootstrap interval is entirely negative in this study."
    else:
        inference = "The event-bootstrap interval includes zero."
    alpha = protocol["primary_tolerance_pp"]
    cold = choose(recovered, policy="P1", tolerance_pp=alpha)
    cold_primary = [r for r in recovery_rows if r["scenario"] == "main" and r["policy"] == "P1" and float(r["tolerance_pp"]) == alpha]
    cold_immediate = sum(r["recovery_images"] == "0" for r in cold_primary)
    cold_censored = sum(r["recovered"] == "False" for r in cold_primary)
    late = choose(gains, scenario="main", offset=16, policy="P3", comparator="P1")
    p3_mission = choose(pairs, scenario="main", uavs=5, policy="P3", comparator="P1")
    p3_survey = choose(survey_pairs, scenario="main", uavs=5, policy="P3", comparator="P1")
    p4_mission = choose(pairs, scenario="main", uavs=5, policy="P3", comparator="P4")
    p4_survey = choose(survey_pairs, scenario="main", uavs=5, policy="P3", comparator="P4")
    p2_mission = choose(pairs, scenario="main", uavs=5, policy="P2", comparator="P1")
    p2_survey = choose(survey_pairs, scenario="main", uavs=5, policy="P2", comparator="P1")
    p2_immediate = choose(gains, scenario="main", offset=0, policy="P2", comparator="P1")
    replay_arrays = sum(run["prediction_arrays"] for run in replay["runs"])
    replay_rows = sum(run["scoring_rows"] for run in replay["runs"])
    florence = load(HERE/"reproduction/knowledge_transfer/summary.json")["mean_pp"]
    history = mean(float(row["map50_95_pp"]) for row in read_csv(HERE/"reproduction/replacement/differences.csv")
                   if row["window"] == "pooled" and row["comparison"] == "kaho_minus_conventional")
    threshold = protocol["neutral_tolerance_pp"]
    counts = Counter("beneficial" if float(row["map50_95_pp"]) > threshold else
                     "harmful" if float(row["map50_95_pp"]) < -threshold else "neutral" for row in immediate)

    result = [f"""# HAWK multi-UAV knowledge continuity results

P3 preserved the outgoing detector's inference exactly at every tested checkpoint transfer. In the five-UAV primary runs, P3 minus cold-start P1 immediately after replacement was **{estimate(primary, 'map50_95_pp')} AP50:95 points** and **{estimate(primary, 'map50_pp')} AP50 points** (95% event-bootstrap intervals). {inference} At 16 tiles into the replacement segment the paired AP50:95 difference was {estimate(late, 'map50_95_pp')} points. P3 received the same scheduled adaptation opportunities as P1.

Eight events and three orders produced {summary['scenario_runs']} full policy trajectories. The 1-, 2-, and 3-UAV primary configurations are prespecified prefixes of the five-UAV trajectories. The {len(immediate)} primary matched differences comprised {counts['beneficial']} beneficial, {counts['neutral']} neutral, and {counts['harmful']} harmful outcomes at ±{threshold:.2f} AP50:95 points. The equal-event proportions were {100*outcome['beneficial']:.1f}%, {100*outcome['neutral']:.1f}%, and {100*outcome['harmful']:.1f}% respectively. See [primary pairs](analysis/primary_pairs.csv), [outcomes by event and policy](analysis/outcomes_by_event.csv), and [panel sizes](analysis/summary.json).

## Historical reproduction and transfer fidelity

The Florence replay reproduced all {replay_arrays:,} archived prediction arrays and {replay_rows} score rows. The historical fixed-panel switch improved AP50:95 by {florence['map50_95_switch_pp']:+.3f} points and the historical pooled replacement stream improved by {history:+.3f} points. The expanded study verified {timing['count']} transfers across P2 and P3. All {timing['prediction_tiles']:,} matched evaluation tile pairs and {timing['detections']:,} detections agreed exactly in coordinates, confidence and class. Every verified receiver had the matching adapter digest. Immediate outgoing-to-incoming AP50 and AP50:95 changes were zero for both transfer policies. P3 reinitialized its optimizer, alignment means and running loss statistic at each handoff. See [historical replay verification](reproduction/verification.json) and [handoff records](analysis/handoffs.csv).

Payloads occupied {timing['bytes_min']:,}–{timing['bytes_max']:,} bytes. Median serialization was {timing['serialize_ms']['median']:.3f} ms. Median decode plus strict restore was {timing['load_ms']['median']:.3f} ms. Receiver construction was measured separately and had a median of {timing['receiver_init_ms']['median']:.3f} ms. These are synchronized host measurements. {timing_context} See [timing ranges](analysis/summary.json).

## Five-UAV primary configuration

AP columns are percentages. Updates and adaptation time are means per complete policy trajectory. Survey AP uses pooled predictions made before the corresponding update.

| Policy | Average panel AP50 | Average panel AP50:95 | Survey AP50 | Survey AP50:95 | Updates | Adaptation ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"""]
    latex_rows = []
    for policy in LABELS:
        m = choose(mission, scenario="main", uavs=5, policy=policy)
        s = choose(survey, scenario="main", uavs=5, policy=policy)
        result.append(f"| {policy} {LABELS[policy]} | {pct(m['average_map50'])} | {pct(m['average_map50_95'])} | "
                      f"{pct(s['map50'])} | {pct(s['map50_95'])} | {float(m['updates']):.2f} | {float(m['adapt_ms']):.1f} |")
        latex_rows.append(f"{policy} & {pct(m['average_map50_95'])} & {pct(s['map50_95'])} & {float(m['updates']):.2f} " + r"\\")
    result.extend([f"""
P3 minus P1 was {estimate(p3_mission, 'average_map50_95_pp')} points for mission-average panel AP50:95 and {estimate(p3_survey, 'map50_95_pp')} for pooled survey AP50:95. P3 minus uninterrupted P4 was {estimate(p4_mission, 'average_map50_95_pp')} and {estimate(p4_survey, 'map50_95_pp')} points on those endpoints. P2 used no further adaptation after the first transfer. Its paired effects against P1 were {estimate(p2_immediate, 'map50_95_pp')} points immediately after replacement, {estimate(p2_mission, 'average_map50_95_pp')} for mission-average panel AP50:95, and {estimate(p2_survey, 'map50_95_pp')} for pooled survey AP50:95. See [paired mission averages](analysis/paired_missions.csv) and [paired survey results](analysis/paired_survey.csv).

### Final fixed-panel operating point

Mean per-case metrics at the end of the fifth UAV's segment. FP and FN counts retain the inherited 0.25 score threshold and IoU 0.50. The panel group and building counts vary across events.

| Policy | Precision (%) | Recall (%) | FP | FN |
| --- | ---: | ---: | ---: | ---: |"""])
    for policy in LABELS:
        final = [r for r in points if r["scenario"] == "main" and r["segment"] == "5" and r["phase"] == "end" and r["policy"] == policy]
        values = [mean(float(r[key]) for r in final) for key in ("precision", "recall", "fp", "fn")]
        result.append(f"| {policy} | {100*values[0]:.2f} | {100*values[1]:.2f} | {values[2]:.2f} | {values[3]:.2f} |")

    result.append("""
## Event-level primary contrast

Event estimates average each event's orders and handoffs. Event intervals are geographic-group jackknife intervals. The aggregate interval resamples events.

| Event | P3 minus P1 AP50:95 (pp) | 95% interval (pp) |
| --- | ---: | ---: |""")
    for row in events:
        name = row["event"] if row["unit"] == "disaster_event" else row["event"].replace("-", " ").title()
        result.append(f"| {name} | {float(row['estimate']):+.3f} | [{float(row['lo']):+.3f}, {float(row['hi']):+.3f}] |")

    result.append(f"""
## Recovery and replacement interval

At the {alpha:.2f}-point recovery tolerance, P1 met the criterion immediately in {cold_immediate} of {len(cold_primary)} cases, with {cold_censored} unrecovered at the 16-tile boundary. Both transfer policies met the criterion immediately in every case by exact inference restoration. P3 and P1 performed the same number of updates in the five-UAV primary configuration. P2 tests performance when post-handoff updates are omitted. See [recovery by case](analysis/recovery.csv).

| Tolerance (AP50:95 pp) | Cold-start handoffs | Recovered at 0 tiles | Recovered later | Unrecovered by 16 tiles |
| ---: | ---: | ---: | ---: | ---: |""")
    for delta in protocol["recovery_tolerance_pp"]:
        rows = [r for r in recovery_rows if r["scenario"] == "main" and r["policy"] == "P1" and float(r["tolerance_pp"]) == delta]
        zero = sum(r["recovery_images"] == "0" for r in rows)
        later = sum(r["recovered"] == "True" for r in rows)-zero
        result.append(f"| {delta:.2f} | {len(rows)} | {zero} | {later} | {len(rows)-zero-later} |")
    result.append("""
The sensitivity comparison uses the first two replacements of each schedule.

| Tiles per UAV | P3 minus P1 immediate AP50 (pp, 95% CI) | P3 minus P1 immediate AP50:95 (pp, 95% CI) |
| ---: | ---: | ---: |""")
    for scenario in ("short", "main", "long"):
        row = choose(sensitivity, scenario=scenario, policy="P3", comparator="P1")
        result.append(f"| {protocol['scenarios'][scenario]['interval']} | {estimate(row, 'map50_pp')} | {estimate(row, 'map50_95_pp')} |")

    result.append("""
## Figures and scope

1. [AP50 across replacements](figures/fig01_ap50_trajectory.pdf)
2. [AP50:95 across replacements](figures/fig02_ap5095_trajectory.pdf)
3. [Immediate AP50:95 change](figures/fig03_immediate_handoff_change.pdf)
4. [Paired gain by post-replacement offset](figures/fig04_gain_by_recovery_offset.pdf)
5. [Time to first observed recovery and unrecovered cases](figures/fig05_recovery_and_censoring.pdf)
6. [Event-wise paired effects](figures/fig06_eventwise_primary_effect.pdf)
7. [Mission-average AP by scheduled replacement count](figures/fig07_mission_average.pdf)

The inference findings concern known xBD events and one source detector. The 16-tile interval was dictated by geographic availability. The longest tested interval was 24 tiles. Detector-level timing covers local computation and serialization. The event sample and panels are limited, and order repeats reuse the same parents. See [protocol](PROTOCOL.md), [methodology](METHODOLOGY.md), [statistical analysis](STATISTICAL_ANALYSIS.md), and [verification](VERIFICATION.md).""")
    text("RESULTS.md", "\n".join(result))

    latex_timing = " The wall times reflect shared-device execution during part of the study." if overlap else ""
    text("IEEE_RESULTS.tex", rf"""
\subsection{{Measured Effects of Detector Handoff}}
The Florence reproduction matched {replay_arrays:,} prediction arrays and {replay_rows} archived scoring rows. Across the expanded study, all {timing['count']} transfers reproduced the predecessor's adapter hash and all {timing['prediction_tiles']:,} matched tile predictions. Payload sizes were {timing['bytes_min']:,}--{timing['bytes_max']:,} bytes. Median serialization and decode-plus-restore times were {timing['serialize_ms']['median']:.3f} and {timing['load_ms']['median']:.3f} ms, respectively.{latex_timing}

Across the eight events, three orders and four replacements, the immediate P3--P1 AP$_{{50:95}}$ difference was {effect:+.3f} percentage points (95\% event-bootstrap CI [{primary['map50_95_pp_lo']:+.3f}, {primary['map50_95_pp_hi']:+.3f}]). The corresponding AP$_{{50}}$ result was {primary['map50_pp']:+.3f} points (95\% CI [{primary['map50_pp_lo']:+.3f}, {primary['map50_pp_hi']:+.3f}]). The paired mission-average AP$_{{50:95}}$ difference was {float(p3_mission['average_map50_95_pp']):+.3f} points against P1. The paired prequential difference was {float(p3_survey['map50_95_pp']):+.3f} points against P1 and {float(p4_survey['map50_95_pp']):+.3f} points against P4. At the 0.10-point recovery tolerance, {cold_immediate} of {len(cold_primary)} cold-start replacements met the recovery criterion immediately and {cold_censored} remained unrecovered by 16 tiles. Both transfer policies met this criterion upon replacement. The results concern fixed xBD satellite grids under the frozen replacement schedule.

\begin{{table}}[t]
\centering
\caption{{Performance and number of accepted updates in the five-UAV configuration. AP values are percentages.}}
\label{{tab:hawk_continuity}}
\begin{{tabular}}{{lrrr}}
\hline
Policy & Panel AP$_{{50:95}}$ & Survey AP$_{{50:95}}$ & Updates \\
\hline
{chr(10).join(latex_rows)}
\hline
\end{{tabular}}
\end{{table}}
""")
    physical = sum(r["independent"] == "True" for r in evidence)
    frozen_files = len(protocol["pins"])
    text("VERIFICATION.md", f"""
# Verification

| Requirement | Evidence |
| --- | --- |
| Reproduce the original single handoff | {replay_arrays:,} prediction arrays and {replay_rows} recorded metric rows matched exactly across historical Stages 7 and 8. The replay checked the archived table and prediction hashes before and after its execution. [Replay ledger](reproduction/verification.json) |
| Identical source and matched streams | {summary['scenario_runs']} completed full policy runs passed the source adapter and base digest checks, frozen order and prefix checks, and first-segment adaptation comparisons. The independent scoring stage rechecked matched prediction order, opportunity budgets, and stationarity of P0 and P2. [Frozen orders](frozen/orders.csv) · [Run parameters](raw/environment.json) |
| Receiver independence and cold reset | {physical} physical replacements checked disjoint model parameter and buffer storage while both models were live. P1 reset its adapter hash, optimizer and means. P4 retained its instance. Each retired model was discarded. [Handoff records](analysis/handoffs.csv) |
| Strict predecessor restore | {timing['count']} transfer payloads were decoded from disk. The checkpoint seed, cumulative step, contributor window, serialized bytes, and adapter hash were verified. The receiver repeated panel inference on an independent model. All {timing['prediction_tiles']:,} tile comparisons matched. [Handoff records](analysis/handoffs.csv) |
| Geographic isolation and label separation | Connected overlap groups were recomputed from the existing footprint manifest. The freeze checked union-footprint intersections and full-image and tile digests across selected roles and source. The detector runner only loaded RGB files. A separate process converted and checked the held-out panel and survey annotations. [Frozen image manifest](frozen/images.json) · [Offline truth conversion](prepare_truth.py) |
| Independently reproduce AP | The archived independent AP100 evaluator rescored all {summary['panel_states']:,} unique panel states and {summary['survey_rows']:,} pooled survey rows from their stored arrays. AP, precision and recall agreed within {rescored['absolute_tolerance']:.0e}, and counts agreed exactly. The legacy tile-match AP reducer also cross-checked primary contrast states and supplied the geographic jackknife. [Rescore verification](scored/rescore_verification.json) |
| Preserve existing inputs and results | The study wrote all experiment output under its own directory. The report rechecked all {frozen_files} frozen input and dependency fingerprints and all archived single-handoff files included in the replay. [Frozen checks](frozen/protocol.json) · [Replay fingerprints](reproduction/verification.json) |

The digests verify content and transfer integrity in this experiment. Exact prediction reproduction applies to the recorded execution environment. Geographic checks are bounded by the supplied xBD coordinates and exact RGB comparisons.
""")
    text("CLAIM_EVIDENCE_MATRIX.md", f"""
# Claim and evidence matrix

| Claim | Evidence | Scope |
| --- | --- | --- |
| HAWK preserves the outgoing detector's inference state across repeated independent receivers. | {timing['count']} transfers matched adapter digests and all matched predictions, with zero immediate AP change. [Handoffs](analysis/handoffs.csv) | P2 and P3, pinned source, same-grid xBD. The operational checkpoint excludes optimizer and alignment history. |
| P3 changes immediate AP relative to a conventional replacement by {effect:+.3f} AP50:95 points on average. | 95% paired event interval [{primary['map50_95_pp_lo']:+.3f}, {primary['map50_95_pp_hi']:+.3f}]. {inference} [Event results](analysis/event_effects.csv) | Eight events, three reused orders, four handoffs, and the 16-tile primary interval. |
| Transfer avoids measured recovery delay relative to the outgoing score. | Transfer cases recovered at zero tiles. P1 was unrecovered in {100*cold['unrecovered_fraction']:.1f}% by 16 tiles under the ±{alpha:.2f}-point tolerance. [Recovery cases](analysis/recovery.csv) | Recovery uses each policy's outgoing score. Actual P3 and P1 optimizer effort remains separately measured. |
| Extending P3 compared with cold-start TTA changes mission and survey AP. | Mission AP50:95 {estimate(p3_mission, 'average_map50_95_pp')}. Survey AP50:95 {estimate(p3_survey, 'map50_95_pp')}. [Mission pairs](analysis/paired_missions.csv) · [Survey pairs](analysis/paired_survey.csv) | Five-UAV primary configuration. Secondary paired summaries. |
| P3 and uninterrupted TTA produce measured differences. | P3 minus P4 mission AP50:95 {estimate(p4_mission, 'average_map50_95_pp')} and survey AP50:95 {estimate(p4_survey, 'map50_95_pp')}. [Mission pairs](analysis/paired_missions.csv) · [Survey pairs](analysis/paired_survey.csv) | P4 preserves optimizer and running statistics. This study draws no equivalence conclusion. |
| The findings bear on same-grid checkpoint continuity. | Independent receiver experiments and geographically disjoint panels under a fixed replacement schedule. [Protocol](PROTOCOL.md) | No cross-grid donor-quality inference, flight measurement, or evidence on an unseen xBD event population. |
""")
    write_json(HERE / "verification.json", dict(replay_arrays=replay_arrays, replay_scoring_rows=replay_rows,
               event_rescore_hashes=rescored["files"], protocol_sha256=sha_file(HERE/"frozen/protocol.json"),
               raw_environment_sha256=sha_file(HERE/"raw/environment.json"), figure_artifacts=figures,
               source_files={p.name: sha_file(p) for p in sorted(HERE.glob("*.py"))},
               physical_replacements=physical, verified_transfers=timing["count"]))
    text("STATUS.md", f"""
# Status

Complete. The historical replay matched {replay_arrays:,} prediction arrays, the eight-event frozen experiment produced {summary['scenario_runs']} policy trajectories, and the independent rescore matched every event. The figure directory contains 21 measured-data artifacts across seven figures. Verification and reproduction instructions are in [VERIFICATION.md](VERIFICATION.md) and [REPRODUCE.md](REPRODUCE.md).
""")


if __name__ == "__main__":
    main()
