# 03 Recovery after a cold start

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/recovery-full-dark.png">
  <img src="../../docs/images/recovery-full-light.png" width="840" alt="Two line charts. A cold start begins 5.43 AP points below the outgoing UAV and needs about 1,000 images to reach it. With the handed-over knowledge there is no gap.">
</picture>

**Question.** How long does a replacement need without the knowledge of the outgoing UAV?

**Data.** COCO val2017 with mild motion blur, held-out images, three image orders.

**Result.** A cold start is 5.43 points behind at the start, 2.49 points after 256 images and 1.12 points after 512. A three times higher learning rate
is faster, but it loses 1.16 points on clean images.

**Supports.** Fig. 3 (`fig:recovery`).

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py text_numbers more_text_numbers` and `python figures/make_charts.py recovery_full`

**Run it again** (GPU). This study uses the code of [02](../02_knowledge_value):

```bash
python experiments/02_knowledge_value/transfer.py --condition motion_blur_1 --phase confirm
python experiments/02_knowledge_value/score_transfer.py
```

- Results: [`transfer_checkpoints.csv`](../../results/02_knowledge_value/analysis/transfer_checkpoints.csv) for (a) and part C of [`summary.json`](../../results/02_knowledge_value/held_out_run/summary.json) for (b)
