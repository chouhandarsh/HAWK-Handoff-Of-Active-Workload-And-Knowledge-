"""Real fog drone videos of UAVDT, official attributes and official train / test videos. No image is altered."""
import hashlib, io, json, random, sys, zipfile
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/06_real_conditions/fog_videos"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); F = V/"frozen"; D = R/"fog_downloads/uavdt"; X = R/"uavdt/images"; N = REPO/"results/06_real_conditions/night"; SEEDS = [1729, 2718, 31415]; CL = {1: 3, 2: 8, 3: 6}      # car, truck, bus
def main():
    if (F/"protocol.json").exists(): print("already frozen"); return
    A = zipfile.ZipFile(D/"M_attr.zip"); kind, part = {}, {}
    for i in A.namelist():
        if i.endswith("_attr.txt"):
            v = [int(x) for x in A.read(i).decode().replace(",", " ").split()]; s = Path(i).name[:5]; assert sum(v[:3]) == 1; kind[s] = ("day", "night", "fog")[v[:3].index(1)]; part[s] = i.split("/")[-2]
    I = zipfile.ZipFile(D/"images.zip"); G = zipfile.ZipFile(D/"labels.zip"); fr = {}
    for i in I.namelist():
        if i.lower().endswith(".jpg"): fr.setdefault(Path(i).parent.name, []).append(i)
    assert set(kind) <= set(fr), set(kind) - set(fr); [v.sort() for v in fr.values()]; get = lambda k, p: sorted(s for s in kind if kind[s] == k and part[s] == p)
    ft, dt = get("fog", "train"), get("day", "train"); rec = ["M1005", "M1008"]; query = [s for s in dt if s.startswith("M13")]
    pools = dict(fog_adapt=([s for s in ft if s not in rec], 1000), recovery_adapt=(rec, 400), day_adapt=([s for s in dt if s not in query], 1000), day_query=(query, 100), fog_panel=(get("fog", "test"), None), day_panel=(get("day", "test"), None)); print({k: v[0] for k, v in pools.items()})
    X.mkdir(parents=True, exist_ok=True); cat, ann, n = {}, [], 600000
    for key, (vids, m) in pools.items():
        fs = [(s, k + 1, f) for s in vids for k, f in enumerate(fr[s])]
        if m: fs = [fs[int(j*len(fs)/m)] for j in range(m)]                               # evenly spaced frames
        else: step = 4 if key == "fog_panel" else 28; fs = [x for x in fs if (x[1] - 1) % step == 0]
        cat[key] = []; gt = {}
        if not m:
            for s in vids:
                for t, ig in (("gt_whole", 0), ("gt_ignore", 1)):
                    for l in G.read(f"UAV-benchmark-MOTD_v1.0/GT/{s}_{t}.txt").decode().split(): q = [int(float(x)) for x in l.split(",")]; gt.setdefault((s, q[0]), []).append((q[2:6], None if ig else CL[q[8]]))
        for s, k, f in fs:
            n += 1; b = I.read(f); W, H = Image.open(io.BytesIO(b)).size; name = f"{s}_{k:06d}.jpg"; assert int("".join(c for c in Path(f).stem if c.isdigit())) == k, f; (X/name).write_bytes(b)
            cat[key].append(dict(id=n, file_name=name, width=W, height=H, split="uavdt", sequence=f"{s}_{(k-1)//100 if key == 'fog_panel' else (k-1)//400}"))
            for box, c in gt.get((s, k), []):
                for c1 in ([c] if c else (3, 6, 8)): ann.append(dict(id=len(ann) + 1, image_id=n, category_id=c1, bbox=box, area=box[2]*box[3], iscrowd=int(c is None), ignore=int(c is None)))
    v = {k: {r["file_name"][:5] for r in c} for k, c in cat.items()}; ks = list(v); assert all(not v[a] & v[b] for i, a in enumerate(ks) for b in ks[i+1:]), "video used twice"
    cat["handoff_adapt"], cat["recovery_panel"], cat["handoff_panel"] = cat["recovery_adapt"], cat["fog_panel"], cat["fog_panel"]; orders = {}
    for p in ("fog", "day", "recovery", "handoff", "query"):
        for s in SEEDS: o = [r["id"] for r in cat["day_query" if p == "query" else p + "_adapt"]]; random.Random(s).shuffle(o); orders[f"{p}|{s}"] = o
    F.mkdir(exist_ok=True); out = lambda n, o: (F/n).write_text(json.dumps(o)); out("images.json", cat); out("orders.json", orders); out("annotations.json", dict(images=cat["fog_panel"] + cat["day_panel"], annotations=ann, categories=[dict(id=3, name="car"), dict(id=6, name="bus"), dict(id=8, name="truck")]))
    P = json.loads((N/"frozen/protocol.json").read_text()); P["files"] = {n: hashlib.sha256((F/n).read_bytes()).hexdigest() for n in ("images.json", "orders.json", "annotations.json")}; out("protocol.json", P); print({k: (len(c), len({r["sequence"] for r in c})) for k, c in cat.items()}, len(ann))
main()
