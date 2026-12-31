# Tables rebuilt from the stored results

Made by `python experiments/rebuild_tables.py --save`. *Paper* is the printed value, *rebuilt* is computed from the files in this repository.

## Table: Knowledge gain across conditions, development data (tab:knowledge_value)

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Clean: Source | 47.43 | 47.43 | ok |
| Clean: G(512) | -0.48 | -0.48 | ok |
| Clean: G(1000) | -0.02 | -0.02 | ok |
| Clean: Clean change | -- | -- | ok |
| Fog 1: Source | 45.79 | 45.79 | ok |
| Fog 1: G(512) | -0.13 | -0.13 | ok |
| Fog 1: G(1000) | +0.34 | +0.34 | ok |
| Fog 1: Clean change | -0.37 | -0.37 | ok |
| Fog 5: Source | 41.94 | 41.94 | ok |
| Fog 5: G(512) | +0.17 | +0.17 | ok |
| Fog 5: G(1000) | +0.68 | +0.68 | ok |
| Fog 5: Clean change | -0.32 | -0.32 | ok |
| Fog (archived): Source | 40.33 | 40.33 | ok |
| Fog (archived): G(512) | +0.43 | +0.43 | ok |
| Fog (archived): G(1000) | +0.74 | +0.74 | ok |
| Fog (archived): Clean change | -0.26 | -0.26 | ok |
| Snow 1: Source | 36.33 | 36.33 | ok |
| Snow 1: G(512) | +1.19 | +1.19 | ok |
| Snow 1: G(1000) | +1.68 | +1.68 | ok |
| Snow 1: Clean change | -1.12 | -1.12 | ok |
| Snow 5: Source | 21.55 | 21.55 | ok |
| Snow 5: G(512) | +0.69 | +0.69 | ok |
| Snow 5: G(1000) | +1.35 | +1.35 | ok |
| Snow 5: Clean change | -1.24 | -1.24 | ok |
| Frost 1: Source | 41.27 | 41.27 | ok |
| Frost 1: G(512) | +0.98 | +0.98 | ok |
| Frost 1: G(1000) | +1.37 | +1.37 | ok |
| Frost 1: Clean change | -0.60 | -0.60 | ok |
| Frost 5: Source | 26.58 | 26.58 | ok |
| Frost 5: G(512) | +1.15 | +1.15 | ok |
| Frost 5: G(1000) | +3.08 | +3.08 | ok |
| Frost 5: Clean change | -0.18 | -0.18 | ok |
| Brightness 1: Source | 46.20 | 46.20 | ok |
| Brightness 1: G(512) | +0.40 | +0.40 | ok |
| Brightness 1: G(1000) | +0.72 | +0.72 | ok |
| Brightness 1: Clean change | -0.02 | -0.02 | ok |
| Brightness 5: Source | 42.05 | 42.05 | ok |
| Brightness 5: G(512) | +0.96 | +0.96 | ok |
| Brightness 5: G(1000) | +1.26 | +1.26 | ok |
| Brightness 5: Clean change | -0.03 | -0.03 | ok |
| Motion blur 1: Source | 34.57 | 34.57 | ok |
| Motion blur 1: G(512) | +4.13 | +4.13 | ok |
| Motion blur 1: G(1000) | +5.37 | +5.37 | ok |
| Motion blur 1: Clean change | -0.12 | -0.12 | ok |
| Motion blur 5: Source | 11.28 | 11.28 | ok |
| Motion blur 5: G(512) | +1.60 | +1.60 | ok |
| Motion blur 5: G(1000) | +2.96 | +2.96 | ok |
| Motion blur 5: Clean change | -0.11 | -0.11 | ok |

