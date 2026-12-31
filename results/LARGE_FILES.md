# Large files that are not in this repository

GitHub is not made for big raw files. The repository keeps the summaries that the paper uses. The raw files below are stored by the authors.
Each one has its size and SHA-256, so that a later upload (for example to Zenodo) can be checked.

## Single files

| File | Size | SHA-256 | What it is |
|---|---:|---|---|
| `knowledge_value/inputs/val2017.zip` | 815.6 MB | `4f7e2ccb2866ec5041993c9cf2a952bbed69647b115d0f74da7ce8f4bef82f05` | COCO val2017, download from the COCO website |
| `drone_images/source_run/model_final.pth` | 333.3 MB | `39d0360d6c351793202e2260f9095b18a813819661e71b8ca1f37d4a51f32300` | Faster R-CNN trained on clear VisDrone images, our weights |
| `fleet_studies/phase7_fleet_reduction/raw_results.csv` | 227.6 MB | `ee2278ab1de17b1a737875cf130490f5b748fa7569486e5741dd25398ec8a95d` | One row per mission. Summary: `07_fleet_and_retirement/fleet_certification` |
| `knowledge_value/raw/maturity/dev/archive_fog/smoke_batch4/1729/continuation.pth` | 220.2 MB | `4b268cb32f90292d34ed01aa90d43912811dd3db6631e15a302c5782c5c7d0cc` | Output of the replay check |
| `knowledge_value/raw/fresh_replay/online/adapted_model.pth` | 168.2 MB | `1f9275cbead699f1d866393c5f21cbdb032912058ab8d7e921f20d60370a2045` | Output of the replay check |
| `ContinualTTA_ObjectDetection/source_model/faster_rcnn_r50_coco.pth` | 167.3 MB | `22a21da9346dea20ff51efb71b8f75e43b4eec0c6f9f639ad47552e4075dc495` | Starting detector, from Yoo et al. |
| `fleet_studies/phase3_reserve/raw_results.csv` | 58.4 MB | `96116e1559074f5c1acf5b7e1b4b4ba623459022e77318e61a8eaa4638e4079f` | One row per mission. Summary: `07_fleet_and_retirement/reserve_sizing` |
| `first_study/source_building.pt` | 44.8 MB | `18d02b0ab323a887bf497f8c7e248f592132b37f6191aedd98df35c801e3062b` | YOLOv8s trained on xBD, our weights. Starts from `dronefreak/visdrone-yolov8s` (AGPL-3.0) |
| `fleet_studies/phase4_active/raw_results.csv` | 22.1 MB | `53e81dbf872505500447fce6942e20e7685369e92243e13a7319f946c8b01704` | One row per mission. Summary: `07_fleet_and_retirement/fleet_estimate` |
| `drone_images/raw/maturity/confirm/fog_3/published/1729/1000_target.json` | 20.7 MB | `c54a49ca5df6bec982891cc5af56481213dcf8c208965342629844eed4b573e4` | The same with knowledge |
| `margin_test/fleet_raw.csv` | 18.2 MB | `592b2e89dfd857a86b13770f0503d423eeb131e816190dd4c250f18b6cae8ead` | One row per mission of the margin study |
| `drone_images/raw/maturity/confirm/fog_3/published/1729/0000_target.json` | 12.9 MB | `ffc66f814167f4317c882e5e61de57844b1ae9cd5f0f2ed569a606ece23e4b3a` | Detections in fog without knowledge, used for the photo example |
| `fleet_studies/phase3_reserve/supplement/raw_results.csv` | 9.1 MB | `82e4d53f850cce85d4459cc8c233626f36992c9bf6e7a533308f63299c9e4320` | Extra missions of the reserve study |
| `fleet_studies/phase3_reserve/supplement/seeds.json` | 7.9 MB | `d91f5744e7e29c594ae340a5b2f1a4a21f39372653a17ffcd6cc7f1e8533df44` | Seeds of these missions |
| `knowledge_value/raw/fresh_replay/source/inference/instances_predictions.pth` | 7.9 MB | `b6fb556214fa8bc9aa041ae94824c768bf6c0a1de5393b1e46de264a21b8f103` | Output of the replay check |
| `knowledge_value/raw/fresh_replay/online/inference/instances_predictions.pth` | 7.6 MB | `c17c7be786b0ee8227346fc10d0af74615c70b787c4e4d949d5202e0102f3a5f` | Output of the replay check |
| `first_study/tta/source_stats.pt` | 3.8 MB | `d7c5f697f4b1da8c256889d43cad1d09656651ee9587343aca9dd1d384da4d73` | Feature statistics of this detector |

## Groups of files

The name, size and SHA-256 of every file in the first five groups is in [`large_files.sha256`](large_files.sha256).

| Group | Files | Total size |
|---|---:|---:|
| Raw detections of the replacement study | 320 | 286.0 MB |
| Raw detections of the knowledge value study | 439 | 544.4 MB |
| Adapter checkpoints of the knowledge value study | 258 | 269.7 MB |
| Handoff packages of the first study (`.kaho`) | 9 | 1.2 MB |
| Raw files of the held-out run | 174 | 378.7 MB |
| Raw detections of the drone, night, fog and haze studies | 527 | 4,449.5 MB |

The last group is on the computer that ran these studies. Its scores are here, in the `raw` folders of `05_drone_images` and `06_real_conditions`.

**Model weights are not included.** Ask the authors if you need them.
