# 09 Objects found during a mission

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/mission-dark.png">
  <img src="../../docs/images/mission-light.png" width="410" alt="Line chart. Objects found by fleet size within 60 minutes. HAWK is above HAWK without knowledge for all fleets from 4 to 13 UAVs.">
</picture>

**Question.** Does the handed-over knowledge change the result of a whole mission?

**Data.** Simulated missions with the detection quality measured in [05](../05_drone_images). 200 new maps, 4 to 14 UAVs, one grid each with fog, low contrast, frost and clear weather.

**Result.** Within 60 minutes HAWK finds 28.45% of the objects under adverse conditions, against 26.36% without knowledge: +2.10 points, interval [2.06, 2.13].
When all grids are clear there is no gain (-0.03). With 14 UAVs HAWK-R finds more than HAWK (32.1% and 31.2%).

**Supports.** Table VII (`tab:mission`), Fig. 11 (`fig:mission`) and the checks in the text.

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py mission`. It computes all means and intervals again from the rows of all missions.

**Run missions again** (CPU): `python -m pytest tests/test_seeded_missions.py` repeats four stored maps and compares every value.
The full test: `python experiments/09_objects_found/confirm.py final`. It takes long and writes into `results/09_objects_found`, so use a copy of the repository.

| Script | Purpose |
|---|---|
| `mission.py` | Counts the objects found in a simulated mission |
| `confirm.py` | Main test (Table VII) |
| `share.py`, `replacement.py` | Final helper rule: a helper takes the current checkpoint of the late grid |
| `size_check.py`, `size_check_report.py` | The same maps with the real checkpoint size (867,875 bytes) and the final helper rule |

- Results: [`results/09_objects_found`](../../results/09_objects_found)
- Plans and hashes: [`docs/protocols/locked_mission_tests`](../../docs/protocols/locked_mission_tests)
