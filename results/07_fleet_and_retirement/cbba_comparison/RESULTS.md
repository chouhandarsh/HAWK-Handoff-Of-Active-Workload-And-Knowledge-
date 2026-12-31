# Short-deadline fleet comparison

800 independent matched maps per fleet and policy. The adjusted one-sided alpha is 0.05/105 across seven policies and 15 sizes. The experiment uses nominal energy and modeled checkpoint transfers.

| Policy | Smallest certified physical fleet |
|---|---:|
| A | 14 |
| Max | 13 |
| E | 13 |
| F | 13 |
| G | 12 |
| greedy | 12 |
| CBBA | 12 |

See summary.csv for all success counts and both multiplicity bounds. See paired_comparisons.csv for 10,000-resample intervals. Each new event record was independently reconciled. The adapted auction uses one unfinished suffix per action, with perfect shared state and no simulated communication or computation delays. This is distinct from the recovered cell-based Phase 2C benchmark.

At 12 physical aircraft all three joint policies completed 792 of 800 missions. Their common simultaneous one-sided lower bound was 97.24%. At 11 aircraft adapted CBBA completed 421 and joint KAHO and joint greedy each completed 415. Those sizes did not meet the reliability target. No nominal reserve violations were recorded. At 12, CBBA minus KAHO was +0.000090 percentage points of work, with a paired 95% bootstrap interval of [0, 0.000271]. The corresponding full-completion difference was zero in these paired missions. These ties do not establish equivalence in other settings.

The recovered auction can construct multi-item routes in its original benchmark. This Phase 7 adaptation offers at most one suffix per aircraft at each review. Consequently it does not test the benefit of multi-task bundle construction or an asynchronous, lossy network. The adjusted family includes the five prior policies and both new policies. These observations do not establish a globally minimal fleet or physical-flight performance.

The 24,000 new event records were reconstructed by the independent Phase 7 audit. Ninety new runs replayed exactly after serialization. All four original auction tests and two integration tests passed. `verification.json` records 105 independently checked binomial certification decisions and the raw CSV digest. The plotted vertical segments show the adjusted one-sided lower bounds, and `summary.csv` supplies the plotted observations. The captured benchmark's 80 earlier runs and its original freeze remain in `recovered/kaho_final_benchmark`.
