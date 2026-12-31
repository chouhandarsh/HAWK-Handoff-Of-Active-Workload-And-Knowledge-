"""Write RESULTS.md from saved files only. Runs after every stage; parts that are not finished yet are left out."""
import contextlib, io, multiprocessing as mp, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import study as S
RES, NAMES, SYN, SEEDS = S.RES, S.NAMES, S.SYN, S.SEEDS; label = lambda c: "natural" if c == "clean" else c.removesuffix("_3").replace("_", " "); mean = S.mean
def evaluator(preds):
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval
    ids = {r["id"] for r in S.CAT["confirm_panel"]}
    with contextlib.redirect_stdout(io.StringIO()):
        gt = COCO(); gt.dataset = dict(images=[r for r in S.GT["images"] if r["id"] in ids], annotations=[a for a in S.GT["annotations"] if a["image_id"] in ids], categories=S.GT["categories"]); gt.createIndex()
        ev = COCOeval(gt, gt.loadRes([p for p in S.read(preds) if p["category_id"] in S.KEEP]), "bbox"); ev.params.areaRng = ev.params.areaRng[:1]; ev.params.areaRngLbl = ["all"]; ev.params.maxDets = [100]; ev.evaluate()
    ev._ids = list(ev.params.imgIds); ev._full = list(ev.evalImgs); return ev
def score(ev, pick):
    n = len(ev._ids); ev.evalImgs = [ev._full[k*n + i] for k in range(len(ev.params.catIds)) for i in pick]; ev.params.imgIds = list(range(len(pick))); ev._paramsEval.imgIds = list(range(len(pick)))
    with contextlib.redirect_stdout(io.StringIO()): ev.accumulate()
    x = ev.eval["precision"]; return 100*x[x > -1].mean()
def interval(c, draws=300):
    S.choose(); evs = [(evaluator(S.folder("confirm", c, s)/"0000_target.json"), evaluator(S.folder("confirm", c, s)/"1000_target.json")) for s in SEEDS]
    seq = {r["id"]: r["sequence"] for r in S.CAT["confirm_panel"]}; ids = evs[0][0]._ids; g = {}
    for i, x in enumerate(ids): g.setdefault(seq[x], []).append(i)
    names = sorted(g); rng = np.random.default_rng(20261226); src = evs[0][0]; gain = lambda pick: mean([score(b, pick) for _, b in evs]) - score(src, pick)
    point = gain(list(range(len(ids)))); d = [gain([i for k in rng.choice(len(names), len(names)) for i in g[names[k]]]) for _ in range(draws)]; lo, hi = np.percentile(d, [2.5, 97.5])
    return c, dict(point=float(point), low=float(lo), high=float(hi), sequences=len(names), draws=draws)
