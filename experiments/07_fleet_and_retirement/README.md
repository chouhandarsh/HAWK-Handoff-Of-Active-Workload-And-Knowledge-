# 07 Fleet size and battery-aware retirement

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/fleet-reliability-dark.png">
  <img src="../../docs/images/fleet-reliability-light.png" width="620" alt="Bar chart. With a 60-minute deadline, static allocation is certified with 14 UAVs, HAWK with 13 and HAWK-R with 12.">
</picture>

**Questions.** How many UAVs finish the mission in at least 95% of the cases? When should a UAV go home?

**Data.** Simulation only. 800 new maps for each fleet size.

**Result.** With a 60-minute deadline, static allocation needs 14 UAVs, HAWK 13 and HAWK-R 12. CBBA with reserves also needs 12.
The simple estimate of the fleet size was too small in 1,003 of 1,100 missions, so it must be checked by simulation.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/retirement-dark.png">
  <img src="../../docs/images/retirement-light.png" width="620" alt="Bar chart. A fixed limit of 25% brings 0.80 kJ of extra unused energy back, a limit of 30% brings 11.99 kJ.">
</picture>

A fixed limit of 25% or 30% brings unused energy back to base. A fixed 20% limit gives the same result as the dynamic rule.
Without a margin, a return flight that costs 5% more than planned breaks the energy reserve in 99 of 100 missions of the stress test, by at most 1.1 kJ. After an unexpected wait of 600 s during the upload, no UAV could return. The margin in the paper covers this error, for 0.66 points less work.

**Supports.** Table V (`tab:parameters`), Table VI (`tab:fleet_requirement`), Fig. 7 (`fig:fleet_reliability`), Fig. 8 (`fig:retirement`) and the Limitations.

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py parameters fleet_requirement text_numbers`

**Run it again** (CPU, long). The code is in [`hawk/simulator`](../../hawk/simulator), because its files are covered by hashes that were recorded before the tests:

| Study | Code | Result |
|---|---|---|
| Reserves | `kaho_remaining_validation_v1/phase3_reserve` | [`reserve_sizing`](../../results/07_fleet_and_retirement/reserve_sizing) |
| Fleet estimate | `kaho_remaining_validation_v1/phase4_active` | [`fleet_estimate`](../../results/07_fleet_and_retirement/fleet_estimate) |
| Certified fleets | `kaho_remaining_validation_v1/phase7_fleet_reduction` | [`fleet_certification`](../../results/07_fleet_and_retirement/fleet_certification) |
| CBBA and greedy | `kaho_final_external_validation_v1/fleet.py` | [`cbba_comparison`](../../results/07_fleet_and_retirement/cbba_comparison) |
| Retirement rules | `kaho_retirement_v1` | [`results`](../../hawk/simulator/kaho_retirement_v1/results) |
| Stress test | `kaho_retirement_validation_v2` | [`retirement_stress`](../../results/07_fleet_and_retirement/retirement_stress) |
| Margin | `hawk_mission_planner_v2` | [`margin_test`](../../results/07_fleet_and_retirement/margin_test) |

Plans: [`docs/protocols/07_fleet_and_retirement`](../../docs/protocols/07_fleet_and_retirement)
