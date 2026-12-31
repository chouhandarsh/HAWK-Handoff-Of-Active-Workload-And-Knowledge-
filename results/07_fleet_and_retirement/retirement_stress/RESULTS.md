# Independent retirement validation

Dynamic-KAHO matched Guarded Fixed-20 by construction. Its higher utilization than the 25% and 30% cutoffs came with substantially less tolerance of unexpected costs. No tested policy finished all the work on any of the 100 nominal missions.

## Nominal results

| Guarded policy | Work by deadline (%) | Survey (s) | Excess at retired landing (J) | Retirements | Dynamic minus policy (pp), paired 95% CI |
|---|---:|---:|---:|---:|---:|
| Fixed 20% | 93.9003 | 9,763.89 | 1,176.91 | 9.75 | 0.0000 [0, 0] |
| Fixed 25% | 93.5977 | 9,730.52 | 1,977.37 | 9.80 | 0.3027 [0.2511, 0.3595] |
| Fixed 30% | 90.7718 | 9,409.93 | 13,219.90 | 9.98 | 3.1285 [2.9476, 3.3141] |
| Dynamic | 93.9003 | 9,763.89 | 1,176.91 | 9.75 | reference |

Every nominal policy returned all sorties, had zero reserve violations, acknowledged all modeled retirement uploads and launched eight replacements per mission on average. These were six physical aircraft. Full completion was 0/100 per policy. The two positive paired workload contrasts had Holm-adjusted sign-test p < 0.001. Interpretation is limited to the tested workloads and settings.

## Robustness

| Return multiplier | Dynamic violating sorties / mission | Dynamic missions with a violation | Fixed-30 missions with a violation |
|---|---:|---:|---:|
| 1.00 | 0.00 | 0/100 | 0/100 |
| 1.05 | 4.21 | 99/100 | 1/100 |
| 1.10 | 6.12 | 100/100 | 2/100 |
| 1.15 | 7.70 | 100/100 | 4/100 |
| 1.20 | 8.53 | 100/100 | 13/100 |

All aircraft returned in this multiplier sweep. The shortfall concerns the required landing reserve. Five unexpected seconds of airborne delay caused a Dynamic violation in 99/100 missions, 30 s in 100/100. Both hidden capacity losses produced violations in 100/100. The 50% and 100% increases in radio power produced violations in 5/100 and 9/100 respectively. The deliberately severe 600 s unanticipated timeout depleted all six aircraft in every arm on every seed, yielding 2,400 failed returns across the entire campaign. Known disconnection instead skipped preservation, with 9.75 skipped uploads per Dynamic mission and no successful upload. These stress frequencies are conditional on the declared shocks. The controller lacks an uncertainty margin and relies on a small incidental surplus after the last feasible operation.

## Verification and assessment

- **Mathematical correctness supported under tested conditions.** Independent calculator and archived advance agreed in 12,000 randomized and 36 boundary probes. Largest absolute threshold difference 5.83e−11 J. No decision mismatches. Theoretical equivalence in BASELINE_FAIRNESS.md accounts for 1,300 matched Fixed-20/Dynamic event hashes after removal of decision labels.
- **Operational benefit partially supported.** Work improved relative to Fixed-25 and Fixed-30, with no improvement over Fixed-20 or in full completion. A nominal fixed threshold is only one component of the effective guarded policy.
- **Robustness unsupported.** The nominal guard failed to protect the required reserve under small unanticipated return costs. Fixed-30 retained a larger buffer with a workload penalty. No policy is established safe under general uncertainty.
- **Physical validation inconclusive.** No airframe or radio measurements were made.

Seven final tests passed. Twelve development comparisons matched unmodified Phase 1 traces. Independent reconstruction audited 29,395,028 held-out events in 5,200 policy cases, with 104 selected complete replay comparisons. See [reproduction](README.md), [scenario summary](summary.csv), [paired intervals](paired_comparisons.csv), [raw outcomes](raw_results.csv), [return outcomes](sortie_outcomes.csv) and [figures](figures/).