## Table: Knowledge gain on held-out ground-level images (tab:heldout_value)

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Motion blur 1: Source | 35.53 | 35.54 | known difference, see RESULTS_MAP.md |
| Motion blur 1: G(512) | +4.34 | +4.34 | ok |
| Motion blur 1: G(1000) | +5.43 | +5.43 | ok |
| Motion blur 1: Range | +5.38 to +5.53 | +5.38 to +5.53 | ok |
| Motion blur 1: Clean change | +0.11 | +0.11 | ok |
| Motion blur 5: Source | 10.39 | 10.39 | ok |
| Motion blur 5: G(512) | +1.94 | +1.94 | ok |
| Motion blur 5: G(1000) | +3.56 | +3.56 | ok |
| Motion blur 5: Range | +3.50 to +3.64 | +3.50 to +3.64 | ok |
| Motion blur 5: Clean change | -0.12 | -0.12 | ok |
| Frost 5: Source | 27.24 | 27.24 | ok |
| Frost 5: G(512) | +1.84 | +1.84 | ok |
| Frost 5: G(1000) | +2.98 | +2.98 | ok |
| Frost 5: Range | +2.96 to +3.02 | +2.96 to +3.02 | ok |
| Frost 5: Clean change | -0.16 | -0.16 | ok |
| Snow 1: Source | 37.48 | 37.48 | ok |
| Snow 1: G(512) | +1.49 | +1.49 | ok |
| Snow 1: G(1000) | +2.09 | +2.09 | ok |
| Snow 1: Range | +1.80 to +2.41 | +1.80 to +2.41 | ok |
| Snow 1: Clean change | -0.18 | -0.18 | ok |
| Brightness 5: Source | 42.35 | 42.35 | ok |
| Brightness 5: G(512) | +0.98 | +0.98 | ok |
| Brightness 5: G(1000) | +1.50 | +1.50 | ok |
| Brightness 5: Range | +1.49 to +1.52 | +1.49 to +1.52 | ok |
| Brightness 5: Clean change | +0.09 | +0.09 | ok |

## Table: Knowledge gain on held-out drone images (tab:drone_gain)

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Natural: Source | 23.76 | 23.76 | ok |
| Natural: G(512) | +0.02 | +0.02 | ok |
| Natural: G(1000) | +0.00 | +0.00 | ok |
| Natural: 95% interval | [-0.11,+0.09] | [-0.11,+0.09] | ok |
| Natural: Confirmed | no | no | ok |
| Fog: Source | 11.60 | 11.60 | ok |
| Fog: G(512) | +8.40 | +8.40 | ok |
| Fog: G(1000) | +8.58 | +8.58 | ok |
| Fog: 95% interval | [+6.93,+9.14] | [+6.93,+9.14] | ok |
| Fog: Confirmed | yes | yes | ok |
| Low contrast: Source | 8.42 | 8.42 | ok |
| Low contrast: G(512) | +10.39 | +10.39 | ok |
| Low contrast: G(1000) | +10.83 | +10.83 | ok |
| Low contrast: 95% interval | [+8.49,+13.09] | [+8.49,+13.09] | ok |
| Low contrast: Confirmed | yes | yes | ok |
| Frost: Source | 11.11 | 11.11 | ok |
| Frost: G(512) | +1.03 | +1.03 | ok |
| Frost: G(1000) | +1.79 | +1.79 | ok |
| Frost: 95% interval | [+1.07,+2.54] | [+1.07,+2.54] | ok |
| Frost: Confirmed | yes | yes | ok |
| Motion blur: Source | 7.21 | 7.21 | ok |
| Motion blur: G(512) | +1.75 | +1.75 | ok |
| Motion blur: G(1000) | +1.78 | +1.78 | ok |
| Motion blur: 95% interval | [+1.25,+2.35] | [+1.25,+2.35] | ok |
| Motion blur: Confirmed | yes | yes | ok |
| Snow: Source | 10.80 | 10.80 | ok |
| Snow: G(512) | +0.60 | +0.60 | ok |
| Snow: G(1000) | +1.21 | +1.21 | ok |
| Snow: 95% interval | [+0.45,+1.68] | [+0.45,+1.68] | ok |
| Snow: Confirmed | yes | yes | ok |
| Brightness: Source | 20.33 | 20.33 | ok |
| Brightness: G(512) | +0.27 | +0.27 | ok |
| Brightness: G(1000) | +0.53 | +0.53 | ok |
| Brightness: 95% interval | [+0.22,+0.89] | [+0.22,+0.89] | ok |
| Brightness: Confirmed | no | no | ok |

