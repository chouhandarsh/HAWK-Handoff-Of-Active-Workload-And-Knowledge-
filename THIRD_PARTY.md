# Outside code, models and data

Our own code is under the [MIT licence](LICENSE). The parts below belong to other people and keep their own terms.

## Code

| Name | Used for | Licence | How it is used here |
|---|---|---|---|
| [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) 8.4.233 | Detector on xBD satellite images | AGPL-3.0 | Not included. Installed with pip |
| [ContinualTTA_ObjectDetection](https://github.com/natureyoo/ContinualTTA_ObjectDetection) by Yoo et al., commit `aebb6fdd29fa595e89a75c567d859e868cc0ae85` | Continual adaptation with adapters, Faster R-CNN | Apache-2.0 | Not included. Our changes are a [patch](docs/third_party/ContinualTTA_ObjectDetection.patch); their [licence](docs/third_party/ContinualTTA_ObjectDetection.LICENSE) is kept |
| [DARP](https://github.com/alice-st/DARP) by its authors, `darp.py` at commit `bf417d6eb784600fd82af9b985ac51e84b77c10b` | Survey method in the comparison | CC BY-NC 4.0 | Not included. [`get_darp.py`](hawk/baselines/get_darp.py) downloads it and checks the SHA-256 |
| [Detectron2](https://github.com/facebookresearch/detectron2) | Inside the code of Yoo et al. | Apache-2.0 | Not included |
| [imagecorruptions](https://github.com/bethgelab/imagecorruptions) 1.1.2 | Synthetic weather | Apache-2.0 | Installed with pip |

**Note on AGPL-3.0.** These files import Ultralytics YOLOv8: `hawk/handoff/adapters.py`, `hawk/handoff/source_model.py`, and the scripts in
`experiments/01_exact_handoff`. Our text in these files is MIT, but a program that combines them with Ultralytics must follow the AGPL-3.0.
All other parts (simulator, tables, charts, Faster R-CNN studies) do not use Ultralytics.

DARP is free for non-commercial use only. Read its licence before you use it for something else.

## Data

No dataset is included. Please get each one from its owner and follow its terms.

| Dataset | Used for | Where |
|---|---|---|
| xBD | Exact handoff, compatibility test | <https://xview2.org> |
| COCO val2017 | Knowledge value, recovery, compatibility | <https://cocodataset.org> |
| VisDrone2019-DET | Drone images, night | <https://github.com/VisDrone/VisDrone-Dataset> |
| UAVDT | Real fog videos | <https://sites.google.com/view/grli-uavdt> |
| HazyDet (RDDTS part) | Real haze | <https://github.com/GrokCV/HazyDet> |

The overview figure and the two fog photos in `docs/images` show images from **VisDrone** (Zhu et al., 2022) with synthetic fog, motion blur and frost.
They are shown for research only. The rights stay with the owners of the dataset.

## Models

Starting weights come from the code of Yoo et al. (Faster R-CNN, ResNet-50, COCO) 
and from a public YOLOv8s model.
Our xBD building detector starts from the public model [`dronefreak/visdrone-yolov8s`](https://huggingface.co/dronefreak/visdrone-yolov8s)
(AGPL-3.0, `best.pt`, SHA-256 `29dae68ac5028cedac1f396333ac89cd9c74232691155243d70d9a1c16cdb24e`). Its backbone stays frozen and also computes the compatibility score on xBD.

Our trained weights are not included. [`results/LARGE_FILES.md`](results/LARGE_FILES.md) lists their names, sizes and SHA-256 values.
