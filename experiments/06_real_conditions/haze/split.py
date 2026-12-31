"""Real fog: the 600 real hazy photos of HazyDet (RDDTS), official 400 / 200 split. No image is altered."""
import hashlib, json, random, sys, zipfile
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/06_real_conditions/haze"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); F = V/"frozen"; D = R/"fog_downloads/rddts"; X = R/"rddts/images"; N = REPO/"results/06_real_conditions/night"; SEEDS = [1729, 2718, 31415]
def main():
    if (F/"protocol.json").exists(): print("already frozen"); return
    z = zipfile.ZipFile(D/"RDDTS.zip"); X.mkdir(parents=True, exist_ok=True)
    for i in z.namelist():
        if i.startswith("RDDTS/images/") and i.endswith(".jpg"): (X/Path(i).name).write_bytes(z.read(i))
    w = zipfile.ZipFile(D/"real_world.zip"); cat, ann = {}, []; coco = {"car": 3, "bus": 6, "truck": 8}
    for key, f, base in (("fog_adapt", "real_world/train_real.json", 600001), ("fog_panel", "real_world/test_real.json", 700001)):
        j = json.loads(w.read(f)); names = {c["id"]: coco[c["name"]] for c in j["categories"]}; new = {}; cat[key] = []
        for k, i in enumerate(sorted(j["images"], key=lambda i: i["file_name"])):
            name = Path(i["file_name"]).name; W, H = Image.open(X/name).size; assert {W, H} == {i["width"], i["height"]}, (name, W, H, i)      # 20 entries list width and height swapped; the photo size is used and the boxes fit it
            new[i["id"]] = base + k; cat[key].append(dict(id=base + k, file_name=name, width=W, height=H, split="rddts", sequence=name))
        if key == "fog_panel":
            for a in j["annotations"]: x = a["bbox"]; ann.append(dict(id=len(ann) + 1, image_id=new[a["image_id"]], category_id=names[a["category_id"]], bbox=x, area=x[2]*x[3], iscrowd=0, ignore=0))
    assert not {r["file_name"] for r in cat["fog_adapt"]} & {r["file_name"] for r in cat["fog_panel"]}
    h = lambda r: hashlib.sha256((X/r["file_name"]).read_bytes()).hexdigest(); assert not {h(r) for r in cat["fog_adapt"]} & {h(r) for r in cat["fog_panel"]}, "same photo in both parts"
    n = json.loads((N/"frozen/images.json").read_text()); cat["day_panel"] = n["day_panel"]; G = json.loads((N/"frozen/annotations.json").read_text()); ids = {r["id"] for r in cat["day_panel"]}
    for a in G["annotations"]:
        if a["image_id"] in ids and a["category_id"] in (3, 6, 8): ann.append({**a, "id": len(ann) + 1})
    orders = {}
    for s in SEEDS: o = [r["id"] for r in cat["fog_adapt"]]; random.Random(s).shuffle(o); orders[f"fog|{s}"] = o
    F.mkdir(exist_ok=True); out = lambda n, o: (F/n).write_text(json.dumps(o)); out("images.json", cat); out("orders.json", orders); out("annotations.json", dict(images=cat["fog_panel"] + cat["day_panel"], annotations=ann, categories=[dict(id=3, name="car"), dict(id=6, name="bus"), dict(id=8, name="truck")]))
    P = json.loads((N/"frozen/protocol.json").read_text()); P.update(milestones=[0, 128, 256, 400]); P["files"] = {n: hashlib.sha256((F/n).read_bytes()).hexdigest() for n in ("images.json", "orders.json", "annotations.json")}; out("protocol.json", P); print({k: len(v) for k, v in cat.items()}, len(ann))
main()
