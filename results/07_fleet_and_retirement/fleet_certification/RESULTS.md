# Physical fleet validation

The development search ran 64,800 cases. Independent confirmation used 5,100 maps, 382,500 cases and 64,932,530 logged events. All 1,200 selected replays matched. No nominal landing reserve violations were observed. Each budget includes the full physical inventory, even if some standby aircraft never flew.

## Smallest verified fleets at 95% reliability

| Setting | Static A | Max | Sequential E | Field-only F | Joint G | G successes at qualifying size |
|---|---:|---:|---:|---:|---:|---:|
| Default | 10 | 9 | 9 | 9 | 10 | 798/800 |
| Low | 6 | 6 | 6 | 6 | 6 | 789/800 |
| High | unresolved | 13 | 13 | 13 | 12 | 799/800 |
| Short | 14 | 13 | 13 | 13 | 12 | 792/800 |
| Long | 8 | 7 | 7 | 7 | 7 | 796/800 |

The default G split achieved 775/800 at nine aircraft, with a simultaneous lower bound of 94.39%. Ten achieved 98.54% on the lower bound. Each field alternative achieved 787/800 at nine, with a 96.39% lower bound. Static had 415/800 at nine and 800/800 at ten. G therefore saved 0% against static and −11.11% against each field alternative. The default counts at 90% were 10, 9, 9, 9 and 9 in table order. At 99% they were 10, 10, 10, 10 and 11.

In sensitivity analyses G saved 7.69% versus the three field alternatives at high workload and with short deadlines. Static missed certification through 16 at high workload. Its reduction is undefined there. Short and long deadlines gave reductions of 14.29% and 12.50% against static. All policies tied at low workload. The remaining 11 settings have insufficient precision to certify 95% after multiplicity adjustment.

## Interpretation

The fitted split is a budget before joint assistance. On the first default confirmation map G selected three initial aircraft with seven available in reserve. Three immediate additional launches brought the actual opening total to six. See opening_sample.csv. The selected G active counts of two on high workload and three on short deadlines were below the grid count. Consequently the opening Nash step was ineligible in both settings. These gains cannot be attributed to bargaining. The game can launch additional aircraft on distinct local suffixes while unstarted grids wait.

This is a bounded comparison of policies using development-selected splits. It does not prove global minimality. Detection non-inferiority is unresolved, and a simulated landing reserve check cannot guarantee safe operation. See certificates.csv for every smaller budget, fleet.csv for comparisons and development_search.csv for alternatives.
