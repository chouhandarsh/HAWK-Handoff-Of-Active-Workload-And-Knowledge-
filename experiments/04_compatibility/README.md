# 04 Compatibility and transfer

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/cross-environment-dark.png">
  <img src="../../docs/images/cross-environment-light.png" width="620" alt="Heat map with five kinds of knowledge and six receiving conditions. Matching knowledge gains 1.50 to 5.41 points. 13 of 25 mismatched pairs lower the accuracy.">
</picture>

**Question.** What happens with knowledge from another condition, and can a score find the right knowledge?

**Data.** COCO val2017 with synthetic weather, and xBD.

**Result.** 13 of 25 mismatched pairs lower the accuracy. The checkpoint with the highest score was the best one for all six receivers.
When the matching checkpoint is taken away, the score finds the best remaining one for only two of six, with a mean gain of 0.21 points (best possible: 1.10).
On xBD the score did not rank the donors: mean Spearman -0.155, interval [-0.322, 0.149].

**Supports.** Fig. 4 (`fig:cross_environment`) and the text of "Compatibility and Transfer Benefit".

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py text_numbers more_text_numbers`

**Run it again** (GPU): `cross_env_v2.py` measures all pairs from the checkpoints of [02](../02_knowledge_value), `analyze_cross_env.py` makes the tables.
The scripts of the xBD test are in [`../01_exact_handoff/xbd_study/scripts`](../01_exact_handoff/xbd_study/scripts) (`11_*.py` and `12_*.py`).

- Results: [`results/04_compatibility`](../../results/04_compatibility)
- The score itself: [`hawk/compatibility/similarity.py`](../../hawk/compatibility/similarity.py)