def table(head, rows): return ["| " + " | ".join(head) + " |", "|" + "---|"*len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]
def main():
    L = ["# VisDrone v2: detector trained on drone images", "", f"Written {time.strftime('%F %T')} from saved files. Weather conditions are synthetic (severity 3). Natural = unmodified drone images.", ""]
    if not (RES/"development.json").exists(): return
    d = S.read(RES/"development.json"); S.choose()
    L += ["## 1. Development (548 VisDrone val images, one order): gain after 1,000 images", ""] + table(["Setting", "Average of 6"] + [label(c) for c in NAMES], [[v + (" (chosen)" if v == d["chosen"] else ""), f"{d['average'][v]:+.2f}"] + [f"{d['gains'][v][c]['G1000']:+.2f}" for c in NAMES] for v in d["gains"]])
    items = [(c, s, S.CURRENT[0]) for c in NAMES for s in SEEDS]
    if all((S.folder("confirm", c, s)/"complete.json").exists() for c, s, _ in items):
        a = S.curves("confirm", items, S.MS)
        if not (RES/"intervals.json").exists():
            with ProcessPoolExecutor(3, mp_context=mp.get_context("spawn")) as pool: S.write(RES/"intervals.json", dict(pool.map(interval, NAMES)))
        ci = S.read(RES/"intervals.json"); rows = []
        for c in NAMES:
            v = [a[c, s, S.CURRENT[0]] for s in SEEDS]; g = [x[2]-x[0] for x in v]; i = ci[c]; assert abs(i["point"]-mean(g)) < .02, (c, i, g)
            rows.append([label(c), f"{v[0][0]:.2f}", f"{mean([x[1]-x[0] for x in v]):+.2f}", f"{mean(g):+.2f}", f"[{i['low']:+.2f}, {i['high']:+.2f}]", ", ".join(f"{x:+.2f}" for x in g), "yes" if mean(g) >= 1 and min(g) > 0 and i["low"] > 0 else "no"])
        L += [f"## 2. Held-out test ({len(S.CAT['confirm_panel'])} VisDrone test-dev images, 3 orders)", ""] + table(["Condition", "Before (AP)", "Gain at 512", "Gain at 1,000", "95% interval", "Each order", "CONFIRMED"], rows)
    if (RES/"identification.json").exists():
        r = S.read(RES/"identification.json"); L += ["## 3. Identifying the condition (7 choices, chance 14.3%)", ""] + table(["Images seen", "Correct"], [[n, f"{x['accuracy']:.1f}%"] for n, x in r["windows"].items()])
        w = r["windows"]["16"]["confusion"]; L += ["With 16 images, true condition -> what it was called:", ""] + ["- " + label(c) + ": " + ", ".join(f"{label(k)} {n/3:.0f}%" for k, n in sorted(t.items(), key=lambda x: -x[1])) for c, t in w.items()] + [""]
    ab = {s: S.read(RES/f"ab_{s}.json") for s in SEEDS if (RES/f"ab_{s}.json").exists()}
    if ab:
        m = {k: mean([x[k] for x in ab.values()]) for k in next(iter(ab.values()))}; pick = S.read(RES/"identification.json")["chosen_from_first_16"]; rows = []
        for c in NAMES: wrong = [m[f"{o}|{c}"] for o in NAMES if o != c]; rows.append([label(c), "0.00", f"{m[f'{c}|{c}']:+.2f}", f"{mean(wrong):+.2f}", f"{min(wrong):+.2f}", f"{m[f'clean|{c}']:+.2f}", f"{mean([x[pick[f'{c}|{s}'] + '|' + c] for s, x in ab.items()]):+.2f}"])
        L += [f"## 4. A/B test of handed-over knowledge: AP gain on arrival ({len(ab)} of 3 orders)", ""] + table(["Condition", "No handoff", "Right knowledge", "Wrong knowledge (average)", "Wrong (worst)", "Natural adapter", "Chosen automatically"], rows)
        L += ["Full table (rows: where the knowledge was learned; columns: where it is used):", ""] + table(["Learned in"] + [label(c) for c in NAMES], [[label(a)] + [f"{m[f'{a}|{c}']:+.2f}" for c in NAMES] for a in NAMES])
    h = {s: S.read(RES/f"handoff_{s}.json") for s in SEEDS if (RES/f"handoff_{s}.json").exists()}
    if h:
        L += [f"## 5. Handoff against cold start: AP on the same images ({len(h)} of 3 orders)", ""]
        L += table(["Condition", "Arm"] + [f"{n} new images" for n in S.RMS], [[label(c), arm] + [f"{mean([x[c][k][i] for x in h.values()]):.2f}" for i in range(len(S.RMS))] for c in d["handoff"] for k, arm in (("cold", "cold start"), ("transfer", "handoff"))])
    elif not d["handoff"]: L += ["## 5. Handoff", "", "No synthetic condition reached +1.0 in development, so this stage is skipped (rule fixed in advance).", ""]
    (S.V/"RESULTS.md").write_text("\n".join(L) + "\n"); print("RESULTS.md written", flush=True)
if __name__ == "__main__": main()
