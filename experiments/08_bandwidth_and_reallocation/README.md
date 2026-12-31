# 08 Slow links and help between UAVs

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/bandwidth-dark.png">
  <img src="../../docs/images/bandwidth-light.png" width="620" alt="Line chart. At 0.5 Mbps HAWK finishes 94.03% of the work. Sending the full model leaves 40.03%.">
</picture>

**Questions.** Does the handoff work on a slow link? Who should help a grid that is late?

**Data.** Simulation only.

**Result.** At 0.5 Mbps, HAWK finishes 94.03% of the work and the full model 40.03%. No transfer at all gives 94.16%, because this test counts finished work and not the quality of the detections.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/reallocation-dark.png">
  <img src="../../docs/images/reallocation-light.png" width="620" alt="Dot chart for ten scenarios. HAWK finishes up to 8.45 points more work than static allocation. In eight of ten scenarios it is equal to or better than HAWK-R.">
</picture>

HAWK sends only UAVs that are already in the field, HAWK-R also sends reserves. HAWK is equal or better in 8 of 10 scenarios.

**Supports.** Fig. 9 (`fig:bandwidth`) and Fig. 10 (`fig:reallocation`).

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py text_numbers`

**Run it again** (CPU). Bandwidth: [`kaho_retirement_v1`](../../hawk/simulator/kaho_retirement_v1/README.md). Reallocation: [`kaho_joint_game_v1`](../../hawk/simulator/kaho_joint_game_v1/README.md). Their stored results are in the folder `results` next to the code.
