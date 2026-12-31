# Reproduce the results

There are two parts. Part 1 needs a normal laptop. Part 2 needs a GPU, the datasets and several days.

## Part 1. Tables, charts and tests (CPU)

Tested on Windows 11 with Python 3.11.

```bash
git clone https://github.com/chouhandarsh/HAWK-Handoff-Of-Active-Workload-And-Knowledge- HAWK
cd HAWK
python -m venv .venv
.venv\Scripts\activate            # Linux and Mac: source .venv/bin/activate
pip install -r requirements.txt
python experiments/rebuild_tables.py
```

The last command prints every table with three columns: paper, rebuilt, equal or not. It takes less than one minute.
Expected last line: `277 values equal, 1 known differences, 0 other differences.`

### Table by table

| Paper | Command | Expected, for example |
|---|---|---|
| Table I | `python experiments/rebuild_tables.py knowledge_value` | Motion blur 1: 34.57, +4.13, +5.37, -0.12 |
| Table II | `python experiments/rebuild_tables.py heldout_value` | Motion blur 5: 10.39, +1.94, +3.56 |
| Table III | `python experiments/rebuild_tables.py drone_gain` | Fog: 11.60, +8.58, [+6.93,+9.14], yes |
| Table IV | `python experiments/rebuild_tables.py real` | Fog videos: 3.87, +1.18, [+0.62,+1.96], yes |
| Table V | `python experiments/rebuild_tables.py parameters` | 2x2 km, 4 grids, 270 kJ |
| Table VI | `python experiments/rebuild_tables.py fleet_requirement` | Short deadline: 14, 13, 12 |
| Table VII | `python experiments/rebuild_tables.py mission` | HAWK 28.45, no knowledge 26.36, +2.10 [+2.06,+2.13] |
| Table VIII | `python experiments/rebuild_tables.py survey` | DARP 27.07, +1.38 [1.31,1.45] |
| Text and figures | `python experiments/rebuild_tables.py text_numbers more_text_numbers` | 384 transfers, 1,003 of 1,100 |
| All charts | `python figures/make_charts.py` | PDF in `figures`, PNG in `docs/images` |
| Animation | `python figures/make_mission_pictures.py` | Seed 40200000, 676 of 676 cells |

Tables VII and VIII are computed from the rows of all missions, with new bootstrap intervals. The other tables come from the stored scores and summaries.

### Tests

```bash
python hawk/baselines/get_darp.py      # optional: downloads DARP (CC BY-NC 4.0)
python -m pytest tests
```

| Test | What it shows |
|---|---|
| `test_tables.py` | All tables are equal to the paper |
| `test_seeded_missions.py` | Four stored missions are simulated again and every value is equal |
| `test_locked_files.py` | Plans and scripts still have the hashes from before the tests |
| `test_simulator_versions.py` | The tests of each simulator version |
| `test_handoff.py`, `test_compatibility.py` | Stored handoff files and the score |
| `test_repository.py` | Links, file sizes, no private data |

### Full mission tests

`experiments/09_objects_found/confirm.py final` and `experiments/10_survey_methods/final.py` repeat all missions. They take long and write into `results/`, so use a copy of the repository.

## Part 2. Detector experiments (GPU)

**Please note:** for this repository the paths in the detector scripts were changed, and the scripts were checked for syntax and names. They were **not** run again after this change.
The stored results come from the original runs.

The stored runs used Linux (WSL), PyTorch 2.7.1 and an NVIDIA RTX 5060 Ti, RTX 5050 Laptop or Quadro RTX 4000. Results on another GPU can differ a little: between two of ours the largest difference was 0.095 AP.

### Setup

```bash
pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements-gpu.txt

export HAWK_DATA=/path/to/data         # default: the folder data/ in this repository
cd $HAWK_DATA
git clone https://github.com/natureyoo/ContinualTTA_ObjectDetection
cd ContinualTTA_ObjectDetection
git checkout aebb6fdd29fa595e89a75c567d859e868cc0ae85
git apply /path/to/HAWK/docs/third_party/ContinualTTA_ObjectDetection.patch
pip install --no-build-isolation -e .
```

Follow the README of Yoo et al. to download their starting model (`source_model/faster_rcnn_r50_coco.pth`) and feature statistics (`feature_stats`).

### Data folder

```text
data/
  ContinualTTA_ObjectDetection/       code of Yoo et al. with our patch
  val2017.zip                         COCO images, http://images.cocodataset.org/zips/val2017.zip
  visdrone/
    VisDrone2019-DET-train/  -val/  -test-dev/  -test-challenge/
  fog_downloads/
    uavdt/                            UAVDT archives as downloaded
    rddts/                            real haze images of HazyDet
```

The scripts `prepare.py` and `split.py` make the splits. The frozen lists of the paper are in the `frozen` folders in `results/`.

### Order

| Step | Folder | Needs |
|---|---|---|
| 1 | [02 Knowledge value](experiments/02_knowledge_value) | COCO |
| 2 | [03 Recovery](experiments/03_recovery), [04 Compatibility](experiments/04_compatibility) | Checkpoints of step 1 |
| 3 | [05 Drone images](experiments/05_drone_images) | VisDrone |
| 4 | [06 Real conditions](experiments/06_real_conditions) | VisDrone, UAVDT, HazyDet |
| Separate | [01 Exact handoff](experiments/01_exact_handoff) | xBD, Ultralytics (AGPL-3.0) |

The READMEs in these folders give the commands.
