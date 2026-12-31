"""v2 splits. Whole sequences never cross: source training | dev adapt | confirm adapt | recovery | dev panel (val) | held-out panel (test-dev). CPU only."""
import hashlib, json, random
from collections import defaultdict
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/06_real_conditions/fog_videos"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); F = V/"frozen"
MAP = {1: 1, 2: 1, 3: 2, 4: 3, 5: 3, 6: 8, 9: 6, 10: 4}
NAMES = {1: "person", 2: "bicycle", 3: "car", 4: "motorcycle", 6: "bus", 8: "truck"}
DIRS = dict(uavdt=V/"data/uavdt", train=R/"visdrone/VisDrone2019-DET-train", val=R/"visdrone/VisDrone2019-DET-val", test=R/"visdrone_night/data/VisDrone2019-DET-test-dev", challenge=R/"visdrone_night/data/VisDrone2019-DET-test-challenge")
CONDITIONS = [("clean", None, 0)] + [(f"{c}_3", c, 3) for c in ("fog", "snow", "frost", "motion_blur", "contrast", "brightness")]
SEEDS = [1729, 2718, 31415]; SPLIT_SEED = 20261226; NEED = dict(dev_adapt=1000, confirm_adapt=1000, confirm_recovery=1000)
seq = lambda n: n.split("_")[0]

def annotate(text, image_id, start):
    """Ignored regions and classes without a COCO counterpart become a crowd box for every evaluated class (as in v1)."""
    out = []
    for line in text.split("\n"):
        f = [int(x) for x in line.strip().strip(",").split(",") if x != ""]
        if len(f) < 6 or f[2] <= 0 or f[3] <= 0: continue
        x, y, w, h, score, cat = f[:6]; coco = MAP.get(cat) if score == 1 else None
        for c in ([coco] if coco else NAMES):
            out.append(dict(id=start + len(out), image_id=image_id, category_id=c, bbox=[x, y, w, h], area=w*h, iscrowd=int(coco is None), ignore=int(coco is None)))
    return out

def main():
    if (F/"protocol.json").exists(): print("already frozen"); return
    rows = {}
    for split, base in (("train", 100001), ("val", 200001), ("test", 300001), ("challenge", 400001)):
        files = sorted((DIRS[split]/"images").glob("*.jpg")); rows[split] = []
        for i, f in enumerate(files):
            w, h = Image.open(f).size; rows[split].append(dict(id=base + i, file_name=f.name, width=w, height=h, split=split, sequence=seq(f.name)))
    assert [len(rows[k]) for k in ("train", "val", "test", "challenge")] == [6471, 548, 1610, 1580], {k: len(v) for k, v in rows.items()}
    S = {k: {r["sequence"] for r in v} for k, v in rows.items()}
    panel = [r for r in rows["test"] if r["sequence"] not in S["train"] | S["val"]]
    groups = defaultdict(list)
    for r in rows["train"]:
        if r["sequence"] not in S["val"] | S["test"]: groups[r["sequence"]].append(r)
    rng = random.Random(SPLIT_SEED); order = sorted(groups); rng.shuffle(order)
    pool = {k: [] for k in NEED}; source = []; T = ("dev_adapt", "confirm_adapt"); pool["confirm_recovery"] = rows["challenge"]   # official unlabeled set
    for s in order:                         # very long sequences go to source training; the rest fills the two adaptation pools in turn, then source
        k = min(T, key=lambda k: len(pool[k]))
        if len(pool[k]) < NEED[k] and len(groups[s]) <= 200: pool[k] += groups[s]
        else: source += groups[s]
    cat = {k: sorted(rng.sample(pool[k], n), key=lambda r: r["id"]) for k, n in NEED.items()}
    cat.update(source=source, dev_panel=rows["val"], confirm_panel=panel)
    ks = list(cat); used = {k: {r["sequence"] for r in cat[k]} for k in ks}
    assert all(not (used[a] & used[b]) for i, a in enumerate(ks) for b in ks[i+1:]), "sequence overlap"
    ann = {}
    for name, keys in (("annotations", ("dev_panel", "confirm_panel")), ("source_annotations", ("source",))):
        a = []
        for k in keys:
            for r in cat[k]: a += annotate((DIRS[r["split"]]/"annotations"/(Path(r["file_name"]).stem + ".txt")).read_text(), r["id"], len(a) + 1)
        ann[name] = dict(images=[r for k in keys for r in cat[k]], annotations=a, categories=[dict(id=k, name=v) for k, v in NAMES.items()])
    for p in ("recovery", "handoff"): cat[p + "_adapt"], cat[p + "_panel"] = cat["confirm_recovery"], cat["confirm_panel"]
    orders = {}
    for p, k in (("dev", "dev_adapt"), ("confirm", "confirm_adapt"), ("recovery", "confirm_recovery"), ("handoff", "confirm_recovery")):
        for s in SEEDS: ids = [r["id"] for r in cat[k]]; random.Random(s).shuffle(ids); orders[f"{p}|{s}"] = ids
    F.mkdir(exist_ok=True); w = lambda n, o: (F/n).write_text(json.dumps(o))
    w("images.json", cat); w("orders.json", orders); [w(n + ".json", o) for n, o in ann.items()]
    P = dict(identity_seed=20261223, model_seed=42, split_seed=SPLIT_SEED, order_seeds=SEEDS, batch=2, milestones=[0, 512, 1000], recovery_milestones=[0, 64, 256, 512],
        variants=dict(published=dict(gamma=128, foreground=1.0), gentle=dict(gamma=1024, foreground=1.0), gentle_image_only=dict(gamma=1024, foreground=0.0)),
        clean_coco=dict(imagecorruptions_version="1.1.2"), environment_conditions=[dict(name=n, corruption=c, severity=s, pixel_source="visdrone") for n, c, s in CONDITIONS])
    P["files"] = {n: hashlib.sha256((F/n).read_bytes()).hexdigest() for n in ("images.json", "orders.json", "annotations.json", "source_annotations.json")}
    w("protocol.json", P); print({k: (len(cat[k]), len({r["sequence"] for r in cat[k]})) for k in ks}, "| test images dropped (shared sequence):", 1610 - len(panel))
if __name__ == "__main__": main()
