# Where every number of the paper comes from

`python experiments/rebuild_tables.py` rebuilds all tables from the files below and compares them with the paper.
The stored output is [`results/CHECK_AGAINST_PAPER.md`](results/CHECK_AGAINST_PAPER.md).

`RT` = [`experiments/rebuild_tables.py`](experiments/rebuild_tables.py), `MC` = [`figures/make_charts.py`](figures/make_charts.py), `SIM` = [`hawk/simulator`](hawk/simulator)

## Tables

| Paper | Stored result | Rebuild | Made by |
|---|---|---|---|
| Table I, `tab:knowledge_value` | [`trajectory_means.csv`](results/02_knowledge_value/analysis/trajectory_means.csv) | `RT knowledge_value` | [02](experiments/02_knowledge_value) |
| Table II, `tab:heldout_value` | [`held_out_run/summary.json`](results/02_knowledge_value/held_out_run/summary.json) (A); first row: `trajectory_means.csv` | `RT heldout_value` | [02](experiments/02_knowledge_value) |
| Table III, `tab:drone_gain` | [`main/raw`](results/05_drone_images/main/raw) (`*.score.json`), [`intervals.json`](results/05_drone_images/main/results/intervals.json) | `RT drone_gain` | [05](experiments/05_drone_images) |
| Table IV, `tab:real` | [`night`](results/06_real_conditions/night), [`haze`](results/06_real_conditions/haze), [`fog_videos`](results/06_real_conditions/fog_videos) | `RT real` | [06](experiments/06_real_conditions) |
| Table V, `tab:parameters` | [`default.yaml`](hawk/simulator/kaho_mission_v1/configs/default.yaml) | `RT parameters` | [07](experiments/07_fleet_and_retirement) |
| Table VI, `tab:fleet_requirement` | [`certificates.csv`](results/07_fleet_and_retirement/fleet_certification/certificates.csv) | `RT fleet_requirement` | [07](experiments/07_fleet_and_retirement) |
| Table VII, `tab:mission` | [`confirm_final.zst`](results/09_objects_found/confirm_final.zst) | `RT mission` | [09](experiments/09_objects_found) |
| Table VIII, `tab:survey` | [`rows_final.zst`](results/10_survey_methods/rows_final.zst) | `RT survey` | [10](experiments/10_survey_methods) |

## Figures

| Paper | Stored result | Draw |
|---|---|---|
| Fig. 1, `fig:architecture` | Drawing. Detections: [`photo_example`](results/05_drone_images/main/photo_example), photo `300014` = 60 objects, 22 and 37 found, counted by [`photo_example.py`](experiments/05_drone_images/photo_example.py). Scores: [`hawk_score.json`](results/05_drone_images/main/results/hawk_score.json) | [`hawk_fig1.pdf`](figures/hawk_fig1.pdf) |
| Fig. 2, `fig:continuity` | [`event_effects.csv`](results/01_exact_handoff/analysis/event_effects.csv) | `MC continuity` |
| Fig. 3, `fig:recovery` | [`transfer_checkpoints.csv`](results/02_knowledge_value/analysis/transfer_checkpoints.csv), [`summary.json`](results/02_knowledge_value/held_out_run/summary.json) (C) | `MC recovery_full` |
| Fig. 4, `fig:cross_environment` | [`matrix.json`](results/04_compatibility/cross_environment/held_out/matrix.json) | `MC cross_environment` |
| Fig. 5, `fig:drone_matrix` | `ab_*.json` and `hawk_score.json` in [`main/results`](results/05_drone_images/main/results) | `MC drone_matrix` |
| Fig. 6, `fig:real_conditions` | Photos of VisDrone, HazyDet and UAVDT, not included | |
| Fig. 7, `fig:fleet_reliability` | [`certificates.csv`](results/07_fleet_and_retirement/fleet_certification/certificates.csv) | `MC fleet_reliability` |
| Fig. 8, `fig:retirement` | [`paired_differences.csv`](hawk/simulator/kaho_retirement_v1/results/paired_differences.csv), `mean_retirement_excess_j` | `MC retirement` |
| Fig. 9, `fig:bandwidth` | [`summary.csv`](hawk/simulator/kaho_retirement_v1/results/summary.csv), `survey_completion_pct` | `MC bandwidth` |
| Fig. 10, `fig:reallocation` | [`summary.csv`](hawk/simulator/kaho_joint_game_v1/results/summary.csv), split `evaluation` | `MC reallocation` |
| Fig. 11, `fig:mission` | [`confirm_final.json`](results/09_objects_found/confirm_final.json), `by_fleet` | `MC mission` |
| Fig. 12, `fig:survey` | [`results_final.json`](results/10_survey_methods/results_final.json), `by_fleet` | `MC survey` |