## Table: Knowledge gain in real conditions (tab:real)

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Night (VisDrone): Test images | 582 | 582 | ok |
| Night (VisDrone): Source | 17.48 | 17.48 | ok |
| Night (VisDrone): Gain | -0.29 | -0.29 | ok |
| Night (VisDrone): 95% interval | [-0.92,+0.32] | [-0.92,+0.32] | ok |
| Night (VisDrone): Confirmed | no | no | ok |
| Haze (HazyDet): Test images | 200 | 200 | ok |
| Haze (HazyDet): Source | 25.55 | 25.55 | ok |
| Haze (HazyDet): Gain | +0.06 | +0.06 | ok |
| Haze (HazyDet): 95% interval | [-0.81,+1.05] | [-0.81,+1.05] | ok |
| Haze (HazyDet): Confirmed | no | no | ok |
| Fog videos (UAVDT): Test images | 546 | 546 | ok |
| Fog videos (UAVDT): Source | 3.87 | 3.87 | ok |
| Fog videos (UAVDT): Gain | +1.18 | +1.18 | ok |
| Fog videos (UAVDT): 95% interval | [+0.62,+1.96] | [+0.62,+1.96] | ok |
| Fog videos (UAVDT): Confirmed | yes | yes | ok |
| Day control (VisDrone): Test images | 553 | 553 | ok |
| Day control (VisDrone): Source | 26.90 | 26.90 | ok |
| Day control (VisDrone): Gain | +0.08 | +0.08 | ok |
| Day control (VisDrone): 95% interval | [-0.10,+0.25] | [-0.10,+0.25] | ok |
| Day control (VisDrone): Confirmed | -- | -- | ok |
| Day control (UAVDT): Test images | 342 | 342 | ok |
| Day control (UAVDT): Source | 17.16 | 17.16 | ok |
| Day control (UAVDT): Gain | +0.13 | +0.13 | ok |
| Day control (UAVDT): 95% interval | [-0.98,+0.93] | [-0.98,+0.93] | ok |
| Day control (UAVDT): Confirmed | -- | -- | ok |

## Table: Default simulation parameters (tab:parameters)

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Setting: Area; grids | 2x2 km; 4 | 2x2 km; 4 | ok |
| Setting: Initial active and reserve UAVs | 4 and 2 | 4 and 2 | ok |
| Setting: Survey and transit speed | 5 and 10 m/s | 5 and 10 m/s | ok |
| Setting: Strip spacing; follow-up time | 80 m; 5 s | 80 m; 5 s | ok |
| Setting: Follow-up density | 48 per km2 | 48 per km2 | ok |
| Setting: Survey, transit; hover, upload | 150, 180; 150, 160 W | 150, 180; 150, 160 W | ok |
| Setting: Battery; endurance | 270 kJ; 30 min | 270 kJ; 30 min | ok |
| Setting: Landing energy reserve | 20% | 20% | ok |
| Setting: Deadline | 90 min (short: 60; long: 120) | 90 min (short: 60; long: 120) | ok |
| Setting: Knowledge payload | 137.83 KB | 137.83 KB | ok |

## Table: Physical UAVs required for 95% mission completion reliability (tab:fleet_requirement)

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Default: Static | 10 | 10 | ok |
| Default: HAWK | 9 | 9 | ok |
| Default: HAWK-R | 10 | 10 | ok |
| Low workload: Static | 6 | 6 | ok |
| Low workload: HAWK | 6 | 6 | ok |
| Low workload: HAWK-R | 6 | 6 | ok |
| High workload: Static | -- | -- | ok |
| High workload: HAWK | 13 | 13 | ok |
| High workload: HAWK-R | 12 | 12 | ok |
| Short deadline: Static | 14 | 14 | ok |
| Short deadline: HAWK | 13 | 13 | ok |
| Short deadline: HAWK-R | 12 | 12 | ok |
| Long deadline: Static | 8 | 8 | ok |
| Long deadline: HAWK | 7 | 7 | ok |
| Long deadline: HAWK-R | 7 | 7 | ok |

