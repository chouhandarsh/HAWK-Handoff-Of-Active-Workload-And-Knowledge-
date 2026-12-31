# HAWK multi-UAV knowledge continuity results

P3 preserved the outgoing detector's inference exactly at every tested checkpoint transfer. In the five-UAV primary runs, P3 minus cold-start P1 immediately after replacement was **+0.046 [-0.004, +0.098] AP50:95 points** and **+0.100 [-0.004, +0.236] AP50 points** (95% event-bootstrap intervals). The event-bootstrap interval includes zero. At 16 tiles into the replacement segment the paired AP50:95 difference was +0.036 [+0.001, +0.079] points. P3 received the same scheduled adaptation opportunities as P1.

Eight events and three orders produced 360 full policy trajectories. The 1-, 2-, and 3-UAV primary configurations are prespecified prefixes of the five-UAV trajectories. The 96 primary matched differences comprised 17 beneficial, 78 neutral, and 1 harmful outcomes at ±0.10 AP50:95 points. The equal-event proportions were 17.7%, 81.2%, and 1.0% respectively. See [primary pairs](analysis/primary_pairs.csv), [outcomes by event and policy](analysis/outcomes_by_event.csv), and [panel sizes](analysis/summary.json).

## Historical reproduction and transfer fidelity

The Florence replay reproduced all 1,542 archived prediction arrays and 66 score rows. The historical fixed-panel switch improved AP50:95 by +0.844 points and the historical pooled replacement stream improved by +0.182 points. The expanded study verified 384 transfers across P2 and P3. All 18,048 matched evaluation tile pairs and 1,393,357 detections agreed exactly in coordinates, confidence and class. Every verified receiver had the matching adapter digest. Immediate outgoing-to-incoming AP50 and AP50:95 changes were zero for both transfer policies. P3 reinitialized its optimizer, alignment means and running loss statistic at each handoff. See [historical replay verification](reproduction/verification.json) and [handoff records](analysis/handoffs.csv).

Payloads occupied 137,633–137,825 bytes. Median serialization was 5.782 ms. Median decode plus strict restore was 17.788 ms. Receiver construction was measured separately and had a median of 2136.336 ms. These are synchronized host measurements. Santa Rosa used a separate event process on the same GPU during part of the run. The timing measurements reflect the resulting shared-device workload. See [execution timing note](raw/overlap_timing.json). See [timing ranges](analysis/summary.json).

## Five-UAV primary configuration

AP columns are percentages. Updates and adaptation time are means per complete policy trajectory. Survey AP uses pooled predictions made before the corresponding update.

| Policy | Average panel AP50 | Average panel AP50:95 | Survey AP50 | Survey AP50:95 | Updates | Adaptation ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P0 Frozen source | 23.465 | 10.178 | 23.857 | 10.001 | 0.00 | 0.0 |
| P1 Cold-start TTA | 23.479 | 10.192 | 23.871 | 10.005 | 20.00 | 2324.8 |
| P2 Transfer then freeze | 23.484 | 10.193 | 23.864 | 10.006 | 4.00 | 430.4 |
| P3 Transfer and continue TTA | 23.559 | 10.221 | 23.974 | 10.043 | 20.00 | 2247.9 |
| P4 Uninterrupted TTA | 23.666 | 10.261 | 24.059 | 10.076 | 20.00 | 2289.5 |

P3 minus P1 was +0.029 [-0.006, +0.070] points for mission-average panel AP50:95 and +0.038 [-0.004, +0.083] for pooled survey AP50:95. P3 minus uninterrupted P4 was -0.040 [-0.100, +0.017] and -0.033 [-0.090, +0.020] points on those endpoints. P2 used no further adaptation after the first transfer. Its paired effects against P1 were +0.016 [-0.014, +0.045] points immediately after replacement, +0.001 [-0.016, +0.018] for mission-average panel AP50:95, and +0.001 [-0.013, +0.014] for pooled survey AP50:95. See [paired mission averages](analysis/paired_missions.csv) and [paired survey results](analysis/paired_survey.csv).

### Final fixed-panel operating point

