# 05 Real drone images with synthetic weather

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/drone-matrix-dark.png">
  <img src="../../docs/images/drone-matrix-light.png" width="700" alt="Heat map with seven kinds of knowledge and seven receiving conditions on drone images. Matching knowledge gains up to 10.8 points. The highest score is on the matching checkpoint in every row.">
</picture>

**Question.** Do the gains also appear on drone images, and does the score pick the matching knowledge?

**Data.** VisDrone2019-DET. Whole video sequences are kept apart, 1,610 held-out images, three image orders.

**Result.** The gain is confirmed in five of six conditions, from +1.21 (snow) to +10.83 points (low contrast). Brightness gains +0.53, below the limit of one point
that was set before the test. 25 of 36 mismatched pairs lower the accuracy. The score picked the matching checkpoint 21 of 21 times.

**Supports.** Table III (`tab:drone_gain`), Fig. 5 (`fig:drone_matrix`) and the detections in Fig. 1.

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py drone_gain text_numbers more_text_numbers`

**Run it again** (GPU), in this order:

```bash
cd experiments/05_drone_images
python prepare.py                 # splits, CPU only
python source.py train            # train the starting detector on clear images
python source.py stats
python study.py dev               # then: confirm, identify, ab, handoff
python hawk_score.py
python analyze.py
```

- Results: [`results/05_drone_images/main`](../../results/05_drone_images/main). An earlier study with a weaker starting detector is in `first_study`.
- Plan: [`docs/protocols/05_drone_images`](../../docs/protocols/05_drone_images/PREREGISTRATION.md)
- Photo example: [`photo_example`](../../results/05_drone_images/main/photo_example) counts the objects found in each of the 1,610 photos (all objects, found without, found with knowledge, boxes without, boxes with). [`photo_example.py`](photo_example.py) counts them again from the raw detections.

**A result that is not in the paper.** `cola.py` compares HAWK with our version of CoLA, which mixes all checkpoints. With a tuned temperature both are equal:
HAWK minus CoLA is +0.01 points, interval [-0.00, +0.01]. With the original temperature HAWK is 1.50 points better.
See [`COLA_RESULTS.md`](../../results/05_drone_images/main/COLA_RESULTS.md) and the [plan](../../docs/protocols/05_drone_images/COLA_PREREGISTRATION.md).