## Table: Objects found by the deadline (tab:mission). Means and intervals are computed again from the rows of all missions.

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Static, no knowledge: Found | 25.96 | 25.96 | ok |
| Static, no knowledge: Gain | +2.50 | +2.50 | ok |
| Static, no knowledge: 95% interval | [+2.44,+2.55] | [+2.44,+2.55] | ok |
| Static, no knowledge: Untrained starts | 100% | 100% | ok |
| HAWK, no knowledge: Found | 26.36 | 26.36 | ok |
| HAWK, no knowledge: Gain | +2.10 | +2.10 | ok |
| HAWK, no knowledge: 95% interval | [+2.06,+2.13] | [+2.06,+2.13] | ok |
| HAWK, no knowledge: Untrained starts | 100% | 100% | ok |
| HAWK, own knowledge only: Found | 26.70 | 26.70 | ok |
| HAWK, own knowledge only: Gain | +1.76 | +1.76 | ok |
| HAWK, own knowledge only: 95% interval | [+1.72,+1.79] | [+1.72,+1.79] | ok |
| HAWK, own knowledge only: Untrained starts | 94% | 94% | ok |
| HAWK, random checkpoint: Found | 27.48 | 27.48 | ok |
| HAWK, random checkpoint: Gain | +0.97 | +0.97 | ok |
| HAWK, random checkpoint: 95% interval | [+0.93,+1.02] | [+0.93,+1.02] | ok |
| HAWK, random checkpoint: Untrained starts | 78% | 78% | ok |
| HAWK-R: Found | 27.57 | 27.57 | ok |
| HAWK-R: Gain | +0.89 | +0.89 | ok |
| HAWK-R: 95% interval | [+0.80,+0.97] | [+0.80,+0.97] | ok |
| HAWK-R: Untrained starts | 66% | 66% | ok |
| HAWK: Found | 28.45 | 28.45 | ok |
| HAWK: Gain | -- | -- | ok |
| HAWK: 95% interval | -- | -- | ok |
| HAWK: Untrained starts | 44% | 44% | ok |
| Text: gain with a 90-minute deadline | 3.11 | 3.11 | ok |
| Text: gain when all grids are clear | -0.03 | -0.03 | ok |
| Text: 14 UAVs, HAWK-R and HAWK | 32.1% and 31.2% | 32.1% and 31.2% | ok |
| Text: first study, HAWK-R against no knowledge | 1.17 [+1.13,+1.23] | 1.17 [+1.13,+1.23] | ok |
| Text: first study, HAWK-R below field-only help by | 0.85 | 0.85 | ok |
| Text: first study, one and eight images per cell | 0.21 and 1.65 | 0.21 and 1.65 | ok |

## Table: HAWK and published survey methods (tab:survey). Means and intervals are computed again from the rows of all missions.

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Static: Found, 60 min | 26.10 | 26.10 | ok |
| Static: HAWK gain | +2.35 [2.29,2.40] | +2.35 [2.29,2.40] | ok |
| Static: Found, 90 min | 30.43 | 30.43 | ok |
| Static: UAVs, full map | 14/14 | 14/14 | ok |
| Static: UAVs, 30% found | 12/8 | 12/8 | ok |
| CBBA: Found, 60 min | 26.65 | 26.65 | ok |
| CBBA: HAWK gain | +1.79 [1.72,1.87] | +1.79 [1.72,1.87] | ok |
| CBBA: Found, 90 min | 29.66 | 29.66 | ok |
| CBBA: UAVs, full map | 11/9 | 11/9 | ok |
| CBBA: UAVs, 30% found | 11/8 | 11/8 | ok |
| DARP: Found, 60 min | 27.07 | 27.07 | ok |
| DARP: HAWK gain | +1.38 [1.31,1.45] | +1.38 [1.31,1.45] | ok |
| DARP: Found, 90 min | 30.42 | 30.42 | ok |
| DARP: UAVs, full map | 12/9 | 12/9 | ok |
| DARP: UAVs, 30% found | 10/8 | 10/8 | ok |
| DARP+handoff: Found, 60 min | 28.16 | 28.16 | ok |
| DARP+handoff: HAWK gain | +0.29 [0.22,0.36] | +0.29 [0.22,0.36] | ok |
| DARP+handoff: Found, 90 min | 32.23 | 32.23 | ok |
| DARP+handoff: UAVs, full map | 12/10 | 12/10 | ok |
| DARP+handoff: UAVs, 30% found | 10/6 | 10/6 | ok |
| HAWK: Found, 60 min | 28.45 | 28.45 | ok |
| HAWK: HAWK gain | -- | -- | ok |
| HAWK: Found, 90 min | 33.12 | 33.12 | ok |
| HAWK: UAVs, full map | 13/10 | 13/10 | ok |
| HAWK: UAVs, 30% found | 10/6 | 10/6 | ok |
| Text: area covered, DARP and HAWK | 85.9% and 84.2% | 85.9% and 84.2% | ok |
| Text: minutes to 95% of the area with 12 UAVs (HAWK, DARP, CBBA, static) | 47, 43, 37, 22 | 47, 43, 37, 22 | ok |

