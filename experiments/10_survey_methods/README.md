# 10 Comparison with DARP and CBBA

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/survey-dark.png">
  <img src="../../docs/images/survey-light.png" width="840" alt="Two line charts. Objects found by HAWK, DARP with handoff, DARP, CBBA and static allocation, for 4 to 14 UAVs, within 60 and 90 minutes.">
</picture>

**Question.** Does HAWK find more objects than published survey methods, and does the handoff also help them?

**Data.** 200 new maps, 4 to 14 UAVs. DARP and CBBA were tuned on other maps. Both get the same battery, exchange and replacement rules as HAWK.

**Result.** Within 60 minutes HAWK finds 28.45%, DARP 27.07% and CBBA 26.65%. DARP covers slightly more area (85.9% against 84.2%), so the difference comes from the knowledge.
With our handoff DARP rises to 28.16%. For some fleets DARP with handoff finds more than HAWK, for example with 9 UAVs: 1.2 points more within 60 minutes and 1.8 within 90.

**Supports.** Table VIII (`tab:survey`) and Fig. 12 (`fig:survey`).

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py survey`

**Run it again** (CPU). DARP needs one download first:

```bash
python hawk/baselines/get_darp.py
python -m pytest tests/test_seeded_missions.py      # two stored maps, all methods
python experiments/10_survey_methods/final.py       # full test, long; use a copy of the repository
```

- Methods: [`hawk/baselines`](../../hawk/baselines)
- Results: [`results/10_survey_methods`](../../results/10_survey_methods)
- Plan and hashes: [`docs/protocols/locked_mission_tests/survey_baselines`](../../docs/protocols/locked_mission_tests/survey_baselines)
