# 06 Real night, haze and fog

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../docs/images/real-conditions-dark.png">
  <img src="../../docs/images/real-conditions-light.png" width="620" alt="Interval chart. Fog videos gain +1.18 points with an interval above zero. Haze (+0.06) and night (-0.29) show no gain.">
</picture>

**Question.** Does the adaptation also help in real conditions, without synthetic weather?

**Data.** Unmodified images: night (VisDrone, 582 images), haze (HazyDet, 200), fog videos (UAVDT, 546), and two sets of day images as a control.

**Result.** Only one of three tests confirmed a gain: fog videos, +1.18 points, interval [0.62, 1.96]. Haze (+0.06) and night (-0.29) did not.
So the gains with synthetic weather should not be expected for real weather in general.

**Supports.** Table IV (`tab:real`) and Fig. 6 (`fig:real_conditions`). Fig. 6 shows photos of three datasets and is not included here.

**Check the numbers** (CPU, seconds): `python experiments/rebuild_tables.py real more_text_numbers`

**Run it again** (GPU). Each folder is one test. All three use one detector that saw only daytime VisDrone photos. The folder `night` trains it, so start there:

```bash
cd experiments/06_real_conditions/night
python split.py && python source.py train && python source.py stats && python night.py run && python night.py report
cd ../fog_videos                  # the same for haze; first copy source.pth and source_stats.pt from the night results
python split.py && python fog.py run && python fog.py report
```

- Results: [`results/06_real_conditions`](../../results/06_real_conditions)
- Plans: [`docs/protocols/06_real_conditions`](../../docs/protocols/06_real_conditions)