## Main numbers in the text and the figures

| Value | Paper | Rebuilt | |
|---|---|---|---|
| Exact handoff: transfers, tiles, detections | 384, 18,048, 1,393,357 | 384, 18,048, 1,393,357 | ok |
| Payload smaller than the full state by | 99.69% | 99.69% | ok |
| Median save and load time | 5.8 and 17.8 ms | 5.8 and 17.8 ms | ok |
| HAWK over a cold start right after replacement (Fig. continuity) | +0.046 [-0.004,0.098] | +0.046 [-0.004,0.098] | ok |
| The same over the whole mission | +0.029 [-0.006,0.070] | +0.029 [-0.006,0.070] | ok |
| Cold start behind the outgoing UAV after 0, 256, 512 images (Fig. recovery a) | 5.43, 2.49, 1.12 | 5.43, 2.49, 1.12 | ok |
| Third order after 1,000 images; HAWK after 1,000 images | -0.13; +0.21 | -0.13; +0.21 | ok |
| Rate 0.003: behind at 256 images; clean images (Fig. recovery b) | 0.60; -1.16 | 0.60; -1.16 | ok |
| Compatibility on xBD: same acquisition, California to Florence | 0.870, 0.295 | 0.870, 0.295 | ok |
| Mean Spearman on xBD | -0.155 [-0.322,0.149] | -0.155 [-0.322,0.149] | ok |
| Mismatched knowledge that lowers accuracy (Fig. cross_environment) | 13 of 25 | 13 of 25 | ok |
| Gain of the highest score and of a random checkpoint | 2.60, 0.61 | 2.60, 0.61 | ok |
| Matching checkpoint withheld: score, best, random; best found | 0.21, 1.10, 0.12; 2 of 6 | 0.21, 1.10, 0.12; 2 of 6 | ok |
| Drone images: mismatched knowledge that lowers accuracy; worst (Fig. drone_matrix) | 25 of 36; -4.00 | 25 of 36; -4.00 | ok |
| Matching checkpoint selected | 21 of 21 | 21 of 21 | ok |
| Mean gain, selected and random checkpoint | 3.53, 0.17 | 3.53, 0.17 | ok |
| Unmodified development images: source and change | 27.20, -0.12 | 27.20, -0.12 | ok |
| Fleet estimate too small | 1,003 of 1,100 | 1,003 of 1,100 | ok |
| Reserves: Poisson model and simulation | 15, 8 | 15, 8 | ok |
| Strong heterogeneity, six reserves: missions finished | 21 of 800 | 21 of 800 | ok |
| 12 UAVs, 60 minutes: HAWK, HAWK-R (Fig. fleet_reliability) | 727, 792 of 800 | 727, 792 of 800 | ok |
| Adjusted lower bound of HAWK-R with 12 UAVs | 97.30% | 97.30% | ok |
| Adapted CBBA and one-pass greedy, both with reserves, need | 12, 12 | 12, 12 | ok |
| Successes out of 800 needed for certification | 779 | 779 | ok |
| Dynamic retirement against fixed 25% and 30%: survey time (s) | 36.17, 351.67 | 36.17, 351.67 | ok |
| The same, completed workload (points) | 0.33, 3.02 | 0.33, 3.02 | ok |
| Extra unused energy per retired sortie (Fig. retirement) | 0.80, 11.99 kJ | 0.80, 11.99 kJ | ok |
| Returns 5% costlier: missions with a violation, without margin | 92 | 92 | ok |
| With margin, errors up to 20%: missions with a violation | 0 | 0 | ok |
| Cost of the margin (points) | 0.66 [0.55,0.76] | 0.66 [0.55,0.76] | ok |
| Stress test without margin, 5% error: missions with a violation | 99 of 100 | 99 of 100 | ok |
| The same: largest shortfall of the reserve | 1.1 kJ (0.4%) | 1.1 kJ (0.4%) | ok |
| Unexpected wait of 600 s: UAVs that still return | 0 | 0 | ok |
| Workload at 0.5 Mbps: HAWK, full model, no transfer (Fig. bandwidth) | 94.03%, 40.03%, 94.16% | 94.03%, 40.03%, 94.16% | ok |
| HAWK over all link rates | 93.67-94.15% | 93.67-94.15% | ok |
| Reallocation over static, default and heterogeneous: HAWK (Fig. reallocation) | 8.45, 8.31 | 8.45, 8.31 | ok |
| The same for HAWK-R | 7.21, 6.92 | 7.21, 6.92 | ok |
| Scenarios where HAWK equals or exceeds HAWK-R; missions | 8 of 10; 160 | 8 of 10; 160 | ok |
| Real checkpoint size and final helper rule: HAWK over DARP, CBBA, no knowledge | 1.16, 1.58, 1.86 | 1.16, 1.58, 1.86 | ok |
| The same: handoff added to DARP | 0.85 | 0.85 | ok |

