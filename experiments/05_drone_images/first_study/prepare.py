"""VisDrone -> COCO (corrected ignore regions), sequence-disjoint splits, frozen protocol. CPU only. Run once, before adaptation."""
import hashlib, json, random, sys, zipfile
from collections import defaultdict
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/05_drone_images/first_study"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); F = V/"frozen"
MAP = {1: 1, 2: 1, 3: 2, 4: 3, 5: 3, 6: 8, 9: 6, 10: 4}
NAMES = {1: "person", 2: "bicycle", 3: "car", 4: "motorcycle", 6: "bus", 8: "truck"}
CONDITIONS = [("clean", None, 0)] + [(f"{c}_{s}", c, s) for c, s in (("motion_blur", 1), ("motion_blur", 5), ("frost", 5), ("snow", 1), ("brightness", 5), ("pixelate", 5), ("jpeg_compression", 5))]
SEEDS = [1729, 2718, 31415]; SPLIT_SEED = 20261225

def rows_of(text):
    for line in text.split("\n"):
        f = [int(x) for x in line.strip().strip(",").split(",") if x != ""]
        if len(f) >= 6 and f[2] > 0 and f[3] > 0: yield f[:6]

def annotate(text, image_id, start):
    """One box per object. Ignored regions and classes without a COCO counterpart become a crowd box for EVERY evaluated class."""
    out = []
    for x, y, w, h, score, cat in rows_of(text):
        coco = MAP.get(cat) if score == 1 else None
        for c in ([coco] if coco else NAMES):
            out.append(dict(id=start + len(out), image_id=image_id, category_id=c, bbox=[x, y, w, h], area=w*h, iscrowd=int(coco is None), ignore=int(coco is None)))
    return out

def test_ignore():
    sys.path.insert(0, str(REPO/"experiments/02_knowledge_value")); from score import coco_score
    img = [dict(id=1, file_name="a", width=500, height=500)]; cats = [dict(id=k, name=v) for k, v in NAMES.items()]
    ann = annotate("10,10,50,50,1,4,0,0\n200,200,200,200,0,0,0,0\n", 1, 1)
    car = lambda b, s: dict(image_id=1, category_id=3, bbox=b, score=s)
    s = coco_score(dict(images=img, annotations=ann, categories=cats), [1], [car([10, 10, 50, 50], .8), car([220, 220, 60, 60], .9)])
    assert s["fp"] == 0 and s["tp"] == 1 and s["AP"] > 99.9, s
    old = [a for a in ann if not a["iscrowd"] or a["category_id"] == 1]
    s = coco_score(dict(images=img, annotations=old, categories=cats), [1], [car([10, 10, 50, 50], .8), car([220, 220, 60, 60], .9)])
    assert s["fp"] == 1, s; print("ignore-region test passed (the old conversion fails it, as expected)")

def main():
    test_ignore()
    if (F/"protocol.json").exists(): print("already frozen"); return
    T = R/"visdrone/VisDrone2019-DET-train"
    if not T.exists(): zipfile.ZipFile(R/"visdrone/VisDrone2019-DET-train.zip").extractall(V/"data")
    val_dir = R/"visdrone/VisDrone2019-DET-val"
    old = json.loads((R/"visdrone/visdrone_val_coco.json").read_text())   # keeps the ids of the first check
    seq = lambda n: n.split("_")[0]
    images, ann = {}, []
    for r in old["images"]:
        images[r["id"]] = dict(r, split="val", sequence=seq(r["file_name"]))
    val_seq = {r["sequence"] for r in images.values()}
    files = sorted((T/"images").glob("*.jpg")); assert len(files) == 6471 and len(old["images"]) == 548
    groups = defaultdict(list)
    for i, f in enumerate(files): groups[seq(f.name)].append((100001 + i, f))
    shared = sorted(set(groups) & val_seq); [groups.pop(s) for s in shared]
    need = dict(dev_adapt=1000, dev_panel=256, confirm_adapt=1000, confirm_recovery=1000)
    rng = random.Random(SPLIT_SEED); order = sorted(groups); rng.shuffle(order); pool = {k: [] for k in need}; seqs = {k: [] for k in need}
    for s in order:                                                    # whole sequences, to the pool that is emptiest for its size
        k = min(need, key=lambda k: len(pool[k])/need[k]); pool[k] += groups[s]; seqs[k].append(s)
    catalog = {}
    for k, n in need.items():
        assert len(pool[k]) >= n, (k, len(pool[k])); chosen = sorted(rng.sample(pool[k], n)); catalog[k] = []
        for i, f in chosen:
            w, h = Image.open(f).size; images[i] = dict(id=i, file_name=f.name, width=w, height=h, split="train", sequence=seq(f.name)); catalog[k].append(images[i])
    catalog["confirm_panel"] = [images[r["id"]] for r in old["images"]]
    used = {k: {r["sequence"] for r in v} for k, v in catalog.items()}
    ks = list(used); assert all(not (used[a] & used[b]) for i, a in enumerate(ks) for b in ks[i+1:]), "sequence overlap"
    for r in catalog["dev_panel"] + catalog["confirm_panel"]:
        d = T if r["split"] == "train" else val_dir
        ann += annotate((d/"annotations"/(Path(r["file_name"]).stem + ".txt")).read_text(), r["id"], len(ann) + 1)
    # recovery (cold start) and handoff (transfer) phases use the same new images and the same panel
    for p in ("recovery", "handoff"): catalog[p + "_adapt"], catalog[p + "_panel"] = catalog["confirm_recovery"], catalog["confirm_panel"]
    orders = {}
    for p, k in (("dev", "dev_adapt"), ("confirm", "confirm_adapt"), ("recovery", "confirm_recovery")):
        for s in SEEDS:
            ids = [r["id"] for r in catalog[k]]; random.Random(s).shuffle(ids); orders[f"{p}|{s}"] = ids
    for s in SEEDS: orders[f"handoff|{s}"] = orders[f"recovery|{s}"]
    protocol = dict(identity_seed=20261223, model_seed=42, split_seed=SPLIT_SEED, order_seeds=SEEDS, batch=2, lr=0.001, target_pp=1.0,
        milestones=[0, 512, 1000], recovery_milestones=[0, 16, 32, 64, 128, 256, 512, 1000], clean_coco=dict(imagecorruptions_version="1.1.2"),
        note="condition 'clean' is the natural (unmodified) drone image condition",
        environment_conditions=[dict(name=n, corruption=c, severity=s, pixel_source="visdrone") for n, c, s in CONDITIONS])
    F.mkdir(exist_ok=True); w = lambda n, o: (F/n).write_text(json.dumps(o))
    w("images.json", catalog); w("orders.json", orders)
    w("annotations.json", dict(images=[dict(id=r["id"], file_name=r["file_name"], width=r["width"], height=r["height"]) for k in ("dev_panel", "confirm_panel") for r in catalog[k]],
                               annotations=ann, categories=[dict(id=k, name=v) for k, v in NAMES.items()]))
    w("sequences.json", dict(excluded_because_in_val=shared, available={k: len(v) for k, v in pool.items()}, used={k: sorted(v) for k, v in used.items()}))
    protocol["files"] = {n: hashlib.sha256((F/n).read_bytes()).hexdigest() for n in ("images.json", "orders.json", "annotations.json", "sequences.json")}
    w("protocol.json", protocol)
    print("train sequences", len(order), "| shared with val, excluded:", len(shared)); print({k: (len(catalog[k]), len(used[k])) for k in ks})
main()
