# Reserve requirements and continuity

**The manuscript produced conservative counts in this simulator.** The G8 predictions at 95% were 15 standby aircraft in the default and 14 under strong heterogeneity. The smallest count with a simultaneous 95% lower bound of at least 0.95 on whole-mission freedom from aircraft shortages was eight and six, respectively. These are different estimands. The manuscript explicitly targets pointwise occupancy. Its formula supplies neither a mission guarantee nor a route feasibility test.

## Held-out results

Each primary setting used four initially active aircraft and 800 matched maps per tested reserve count. Immediate service is the fraction of individual requests immediately assigned an airframe. A blocked deadline or range check is retained in that denominator but does not count as lack of inventory.

| Setting | Reserves | Immediate / requests | No aircraft shortage | All work by D |
|---|---:|---:|---:|---:|
| Default | 2 | 1,600 / 7,771 | 0 / 800 | 0 / 800 |
| Default | 6 | 7,970 / 9,032 | 112 / 800 | 800 / 800 |
| Default | 7 | 8,658 / 9,032 | 426 / 800 | 800 / 800 |
| Default | 8 | 9,032 / 9,032 | 800 / 800 | 800 / 800 |
| Strong heterogeneity | 2 | 1,600 / 7,190 | 0 / 800 | 0 / 800 |
| Strong heterogeneity | 5 | 7,142 / 8,647 | 0 / 800 | 8 / 800 |
| Strong heterogeneity | 6 | 8,627 / 8,789 | 800 / 800 | 21 / 800 |
| Strong heterogeneity | 14 | 8,627 / 8,789 | 800 / 800 | 21 / 800 |

Development selected eight and six for shortage-free service at 95%. Both achieved 800/800, lower bound 99.28% after adjustment across the sizes per setting. These counts also met the 90% and 99% criteria. Default completion alone first cleared 95% at six. No tested size cleared it under strong heterogeneity. Even with sufficient inventory the fixed local route assignments left difficult grids unfinished. At six in that setting 162 requests were blocked. More aircraft cannot overcome an expired route window under this dispatcher.

## Distribution and estimation

In the default 12-reserve arm, requests averaged 11.29 per mission with sample variance 0.639. Twelve equal clock bins had mean 0.941 and variance 2.168, lag-one correlation −0.326. The median gap was 38.30 s and 65.1% of within-mission gaps were under 60 s. No exact simultaneous requests occurred in this cell. The four initial aircraft shared a launch time. Their pairwise first-retirement correlations across the 800 maps ranged from −0.056 to 0.040. Temporal waves can arise from similar endurance and common launch clocks without strong paired stochastic dependence.

The predicted stationary mean occupancy was 9.634, versus actual time-average 5.583 and variance 14.876. Mean full occupancy duration was 4,651 s with SD 1,012 s. Ground service alone averaged 2,933 s including queues. Starting empty, nonstationary waves, finite swaps and including readiness beyond D in the input duration all affect calibration. At 95% the reference peak quantile was 12 for default and 10 for strong heterogeneity. A serviced initial aircraft can itself replace another aircraft. Peak count of occupied replacement sorties is therefore not a count of dedicated standby airframes.

Across 52 design cells G8 at 95% exceeded the 12-reserve arm's observed peak quantile in 50 cells and equaled it in two. MAE and signed bias were +7.52 aircraft and RMSE 11.54. The development peak-quantile alternative matched in 51/52, MAE 0.019. These peak comparisons can be supply-limited. Against the smallest *observed* shortage-free target count within 0–12, G8 overestimated in all 49 resolvable cells, MAE and signed bias +9.16, RMSE 12.37. Three cells remained unresolved. The empirical development selection had MAE 0.020 among the same 49. Only the two primary cells had enough evidence to certify the 95% simultaneous original search. See the separate precision supplement. None of these comparisons turns the Poisson approximation into a theorem about the mission.

There were 15 adjacent increases in shortage occurrence and one decline in work. For example, under limited servicing at seed 3216000, increasing standby count from four to five allowed more work but generated a sixth request, introducing a shortage. At seed 3214009 with the long deadline, work fell from 99.817% to 99.698% as the standby count increased from one to two. Scheduling and reuse change the demand process.

## Deferred handoff and integrity

Of 946,192 requests in 101,100 held-out policy cases, 45,177 remained unserved. All 181,692 delayed dispatches restored the simulated predecessor version, with 28,427 reusing the same physical identity. Eight dispatched replacements used own-model fallback. No duplicate task or reserve violation was found. These are event counts, not independent trials. No neural network ran in this phase.

With a single active aircraft and no spare, the deterministic control restored the saved version after return and service and completed at 105.2274 s. A ready spare completed at 60.2274 s. Verification failure and link loss each yielded zero restores and two failed or skipped uploads respectively. The short deadline left incomplete work uncredited. The simultaneous control completed on four sorties by three identities.

The original evaluation audited 18,826,201 events, regenerated 787 complete cases exactly and checked six aggregate fields independently. All nine automated tests passed. [Figures](figures/) include source tables. [Sizing](sizing.csv), [diagnostics](distribution.csv), [reversals](reversals.csv), [errors](errors.csv) and [reproduction](README.md) preserve unsuccessful as well as favorable results. See [assumptions](MODEL_ASSUMPTIONS.md) for the distinction between requests and unavailable inventory.
