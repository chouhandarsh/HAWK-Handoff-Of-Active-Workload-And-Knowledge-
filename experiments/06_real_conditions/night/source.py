"""Train the drone source detector (starts from the COCO detector, clean drone images only) and collect its feature statistics.
python source.py train [iterations] | stats"""
import json, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/06_real_conditions/night"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); B = R/"ContinualTTA_ObjectDetection"; sys.path[:0] = [str(B), str(B/"tools"), str(REPO/"experiments/02_knowledge_value")]
import torch
from legacy_torch import allow_numpy_checkpoint_types
allow_numpy_checkpoint_types()
from prepare import DIRS
from detectron2.config import get_cfg
from detectron2.data import DatasetCatalog, MetadataCatalog
from detectron2.data.datasets.builtin_meta import _get_builtin_metadata
from detectron2.structures import BoxMode
D = json.loads((V/"frozen/source_annotations.json").read_text()); C = _get_builtin_metadata("coco")["thing_dataset_id_to_contiguous_id"]; EPOCHS, BATCH = 12, 4
def rows():
    a = {}
    for x in D["annotations"]:
        if not x["iscrowd"]: a.setdefault(x["image_id"], []).append(dict(bbox=x["bbox"], bbox_mode=BoxMode.XYWH_ABS, category_id=C[x["category_id"]], iscrowd=0))
    return [dict(file_name=str(DIRS[r["split"]]/"images"/r["file_name"]), image_id=r["id"], height=r["height"], width=r["width"], annotations=a.get(r["id"], [])) for r in D["images"]]
DatasetCatalog.register("visdrone_source", rows); MetadataCatalog.get("visdrone_source").set(thing_classes=_get_builtin_metadata("coco")["thing_classes"])
def config(out):
    cfg = get_cfg(); cfg.merge_from_file(str(B/"configs/Base/COCO_faster_rcnn_R50_FPN_1x.yaml")); n = len(D["images"]); it = EPOCHS*n//BATCH
    cfg.MODEL.WEIGHTS = str(B/"source_model/faster_rcnn_r50_coco.pth"); cfg.DATASETS.TRAIN, cfg.DATASETS.TEST = ("visdrone_source",), ()
    cfg.SOLVER.IMS_PER_BATCH = BATCH; cfg.SOLVER.BASE_LR = 0.005; cfg.SOLVER.MAX_ITER = it; cfg.SOLVER.STEPS = (it*2//3, it*11//12); cfg.SOLVER.WARMUP_ITERS = 500
    cfg.SOLVER.AMP.ENABLED = True; cfg.SOLVER.CHECKPOINT_PERIOD = 500; cfg.TEST.EVAL_PERIOD = 0; cfg.DATALOADER.NUM_WORKERS = 6; cfg.SEED = 42; cfg.OUTPUT_DIR = str(out); return cfg
def train(limit=None):
    from detectron2.engine import DefaultTrainer
    from detectron2.utils.logger import setup_logger
    out = V/("source_smoke" if limit else "source_run"); final = V/"source.pth"
    if final.exists() and not limit: print("source detector already trained"); return
    out.mkdir(exist_ok=True); setup_logger(str(out)); cfg = config(out)
    if limit: cfg.SOLVER.MAX_ITER = limit; cfg.SOLVER.STEPS = ()
    t = DefaultTrainer(cfg); t.resume_or_load(resume=not limit); s = time.time(); t.train()
    print(f"trained {cfg.SOLVER.MAX_ITER} iterations in {time.time()-s:.0f} s, peak {torch.cuda.max_memory_allocated()/2**30:.1f} GiB")
    if not limit: torch.save(dict(model={k: v.cpu() for k, v in t.model.state_dict().items()}), str(final) + ".t"); os.replace(str(final) + ".t", final)
def stats(n=1500, weights=None, dest=None):
    import random
    from detectron2.checkpoint import DetectionCheckpointer
    from detectron2.data import DatasetMapper
    from detectron2.modeling import build_model
    import detectron2.data.transforms as T
    dest = dest or V/"source_stats.pt"
    if dest.exists(): print("statistics already collected"); return
    torch.manual_seed(42); cfg = config(V/"source_run"); cfg.TEST.COLLECT_FEATURES = True; m = build_model(cfg); DetectionCheckpointer(m).load(str(weights or V/"source.pth")); m.eval(); m.initialize()
    mp = DatasetMapper(is_train=True, augmentations=[T.ResizeShortestEdge(800, 1333)], image_format="BGR"); r = rows(); random.Random(42).shuffle(r); gl, fg = {}, {}
    with torch.no_grad():
        for i in range(0, min(n, len(r)), 2):
            m([mp(x) for x in r[i:i+2]])
            for d, s in ((gl, m.gl_features), (fg, m.fg_features)):
                for k, v in s.items(): d.setdefault(k, []).append(v.cpu())
                s.clear()
            m.iou_with_gt.clear()
    mc = lambda x: (x.mean(0), torch.cov(x.T.double()).float()); f = {k: torch.cat(v) for k, v in fg.items()}; f = {k: v[torch.randperm(len(v))[:40000]] for k, v in f.items()}
    print("objects per class index (80 = background):", {k: len(v) for k, v in sorted(f.items())}); allfg = mc(torch.cat([v for k, v in f.items() if k != 80]))
    # COCO classes that do not exist in VisDrone fall back to the pooled object statistics; the adaptation code needs an entry for every class
    out = dict(gl={k: mc(torch.cat(v)) for k, v in gl.items()}, fg={k: mc(f[k]) if k in f and len(f[k]) >= 200 else allfg for k in range(81)})
    out['kl_div'] = {k: torch.tensor(1.0) for k in gl}   # placeholder: read only by the skip option (off) and wandb logging (off)
    torch.save(out, str(dest) + ".t"); os.replace(str(dest) + ".t", dest); print("statistics saved", {k: tuple(v[0].shape) for k, v in out["gl"].items()})
if __name__ == "__main__": train(*map(int, sys.argv[2:])) if sys.argv[1] == "train" else stats()
