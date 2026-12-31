<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.png">
  <img src="docs/images/banner-light.png" width="100%" alt="HAWK: Handoff of Active Workloads and Knowledge for Service Continuity in UAV Fleets. On the right, the flight paths of a simulated survey. Blue paths were flown with handed-over knowledge, orange paths without.">
</picture>

When the battery of a survey drone runs low, **HAWK hands its unfinished work and its learned knowledge to the next drone**, so the replacement continues and does not start again.

**[Results](#results)** &nbsp;·&nbsp; **[Quick start](#quick-start)** &nbsp;·&nbsp; **[Reproduce](REPRODUCE.md)** &nbsp;·&nbsp; **[Results map](RESULTS_MAP.md)** &nbsp;·&nbsp; **[Data](#data)** &nbsp;·&nbsp; **[Cite](#citation)**

<img src="docs/images/badge-licence.svg" alt="Licence: MIT"> <img src="docs/images/badge-python.svg" alt="Python 3.11"> <img src="docs/images/badge-tables.svg" alt="Tables: rebuilt from stored results"> <img src="docs/images/badge-tests.svg" alt="Tests: passed locally">

<br>

<img src="docs/images/hawk-overview.png" width="100%" alt="Drawing of HAWK in seven steps. The base station plans the mission, UAVs adapt on site, a UAV with low battery sends its knowledge and unfinished work to the base station, the base station scores the stored checkpoints, a replacement continues with the best one, and a free UAV helps a late grid.">

*A UAV learns the local conditions while it flies. Before it goes home, its knowledge and open tasks go to the base station, and the replacement gets the checkpoint that fits best.
Drawing with real photos (VisDrone, synthetic weather). The scores in step 5 and the detections in step 6 are measured.*

## The same photo, before and after

| Without the knowledge | With the handed-over knowledge |
|:---:|:---:|
| <img src="docs/images/fog-before.jpg" alt="Drone photo of a truck park in fog. Without the knowledge, the detector finds 22 of 60 labelled objects."> | <img src="docs/images/fog-after.jpg" alt="The same photo. With the handed-over knowledge the detector finds 37 of 60 labelled objects."> |
| **22** of 60 objects found | **37** of 60 objects found |

*Measured. One example with synthetic fog. The boxes show every detection, also wrong ones: 26 on the left, 55 on the right. Over all 1,610 test photos in fog, AP rises from 11.60 to 20.18. Photo: VisDrone.*

## How it works

| | Step | What happens |
|:---:|---|---|
| 1 | **Plan** | The base station divides the area into grids and assigns UAVs |
| 2 | **Adapt** | Each UAV adapts small adapters of its detector to the local conditions, without labels |
| 3 | **Retire** | A UAV goes home while its battery still covers the way back and a reserve |
| 4 | **Hand over** | Its unfinished work and its adapters go to the base station |
| 5 | **Score** | The base station compares the stored checkpoints with the current conditions |
| 6 | **Continue** | A replacement loads the best checkpoint and finishes the open tasks |
| 7 | **Help** | A UAV that finishes early helps a grid that is late |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/mission-dark.gif">
  <img src="docs/images/mission-light.gif" width="100%" alt="Animation of a simulated mission. Nine UAVs survey four grids. When a battery runs low, work and knowledge go to the base station and a replacement continues.">
</picture>

*Simulation, not a real flight: one stored mission, run again with seed 40200000. 9 UAVs, 4 grids, 90-minute deadline. Blue: started with knowledge. Orange: started without.*

## Results

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/drone-gain-dark.png"><img src="docs/images/drone-gain-light.png" width="410" alt="Chart. Detection accuracy without and with knowledge for seven conditions on drone photos. The gain is 10.8 points in low contrast and 8.6 in fog, 0.5 in brightness, and zero in natural photos."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/recovery-dark.png"><img src="docs/images/recovery-light.png" width="410" alt="Chart. A cold start begins more than five points below the outgoing UAV and needs about 1,000 images to catch up. With HAWK there is no gap."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/mission-dark.png"><img src="docs/images/mission-light.png" width="410" alt="Chart. Objects found by fleet size. HAWK is above HAWK without knowledge from 4 to 13 UAVs. With 14 UAVs, HAWK-R is higher."></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/survey-gain-dark.png"><img src="docs/images/survey-gain-light.png" width="410" alt="Bar chart. Objects found within 60 minutes: HAWK 28.45%, DARP with handoff 28.16%, DARP 27.07%, CBBA 26.65%, static 26.10%."></picture>

| Question | Result | |
|---|---|---|
| Is the handoff exact? | 384 of 384 replacements gave the same detections | measured |
| How big is it? | 137.83 KB, 99.69% less than the full state | measured |
| Is the right checkpoint chosen? | 21 of 21 times on drone photos | measured |
| Can wrong knowledge hurt? | Yes, in 25 of 36 cases | measured |
| Does it help in real night, haze or fog? | In one of three tests: fog videos, +1.18 points | measured |
| Does the handoff help another method? | DARP finds 1.09 points more with it | simulated |

All numbers with their files: [`RESULTS_MAP.md`](RESULTS_MAP.md). Paper next to rebuilt values: [`CHECK_AGAINST_PAPER.md`](results/CHECK_AGAINST_PAPER.md).

## Quick start

A normal laptop is enough. No GPU, no dataset.

```bash
git clone https://github.com/chouhandarsh/HAWK-Handoff-Of-Active-Workload-And-Knowledge- HAWK
cd HAWK
pip install -r requirements.txt
python experiments/rebuild_tables.py
```

The last command rebuilds every table from the stored results in less than a minute and compares each value with the paper.
To run the tests: `python -m pytest tests`

## Experiments

| | Question | Paper | To run again |
|:---:|---|---|---|
| [01](experiments/01_exact_handoff) | Is the handoff exact? | V-A, Fig. 2 | GPU, xBD |
| [02](experiments/02_knowledge_value) | When is knowledge valuable? | V-B, Tables I, II | GPU, COCO |
| [03](experiments/03_recovery) | How long does a cold start take? | V-C, Fig. 3 | GPU, COCO |
| [04](experiments/04_compatibility) | Which knowledge fits? | V-D, Fig. 4 | GPU, COCO, xBD |
| [05](experiments/05_drone_images) | Does it work on drone photos? | V-E, Table III, Fig. 5 | GPU, VisDrone |
| [06](experiments/06_real_conditions) | And in real night, haze and fog? | V-F, Table IV, Fig. 6 | GPU, 3 datasets |
| [07](experiments/07_fleet_and_retirement) | How many UAVs? When to go home? | V-G, Tables V, VI, Figs. 7, 8 | CPU |
| [08](experiments/08_bandwidth_and_reallocation) | Slow links and help | V-G, Figs. 9, 10 | CPU |
| [09](experiments/09_objects_found) | How many objects are found? | V-G, Table VII, Fig. 11 | CPU |
| [10](experiments/10_survey_methods) | HAWK against DARP and CBBA | V-G, Table VIII, Fig. 12 | CPU |

To check the numbers, a CPU is enough for all of them. Experiments 07 to 10 are simulations. Each folder has its own page.

<details>
<summary><b>Folders</b></summary>

| Folder | Content |
|---|---|
| [`hawk/`](hawk) | Handoff, compatibility score, simulator, survey methods |
| [`experiments/`](experiments) | One folder for each experiment |
| [`results/`](results) | Stored results and the list of large files |
| [`figures/`](figures) | Scripts for the charts, the banner and the animation |
| [`tests/`](tests) | Tables, seeded missions, locked files, simulator, handoff, repository |
| [`docs/protocols/`](docs/protocols) | Plans that were fixed before the tests, with their hashes |

HAWK had the name KAHO before. Some locked files still use it: [old names](RESULTS_MAP.md#old-names).

</details>

## Data

You need the datasets only to repeat the detector experiments. We do not share them here. Please follow the terms of each owner.

| Dataset | Used for |
|---|---|
| [VisDrone2019-DET](https://github.com/VisDrone/VisDrone-Dataset) | Drone photos, night |
| [COCO val2017](https://cocodataset.org) | Knowledge value, recovery, compatibility |
| [xBD](https://xview2.org) | Exact handoff |
| [UAVDT](https://sites.google.com/view/grli-uavdt) | Real fog videos |
| [HazyDet](https://github.com/GrokCV/HazyDet) | Real haze |

<details>
<summary><b>How to prepare the data</b></summary>

1. Set the environment variable `HAWK_DATA` to your data folder. The default is `data/` in this repository.
2. Put the datasets there as shown in [`REPRODUCE.md`](REPRODUCE.md#data-folder).
3. Run `freeze.py`, `prepare.py` or `split.py` in the experiment folder. They choose the images. The lists used in the paper are in the `frozen` folders in `results/`.

</details>

## Limits

- **Missions are simulated.** There were no physical flights, and the energy for learning on board was not measured.
- **Real weather:** only one of three tests confirmed a gain (fog videos). Night and haze did not. The larger gains use synthetic weather and one type of detector.
- **xBD:** adaptation gains less than one point there, so a handoff cannot save much.
- **Score:** it recognises knowledge from the same conditions. It does not reliably rank knowledge from other conditions. The rejection threshold was not tested in missions.
- **Mission tables** use the 137.83 KB package and the earlier helper rule. With the real checkpoint size (0.87 MB) and the final helper rule, HAWK finds 1.16 points more than DARP and 1.58 more than CBBA.
- **Retirement** is sensitive to errors in the return energy: without a margin, a 5% error broke the reserve in 99 of 100 missions of a stress test, by at most 1.1 kJ. All UAVs returned. After an unexpected wait of 600 s, no UAV could return.
- **Coverage:** DARP and CBBA cover the area faster. HAWK finds more objects.
- **This repository:** the detector scripts were not run again after their paths were changed. The stored results come from the original runs.

## Citation

```bibtex
@misc{hawk2026,
  title  = {HAWK: Handoff of Active Workloads and Knowledge for Service Continuity in UAV Fleets},
  author = {Author list to be added},
  year   = {2026}
}
```

## Licence and thanks

Our code is under the [MIT licence](LICENSE). Programs that use it together with Ultralytics YOLOv8 must follow the AGPL-3.0. DARP is licensed CC BY-NC 4.0 and is not included.

We thank the authors of VisDrone, COCO, xBD, UAVDT and HazyDet for their data, and Yoo et al., Ultralytics, Detectron2, imagecorruptions and DARP for their code.
Details: [`THIRD_PARTY.md`](THIRD_PARTY.md).
