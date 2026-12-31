"""Freeze labels-blind identity splits, orders and the development selection rule."""
import argparse
import csv
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from legacy_rescore import DATA, HERE, LEGACY, sha_file, write_json


ROLES = {"dev_adapt": 1000, "dev_panel": 256, "dev_recovery": 600,
         "confirm_adapt": 1000, "confirm_panel": 512, "confirm_recovery": 1000}
ORDER_SEEDS = (1729, 2718, 31415)
MILESTONES = (0, 16, 32, 64, 128, 256, 512, 1000)
INPUT_PINS = (
    "datasets/coco/annotations/instances_val2017.json", "source_model/faster_rcnn_r50_coco.pth",
    "source_model/faster_rcnn_swinT_coco.pth", "feature_stats/COCO_R50_stats.pt", "feature_stats/COCO_swinT_stats.pt",
    "outputs/baseline_fog/config.yaml", "outputs/adapt_fog/config.yaml", "outputs/uav_b_v2/config.yaml",
    "outputs/adapt_fog/adapted_model.pth", "outputs/adapt_fog/knowledge_payload.pth",
    "outputs/adapt_fog/initial_adapters.pth", "configs/TTA/COCO_R50.yaml", "configs/TTA/COCO_swinT.yaml",
    "scripts/coco_adapt_R50.sh", "tools/adapt_fog.py", "tools/receive_knowledge.py", "tools/train_net.py",
    "detectron2/evaluation/evaluator.py", "detectron2/evaluation/coco_evaluation.py",
    "detectron2/modeling/configure_adaptation_model.py", "detectron2/modeling/meta_arch/rcnn.py",
)


def freeze(base):
    directory = HERE / "frozen"
    directory.mkdir(exist_ok=True)
    protocol = directory / "protocol.json"
    if protocol.exists():
        print(f"Existing freeze {protocol}")
        return
    annotations = base / INPUT_PINS[0]
    images = sorted(json.loads(annotations.read_bytes())["images"], key=lambda r: r["id"])
    fog = base / "datasets/coco/val2017-fog"
    files = {r["file_name"] for r in images}
    if files != {p.name for p in fog.glob("*.jpg")} or len(files) != 5000:
        raise ValueError("The original fog catalog must match all expected COCO identities")
    order = np.random.default_rng(20261223).permutation(len(images))
    catalog, cursor = {}, 0
    for role, size in ROLES.items():
        catalog[role] = []
        for index in order[cursor:cursor+size]:
            row = images[index]
            catalog[role].append({key: row[key] for key in ("id", "file_name", "height", "width")})
        cursor += size
    if len({r["id"] for rows in catalog.values() for r in rows}) != sum(ROLES.values()):
        raise ValueError("Identity leakage across study roles")
    write_json(directory / "images.json", catalog)
    orders = []
    for role, rows in catalog.items():
        if role.endswith("panel"):
            continue
        for seed in ORDER_SEEDS:
            for i, j in enumerate(np.random.default_rng(seed).permutation(len(rows)), 1):
                orders.append(dict(role=role, order_seed=seed, index=i, image_id=rows[j]["id"]))
    with (directory/"orders.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(orders[0]))
        writer.writeheader()
        writer.writerows(orders)
    conditions = [{"name": "archive_fog", "corruption": None, "severity": None, "pixel_source": "historical_fog"},
                  {"name": "clean", "corruption": None, "severity": 0, "pixel_source": "clean_coco"}]
    for name in ("fog", "snow", "frost", "brightness", "motion_blur"):
        for level in (1, 5):
            conditions.append(dict(name=f"{name}_{level}", corruption=name, severity=level, pixel_source="clean_coco"))
    fingerprints = {name: sha_file(base / name) for name in INPUT_PINS}
    write_json(protocol, dict(identity_seed=20261223, model_seed=42, order_seeds=ORDER_SEEDS,
               primary_condition="archive_fog", batch_requested=4, authorized_memory_fallback=[2, 1],
               config_overrides=dict(clip=1.0, lr=0.001, update_policy="every_positive_loss_batch", gradient_clip=1.0),
               checkpoints=MILESTONES, practical_targets_pp=[1.0, 2.0, 5.0], primary_practical_target_pp=1.0,
               recovery_tolerance_pp=[0.05, 0.10, 0.25], recovery_primary_pp=0.10,
               environment_conditions=conditions, environmental_screen_seed=ORDER_SEEDS[0],
               environmental_screen_milestones=[0, 512, 1000],
               development_gate="mean gain >= 1 pp at 512 and 1000 with all three predefined order gains positive at 1000",
               eligible_confirmation="first in frozen conditions order among equal final gain candidates; rank by final mean AP50:95 gain",
               confirmation_perturbations="same configuration and corruption with separate identity pools",
               source_inputs=fingerprints, study_inputs={name: sha_file(directory/name) for name in ("images.json", "orders.csv")},
               clean_coco=dict(archive_bytes=815585330, url="https://s3.amazonaws.com/images.cocodataset.org/zips/val2017.zip",
                               imagecorruptions_version="1.1.2"),
               energy="unmeasured", geographic_scope="controlled COCO image benchmark"))
    print(f"Frozen {cursor} of {len(images)} original COCO identities and {len(conditions)} environments")


def check_clean(base):
    archive = DATA / "val2017.zip"
    config = json.loads((HERE/"frozen/protocol.json").read_text())
    if archive.stat().st_size != config["clean_coco"]["archive_bytes"]:
        raise ValueError("Clean archive length differs from official object length")
    catalog = json.loads((base / INPUT_PINS[0]).read_bytes())
    expected = {f"val2017/{r['file_name']}" for r in catalog["images"]}
    with ZipFile(archive) as zipped:
        actual = {n for n in zipped.namelist() if n.endswith(".jpg")}
        if actual != expected or len(actual) != len(expected) or zipped.testzip() is not None:
            raise ValueError("Clean archive identity catalog or ZIP CRC check failed")
        crc = {n.rsplit("/", 1)[1]: zipped.getinfo(n).CRC for n in sorted(actual)}
    write_json(HERE/"frozen/clean_archive.json", dict(path="inputs/val2017.zip", sha256=sha_file(archive),
                origin=config["clean_coco"]["url"], crc32=crc, images=len(actual)))
    print(f"Verified {len(actual)} clean images against the original catalog")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--check-clean", action="store_true")
    args = parser.parse_args()
    freeze(args.legacy.resolve())
    if args.check_clean:
        check_clean(args.legacy.resolve())