## More numbers from the text

| Value | Paper | Rebuilt | |
|---|---|---|---|
| xBD: cold starts that match at once (tolerance 0.10) | 92 of 96 | 92 of 96 | ok |
| Mild motion blur, held-out: gain and jackknife interval | +5.43 [3.95,6.91] | +5.43 [3.95,6.91] | ok |
| Clean images after recovery at the published rate | +0.09 | +0.09 | ok |
| COCO: worst mismatched knowledge | -1.33 | -1.33 | ok |
| Strong blur knowledge under mild blur; the reverse | 4.89; 0.87 | 4.89; 0.87 | ok |
| Spearman of score and gain, mismatched pairs | 0.28 | 0.28 | ok |
| Matching checkpoint withheld: receivers that lose accuracy | 2 | 2 | ok |
| First drone study, unmodified images: source, change | 16.04, -3.29 [-3.94, -2.59] | 16.04, -3.29 [-3.94, -2.59] | ok |
| Drone images, matching checkpoint withheld: best one found; frost gets | 5 of 7; snow_3 -2.90 | 5 of 7; snow_3 -2.90 | ok |
| Brightness: best knowledge | frost_3 | frost_3 | ok |
| Fog videos: gain across orders; score after 1,000 images | 1.06 to 1.29; 5.05 | 1.06 to 1.29; 5.05 | ok |
| Fog knowledge on day images of the same dataset | +0.66 | +0.66 | ok |
| Fog videos: replacement after 400 images, handoff and cold start | 3.82, 2.79 | 3.82, 2.79 | ok |
| Haze: day, matching and night knowledge | +0.62, +0.06, -1.00 | +0.62, +0.06, -1.00 | ok |
| Real conditions: matching checkpoint selected | 15 of 15 | 15 of 15 | ok |
| Game with reserves equals the one-pass greedy rule in all scenarios | 10 of 10 | 10 of 10 | ok |
| Labelled test objects; test images | 73,973; 1,610 | 73,973; 1,610 | ok |
| Drone images: training, development, held-out | 4,101; 548; 1,610 | 4,101; 548; 1,610 | ok |
| Fig. architecture: objects, found without and with knowledge | 60, 22, 37 | 60, 22, 37 | ok |
| Fig. architecture: scores of blur, frost and fog knowledge in fog | 0.57, 0.60, 0.91 | 0.57, 0.60, 0.91 | ok |
| HAWK over DARP and CBBA, relative: 60 and 90 minutes | 5%, 7%; 9%, 12% | 5%, 7%; 9%, 12% | ok |
| Handoff added to DARP: 60 minutes; 90 minutes | 1.09 [+1.07,+1.12]; 1.81 | 1.09 [+1.07,+1.12]; 1.81 | ok |
| False alarms per cell: HAWK, DARP, CBBA, static | 3.2, 2.9, 2.9, 2.9 | 3.2, 2.9, 2.9, 2.9 | ok |
| HAWK over no knowledge, relative | 8% | 8% | ok |
| Real checkpoint size: intervals for DARP, CBBA, no knowledge, DARP with handoff | 1.09-1.24, 1.50-1.65, 1.81-1.90, 0.82-0.89 | 1.09-1.24, 1.50-1.65, 1.81-1.90, 0.82-0.89 | ok |

**279 values equal, 1 known differences, 0 other differences.**