Mean per-case metrics at the end of the fifth UAV's segment. FP and FN counts retain the inherited 0.25 score threshold and IoU 0.50. The panel group and building counts vary across events.

| Policy | Precision (%) | Recall (%) | FP | FN |
| --- | ---: | ---: | ---: | ---: |
| P0 | 58.02 | 18.30 | 218.38 | 1205.50 |
| P1 | 58.04 | 18.30 | 218.71 | 1205.75 |
| P2 | 58.02 | 18.31 | 218.88 | 1205.71 |
| P3 | 57.77 | 18.40 | 220.83 | 1204.58 |
| P4 | 57.93 | 18.94 | 224.00 | 1199.50 |

## Event-level primary contrast

Event estimates average each event's orders and handoffs. Event intervals are geographic-group jackknife intervals. The aggregate interval resamples events.

| Event | P3 minus P1 AP50:95 (pp) | 95% interval (pp) |
| --- | ---: | ---: |
| Hurricane Florence | +0.190 | [+0.037, +0.344] |
| Hurricane Harvey | +0.055 | [-0.040, +0.150] |
| Hurricane Matthew | +0.004 | [-0.005, +0.013] |
| Hurricane Michael | +0.114 | [+0.019, +0.209] |
| Mexico Earthquake | -0.021 | [-0.603, +0.561] |
| Midwest Flooding | -0.064 | [-0.217, +0.089] |
| Palu Tsunami | +0.049 | [-0.142, +0.241] |
| Santa Rosa Wildfire | +0.041 | [-0.074, +0.156] |
| Event-equal mean | +0.046 | [-0.004, +0.098] |

## Recovery and replacement interval

At the 0.10-point recovery tolerance, P1 met the criterion immediately in 92 of 96 cases, with 0 unrecovered at the 16-tile boundary. Both transfer policies met the criterion immediately in every case by exact inference restoration. P3 and P1 performed the same number of updates in the five-UAV primary configuration. P2 tests performance when post-handoff updates are omitted. See [recovery by case](analysis/recovery.csv).

| Tolerance (AP50:95 pp) | Cold-start handoffs | Recovered at 0 tiles | Recovered later | Unrecovered by 16 tiles |
| ---: | ---: | ---: | ---: | ---: |
| 0.05 | 96 | 64 | 27 | 5 |
| 0.10 | 96 | 92 | 4 | 0 |
| 0.25 | 96 | 96 | 0 | 0 |

The sensitivity comparison uses the first two replacements of each schedule.

| Tiles per UAV | P3 minus P1 immediate AP50 (pp, 95% CI) | P3 minus P1 immediate AP50:95 (pp, 95% CI) |
| ---: | ---: | ---: |
| 8 | +0.014 [-0.007, +0.036] | +0.017 [+0.002, +0.030] |
| 16 | +0.063 [-0.001, +0.145] | +0.031 [-0.008, +0.070] |
| 24 | +0.129 [+0.000, +0.289] | +0.056 [-0.006, +0.121] |

## Figures and scope

1. [AP50 across replacements](figures/fig01_ap50_trajectory.pdf)
2. [AP50:95 across replacements](figures/fig02_ap5095_trajectory.pdf)
3. [Immediate AP50:95 change](figures/fig03_immediate_handoff_change.pdf)
4. [Paired gain by post-replacement offset](figures/fig04_gain_by_recovery_offset.pdf)
5. [Time to first observed recovery and unrecovered cases](figures/fig05_recovery_and_censoring.pdf)
6. [Event-wise paired effects](figures/fig06_eventwise_primary_effect.pdf)
7. [Mission-average AP by scheduled replacement count](figures/fig07_mission_average.pdf)

The inference findings concern known xBD events and one source detector. The 16-tile interval was dictated by geographic availability. The longest tested interval was 24 tiles. Detector-level timing covers local computation and serialization. The event sample and panels are limited, and order repeats reuse the same parents. See [protocol](../../docs/protocols/01_exact_handoff/PROTOCOL.md), [methodology](METHODOLOGY.md), [statistical analysis](STATISTICAL_ANALYSIS.md), and [verification](VERIFICATION.md).
