# 01 Exact handoff on disaster images

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/continuity-dark.png">
  <img src="../../docs/images/continuity-light.png" width="620" alt="Interval chart. AP with HAWK minus AP after a cold start for eight disaster events. The mean is +0.046 points, with an interval from -0.004 to 0.098.">
</picture>

**Question.** Does a replacement UAV predict exactly what the outgoing UAV predicted, and what is that worth on satellite images?

**Data.** xBD, eight disaster events. Detector: YOLOv8s with small adapters.

**Result.** All 384 transfers were exact: 18,048 image tiles and 1,393,357 detections were the same. The package has 137.83 KB, 99.69% less than the full state.
The gain in accuracy right after the replacement is small: +0.046 AP, interval [-0.004, 0.098]. On xBD the adaptation itself gains less than one point.

**Supports.** Fig. 2 (`fig:continuity`) and the text of "Exact Handoff on Disaster Imagery".

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py text_numbers more_text_numbers`

**Run it again** (GPU, xBD needed), in this order:
`freeze.py`, `prepare_truth.py`, `run.py`, `score.py`, `analyze.py`, `figures.py`

- Results: [`results/01_exact_handoff`](../../results/01_exact_handoff) and [`results/knowledge_transfer`](../../results/knowledge_transfer) (first study, three seeds)
- Plan: [`docs/protocols/01_exact_handoff`](../../docs/protocols/01_exact_handoff/PROTOCOL.md)
- [`xbd_study`](xbd_study) holds the first study: training of the detector, adaptation, compatibility and the transfer test.
