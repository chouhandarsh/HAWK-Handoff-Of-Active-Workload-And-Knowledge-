# 02 When is the acquired knowledge valuable?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/knowledge-value-dark.png">
  <img src="../../docs/images/knowledge-value-light.png" width="620" alt="Bar chart. Gain in AP after 1,000 images on held-out images: mild motion blur +5.43, strong motion blur +3.56, strong frost +2.98, mild snow +2.09, strong brightness +1.50.">
</picture>

**Question.** How many points does a detector gain when it adapts to a new condition?

**Data.** COCO val2017 with synthetic weather. Detector: Faster R-CNN R50 with adapters (code of Yoo et al.).

**Result.** On held-out images the gain is 1.50 to 5.43 points. On clean images the change stays between -0.18 and +0.11. During development some conditions
gained almost nothing (clean images, light fog). Table I shows all of them.

**Supports.** Table I (`tab:knowledge_value`) and Table II (`tab:heldout_value`).

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py knowledge_value heldout_value`

**Run it again** (GPU, about 7 minutes for each condition and order):

```bash
python experiments/02_knowledge_value/freeze.py
python experiments/02_knowledge_value/maturity.py --phase dev --condition motion_blur_1 --seed 1729
python experiments/02_knowledge_value/maturity.py --phase confirm --condition motion_blur_1 --seed 1729
python experiments/02_knowledge_value/score.py
```

- Results: [`results/02_knowledge_value`](../../results/02_knowledge_value). The folder `held_out_run` comes from a second GPU.
- Plan: [`docs/protocols/02_knowledge_value`](../../docs/protocols/02_knowledge_value/PROTOCOL.md)