## Main numbers in the text

`RT text_numbers more_text_numbers` checks these and others, together with the values that are printed in the figures.

| Number | Stored result |
|---|---|
| 384 transfers, 18,048 tiles, 1,393,357 detections; 5.8 and 17.8 ms | [`01_exact_handoff/analysis/summary.json`](results/01_exact_handoff/analysis/summary.json) |
| Package 137.83 KB, 99.69% smaller | [`knowledge_transfer/summary.json`](results/knowledge_transfer/summary.json) |
| Compatibility 0.870 and 0.295; Spearman -0.155 | [`xbd_similarity`](results/04_compatibility/xbd_similarity/summary.json), [`xbd_transfer_test`](results/04_compatibility/xbd_transfer_test/summary.json) |
| 13 of 25 pairs, 2.60, 0.61, 0.21, 1.10 | [`held_out_run/summary.json`](results/02_knowledge_value/held_out_run/summary.json) (B) |
| 25 of 36 pairs, -4.00, 21 of 21, 3.53, 0.17 | [`05_drone_images/main/results`](results/05_drone_images/main/results) |
| Estimate too small in 1,003 of 1,100 | [`fleet_estimate/sizing.csv`](results/07_fleet_and_retirement/fleet_estimate/sizing.csv) |
| 15 against 8 reserves; 21 of 800 | [`reserve_sizing`](results/07_fleet_and_retirement/reserve_sizing) |
| CBBA and greedy: 12 UAVs | [`cbba_comparison/summary.csv`](results/07_fleet_and_retirement/cbba_comparison/summary.csv) |
| Margin: 92 missions, 0, 0.66 points | [`margin_test`](results/07_fleet_and_retirement/margin_test) |
| 99 of 100; 1.1 kJ; wait of 600 s (Limitations) | [`summary.csv`, `sortie_outcomes.csv`](results/07_fleet_and_retirement/retirement_stress) |
| Final helper rule and replacements | [`helper_rule`](results/09_objects_found/helper_rule) |
| Real checkpoint size, 867,875 bytes: 1.16, 1.58, 1.86, 0.85 | [`real_size_check/RESULTS.txt`](results/09_objects_found/real_size_check/RESULTS.txt) |

## Known differences

These are open. The paper and the stored files were not changed.

| Paper | Stored | Explanation |
|---|---|---|
| Table II, mild blur, source 35.53 | 35.54 | The gains in this row were measured on one GPU (source 35.54). The printed source value is from the second GPU |
| 402 s for 1,000 images in the held-out run | 249, 477 and 604 s | 402 s is the mean of the development runs (402.35 s) |
| 500 updates | 984 updates in one of three orders (2718) | This run continued with one image per update. Its gain (+5.39) is close to the other two |
| Fig. 8, axis "Excess landing energy" | 0.80 and 11.99 kJ are the excess per **retired** sortie | The text of the paper says it correctly. Over all landings it is 0.68 and 7.55 kJ |

## Old names

KAHO is the earlier name of HAWK. Column names, keys and locked files still use the old names.

| In the files | Meaning |
|---|---|
| `KAHO`, `Dynamic-KAHO` | HAWK. In the retirement study: retirement by needed energy, with the small package |
| `Dynamic-FullModel`, `Dynamic-NoKT` | Sends the full model; sends no knowledge |
| `Fixed-20-KAHO`, `-25-`, `-30-` | Retirement at a fixed battery level |
| Fleet studies (`arm`): `A`, `Max`, `E`, `F`, `G` | Static, maximum remaining work, sequential, **HAWK**, HAWK-R |
| Reallocation study (`policy`): `A`, `C`, `G` | Static, **HAWK** (field UAVs only), HAWK-R. The letters differ from the fleet studies |
| `P0` | Replacement with the original detector, no adaptation |
| `P1` | Cold start: original detector, adapts again |
| `P2` | Gets the knowledge of the first UAV, does not adapt |
| `P3` | **HAWK**: gets the knowledge of the UAV before it and adapts further |
| `P4` | One UAV without any replacement (reference) |
| `HAWK new: field-only help + knowledge` | **HAWK** |
| `HAWK old: spares also help + knowledge` | HAWK-R |
| `Field-only help, start from zero` | HAWK without knowledge |
| `field_light` | Simulator name of the HAWK allocation |
| `fog_3`, `motion_blur_5`, ... | Condition and severity (1 to 5) |
| `published`, `screen` | Three image orders; one order |
| `short`, `default` | 60-minute and 90-minute deadline |
| `clean` | Unmodified images |
