"""Real day / real night split of VisDrone. Labels come from looking at contact sheets of every dark group (27 Dec); see WHOLE and MIXED. No image is altered."""
import hashlib, json, random, sys
from pathlib import Path
import numpy as np
from PIL import Image
import prepare as Q
V = Q.V; F = V/"frozen"; g = lambda n: n.split("_")[0]
WHOLE = dict(test="0000066 9999952 0000054 0000120 0000118 9999963 0000074 0000073", val="0000055 0000117 0000115 0000116",
    train="0000112 0000111 0000113 0000110 0000114 0000109 0000056 9999960 9999953 9999950 0000050 9999948 0000107 0000106 0000040 0000071 0000048 0000039 0000047 0000070 0000045 0000036 0000046 0000072 0000037 9999967 9999969 0000031",
    challenge="9999992 0000053 9999961 9999957 0000119 9999968 0000075")
MIXED = dict(test={"9999938": 57, "9999979": 57, "9999980": 57}, val={}, train={"9999981": 62, "9999945": 62, "9999962": 62, "9999942": 62, "9999987": 50, "9999998": 50}, challenge={"9999949": 62, "9999954": 62, "9999939": 62, "9999959": 50})   # median brightness below this = night
UNCLEAR = "0000104 0000105 0000063 0000328 0000030 0000042 0000043 0000028 0000064 9999979 9999996 9999949 9999954 9999995 9999962".split(); DAYFROM = {"9999939": 110, "9999943": 85}      # dusk, evening or floodlit: never used as day
def kind(s, name, b):
    k = g(name)
    if k in WHOLE[s].split() or b < MIXED[s].get(k, -1): return "night"
    return None if b < DAYFROM.get(k, 85 if k in MIXED[s] else 62) or k in UNCLEAR else "day"      # None = dusk or unclear, not used
def main():
    if (F/"protocol.json").exists(): print("already frozen"); return
    lum = {(s, n): b for s, n, _, b, *_ in json.loads((Q.REPO/"results/05_drone_images/main/night/lum.json").read_text())}; pool = {}
    for split, base in (("train", 100001), ("val", 200001), ("test", 300001), ("challenge", 400001)):
        last, scene = None, 0
        for i, f in enumerate(sorted((Q.DIRS[split]/"images").glob("*.jpg"))):
            im = Image.open(f); w, h = im.size; k = kind(split, f.name, lum[split, f.name])
            if split == "test":        # block = up to 20 neighbouring photos of one group; used only for the intervals
                if last is None or last[0] != (g(f.name), k) or last[1] == 20: scene += 1; last = ((g(f.name), k), 0)
                last = (last[0], last[1] + 1)
            pool.setdefault((split, k), []).append(dict(id=base + i, file_name=f.name, width=w, height=h, split=split, sequence=f"{g(f.name)}_{scene}" if split == "test" else g(f.name)))
    print({f"{a} {b}": len(v) for (a, b), v in pool.items()}, "| blocks night", len({r["sequence"] for r in pool["test", "night"]}), "day", len({r["sequence"] for r in pool["test", "day"]}))
    groups = lambda *ks: {g(r["file_name"]) for k in ks for r in pool.get(k, [])}
    assert not groups(("test", "night"), ("test", "day")) & groups(("train", "day"), ("train", "night"), ("challenge", "day"), ("challenge", "night")), "test group used elsewhere"
    rng = random.Random(20261227); pick = lambda v, n: sorted(rng.sample(v, n), key=lambda r: r["id"]); train_g = groups(("train", "day"))
    cat = dict(source=pool["train", "day"], night_adapt=pick(pool["train", "night"], 1000), day_adapt=pick(pool["challenge", "day"], 600), recovery_adapt=pick(pool["challenge", "night"], 400), night_panel=pool["test", "night"], day_panel=pool["test", "day"], day_query=[r for r in pool["val", "day"] if g(r["file_name"]) not in train_g])
    cat["handoff_adapt"], cat["recovery_panel"], cat["handoff_panel"] = cat["recovery_adapt"], cat["night_panel"], cat["night_panel"]; print({k: len(v) for k, v in cat.items()}); ann = {}
    for name, keys in (("annotations", ("night_panel", "day_panel")), ("source_annotations", ("source",))):
        a = []
        for k in keys:
            for r in cat[k]: a += Q.annotate((Q.DIRS[r["split"]]/"annotations"/(Path(r["file_name"]).stem + ".txt")).read_text(), r["id"], len(a) + 1)
        ann[name] = dict(images=[r for k in keys for r in cat[k]], annotations=a, categories=[dict(id=k, name=v) for k, v in Q.NAMES.items()])
    orders = {}
    for p in ("night", "day", "recovery", "handoff", "query"):
        for s in Q.SEEDS: ids = [r["id"] for r in cat["day_query" if p == "query" else p + "_adapt"]]; random.Random(s).shuffle(ids); orders[f"{p}|{s}"] = ids
    F.mkdir(exist_ok=True); w = lambda n, o: (F/n).write_text(json.dumps(o)); w("images.json", cat); w("orders.json", orders); [w(n + ".json", o) for n, o in ann.items()]
    P = json.loads((Q.REPO/"results/05_drone_images/main/frozen/protocol.json").read_text()); P.update(split_seed=20261227, milestones=[0, 256, 512, 1000], recovery_milestones=[0, 64, 256, 400], environment_conditions=P["environment_conditions"][:1])
    P["files"] = {n: hashlib.sha256((F/n).read_bytes()).hexdigest() for n in ("images.json", "orders.json", "annotations.json", "source_annotations.json")}; w("protocol.json", P)
main()
