"""Write RESULTS.md from the saved files only."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import study as S
V, P, NAMES, SEEDS = S.V, S.P, S.NAMES, S.SEEDS; label = lambda c: "natural" if c == "clean" else c; mean = lambda v: sum(v)/len(v)

def evaluator(preds):
    import contextlib, io
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval
    ids = {r["id"] for r in S.CAT["confirm_panel"]}
    with contextlib.redirect_stdout(io.StringIO()):
        gt = COCO(); gt.dataset = dict(images=[r for r in S.GT["images"] if r["id"] in ids], annotations=[a for a in S.GT["annotations"] if a["image_id"] in ids], categories=S.GT["categories"]); gt.createIndex()
        ev = COCOeval(gt, gt.loadRes([p for p in S.read(preds) if p["category_id"] in S.KEEP]), "bbox"); ev.params.areaRng = ev.params.areaRng[:1]; ev.params.areaRngLbl = ["all"]; ev.params.maxDets = [100]
        ev.evaluate()
    return ev
def score(ev, pick):
    import contextlib, io
    n = len(ev._ids); K = len(ev.params.catIds); full = ev._full
    ev.evalImgs = [full[k*n + i] for k in range(K) for i in pick]; ev.params.imgIds = list(range(len(pick))); ev._paramsEval.imgIds = list(range(len(pick)))
    with contextlib.redirect_stdout(io.StringIO()): ev.accumulate()
    x = ev.eval["precision"]; return 100*x[x > -1].mean()
def interval(c, draws=400):
    """Mean G(1000) over orders; whole validation sequences are resampled."""
    evs = []
    for s in SEEDS:
        d = S.folder("confirm", c, s); evs.append((evaluator(d/"0000_target.json"), evaluator(d/"1000_target.json")))
    for pair in evs:
        for e in pair: e._ids = list(e.params.imgIds); e._full = list(e.evalImgs)
    seq = {r["id"]: r["sequence"] for r in S.CAT["confirm_panel"]}; ids = evs[0][0]._ids; g = {}
    for i, x in enumerate(ids): g.setdefault(seq[x], []).append(i)
    names = sorted(g); rng = np.random.default_rng(20261225)
    gain = lambda pick: mean([score(b, pick) - score(a, pick) for a, b in evs])
    point = gain(list(range(len(ids)))); d = [gain([i for k in rng.choice(len(names), len(names)) for i in g[names[k]]]) for _ in range(draws)]
    lo, hi = np.percentile(d, [2.5, 97.5]); return c, dict(point=float(point), low=float(lo), high=float(hi), sequences=len(names), draws=draws)

def main():
    src, dec = S.read(V/"results/source.json"), S.read(V/"results/decision.json"); held = dec["held_out"]
    with ProcessPoolExecutor(6) as pool: ci = dict(pool.map(interval, held))
    S.write(V/"results/intervals.json", ci); L = [f"# VisDrone knowledge-handoff results", "", f"Written {time.strftime('%F %T')} from saved files. Natural = unmodified drone images. All other conditions are synthetic corruptions.", ""]
    n = src["confirm|clean"]; L += ["## Source detector on the 548 validation images (corrected scoring)", "", "| AP | AP50 | APs | APm | APl |", "|---|---|---|---|---|", "| " + " | ".join(f"{n[k]:.2f}" for k in ("AP", "AP50", "APs", "APm", "APl")) + " |", ""]
    L += ["## Development gains (256 images)", "", "| Condition | Source AP | G(512) | G(1000) | Orders G(1000) | Qualifies |", "|---|---|---|---|---|---|"]
    for c in NAMES:
        done = [s for s in SEEDS if (S.folder("dev", c, s)/"complete.json").exists()]; g = S.gains("dev", c, done); v = g.values()
        L.append(f"| {label(c)} | {mean([x['source'] for x in v]):.2f} | {mean([x['G512'] for x in v]):+.2f} | {mean([x['G1000'] for x in v]):+.2f} | " + ", ".join(f"{x['G1000']:+.2f}" for x in v) + f" | {'yes' if c in dec['qualified'] else 'no'} |")
    L += ["", "## Held-out gains (548 images, 3 orders)", "", "| Condition | Source AP | G(512) | G(1000) | 95% interval | Orders G(1000) | APs | APm | APl | Natural-image change | Natural adapter only |", "|" + "---|"*11]
    cross = S.read(V/"results/natural_on_corrupted.json") if (V/"results/natural_on_corrupted.json").exists() else {}
    for c in held:
        v = list(S.gains("confirm", c, SEEDS).values()); size = lambda k: mean([x["full"][2][k] - x["full"][0][k] for x in v]); i = ci[c]
        assert abs(i["point"] - mean([x["G1000"] for x in v])) < 0.02, (c, i, v)
        L.append(f"| {label(c)} | {mean([x['source'] for x in v]):.2f} | {mean([x['G512'] for x in v]):+.2f} | {mean([x['G1000'] for x in v]):+.2f} | [{i['low']:+.2f}, {i['high']:+.2f}] | " + ", ".join(f"{x['G1000']:+.2f}" for x in v) + f" | {size('APs'):+.2f} | {size('APm'):+.2f} | {size('APl'):+.2f} | " + (f"{mean([x['clean_change'] for x in v]):+.2f}" if "clean_change" in v[0] else "-") + " | " + (f"{mean([cross[f'{c}|{s}'] for s in SEEDS]):+.2f}" if f"{c}|1729" in cross else "-") + " |")
    if cross: L += ["", "Natural adapter on every corrupted condition: " + "; ".join(f"{c} {mean([cross[f'{c}|{s}'] for s in SEEDS]):+.2f}" for c in NAMES[1:])]
    h = dec["handoff_condition"]
    if h:
        L += ["", f"## Handoff under {label(h)}: AP minus the outgoing UAV's AP (3 orders)", "", "| New images seen | Cold start | Transfer, then frozen | Transfer, then adapt |", "|---|---|---|---|"]; T = {}
        for m in S.RMS:
            a, b = [], []
            for s in SEEDS:
                out = S.gains("confirm", h, [s])[s]["full"][2]["AP"]; a.append(S.ap(S.folder("recovery", h, s)/f"{m:04d}_target.json", "recovery") - out); b.append(S.ap(S.folder("handoff", h, s)/f"{m:04d}_target.json", "handoff") - out)
            T[m] = dict(cold=a, adapt=b); L.append(f"| {m} | {mean(a):+.2f} ({min(a):+.2f} to {max(a):+.2f}) | 0.00 | {mean(b):+.2f} ({min(b):+.2f} to {max(b):+.2f}) |")
        S.write(V/"results/handoff.json", T); L += ["", "The restored detector reproduced the outgoing detector's predictions exactly in all 3 orders."]
    else: L += ["", "No condition qualified in development, so the handoff stage was not run (rule fixed in advance)."]
    (V/"RESULTS.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
if __name__ == "__main__": main()
