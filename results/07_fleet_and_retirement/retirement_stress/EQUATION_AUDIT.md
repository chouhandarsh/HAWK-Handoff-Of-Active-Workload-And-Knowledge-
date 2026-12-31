# Retirement equations and implementation

Latest available source is main.tex in Downloads/KAHO.zip (member SHA-256 34dfe6ac4f1c3b13c49b0771679567342f561d6fd90ba23f16f4f5a4470655f6), lines 643–711. KAHO (18).pdf SHA-256 b314e260323a47562dd4d49c920d09c84a508ad93d359fb273b16d55a096463a. Phase 1 documents (17). The relevant expressions match.

| Item | Operational definition | Original location |
|---|---|---|
| 14 | Remaining E = launch pack energy minus sum of non-overlapping duration times power. Recharge on service only. | Phase 0 mission.py, servicing.py |
| 15–17 | Usable work energy max(0,E−threshold), duration divided by survey power. Predicted shortfall is diagnostic. | Phase 1 uses discrete next-operation checks rather than a workload trigger. |
| 18 | T = 8 bytes / bit rate, where bytes denotes the package size in bytes and 8 converts to bits. | preservation.transmission_s |
| 19 | Serialization time times 150 W plus 160 W times wire duration. Zero extra setup in the primary. | preservation.budget, versioned.payload_evidence |
| 20 | Euclidean return at 180 W and 10 m/s, preservation, and 54 kJ safety energy. | battery.return_cost, preservation.retirement_j |
| 20a | Stop if current E <= current requirement + 1e-8 J, or projected E minus next operation cost would fall below the next endpoint requirement minus 1e-8 J. Also retain the separate physical check. | integration.RetirementMission.advance |
| 21 | 100 times threshold / 270000, no clipping. | preservation.retirement_pct |

A fresh sortie must first afford a checkpoint, its upload and recovery. Otherwise the sortie has no preservation obligation and logs any skipped preservation on retirement. No obligation is incurred before the first observed version, for a matching cache version or after the terminal task. Deadline release and normal completion do not trigger the archived retirement-only upload. This is narrower than the general Case III preservation description. The separate test calls the actual advance method on operation-boundary fixtures. Decision callbacks are intercepted after selection. The reference uses independent arithmetic, no simulator import. The 12,000 valid physical energy states sample positions, dwell or scan, link rate, serialization, payload, admission, checkpoint status and fixed cutoff. A deliberately unaffordable upload after admission exercises a changed link. Additional probes isolate equality and ±0.001 J offsets, maximum distance with a rated pack, zero range, caching and affordability. These are boundary states, not a draw from the distribution of flown decisions.
