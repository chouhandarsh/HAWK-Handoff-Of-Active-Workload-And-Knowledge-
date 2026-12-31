"""A detector trained on real DAY drone photos meets real FOG. python fog.py smoke | run | report"""
import sys
import numpy as np, study as S
M, SEEDS, RES, C = S.M, S.SEEDS, S.RES, "clean"; mean = S.mean; N = S.REPO/"results/06_real_conditions/night/raw/maturity"      # C: the photo is used exactly as it is
DONOR = dict(day="0600", night="1000")
X = lambda a, o, s: S.RAW/f"cross/{a}_on_{o}_{s}.json"
def run():
    import torch
    for s in SEEDS:
        S.adapt("fog", C, s); model = S.detector(); load = lambda p: torch.load(p, map_location="cpu", weights_only=True); cfg = M.configuration(S.BASE, 2, S.RAW/"source")
        for a, o, p in [("source", "day", None), ("fog", "day", S.folder("fog", C, s)/f"{S.MS[-1]:04d}_adapter.pth")] + [(a, "fog", N/a/C/"published"/str(s)/f"{e}_adapter.pth") for a, e in DONOR.items()]:
            if X(a, o, s).exists(): continue
            X(a, o, s).parent.mkdir(parents=True, exist_ok=True)
            if p: M.restore(model, load(p))
            M.write_json(X(a, o, s), M.inspect_predictions(model, S.Inputs(cfg, S.BASE, S.CAT[o + "_panel"], S.P), [r["id"] for r in S.CAT[o + "_panel"]], S.COND[C], 2))
        del model; S.say(f"fog order {s} done"); summary([x for x in SEEDS if X("night", "fog", x).exists()])
def summary(seeds):
    J = [(S.folder("fog", C, s)/f"{n:04d}_target.json", "fog") for s in seeds for n in S.MS] + [(X(a, o, s), o) for s in seeds for a, o in (("source", "day"), ("fog", "day"), ("day", "fog"), ("night", "fog"))]
    r = {str(j[0]): x["AP"] for j, x in zip(J, S.scores(J))}; out = {s: dict(fog=[r[str(S.folder("fog", C, s)/f"{n:04d}_target.json")] for n in S.MS], **{f"{a}_on_{o}": r[str(X(a, o, s))] for a, o in (("source", "day"), ("fog", "day"), ("day", "fog"), ("night", "fog"))}) for s in seeds}
    S.write(RES/"fog.json", out); print("FOG", out, flush=True)
def report():
    import analyze as A
    S.CAT["confirm_panel"] = S.CAT["fog_panel"]; src = A.evaluator(S.folder("fog", C, SEEDS[0])/"0000_target.json"); E = [A.evaluator(S.folder("fog", C, s)/f"{S.MS[-1]:04d}_target.json") for s in SEEDS]; n = len(src._ids); rng = np.random.default_rng(20261227)
    f = lambda p: float(mean([A.score(e, p) for e in E]) - A.score(src, p)); d = [f(list(rng.integers(0, n, n))) for _ in range(1000)]; lo, hi = np.percentile(d, [2.5, 97.5]); point = f(list(range(n)))
    model = S.detector(); K = {}; ni = S.read(S.REPO/"results/06_real_conditions/night/frozen/images.json"); no = S.read(S.REPO/"results/06_real_conditions/night/frozen/orders.json")
    for s in SEEDS:      # the paper's score, 32 unlabeled photos, nothing tuned
        g = lambda ids, rows: np.concatenate([v.double().numpy() for _, v in sorted(S.features(model, ids, C, rows).items())], 1); o = S.ORD["fog_adapt", s]
        D = dict(fog=g(o[:32], S.CAT["fog_adapt"]), night=g(no[f"night|{s}"][:32], ni["night_adapt"]), day=g(no[f"day|{s}"][:32], ni["day_adapt"])); q = g(o[-32:], S.CAT["fog_adapt"])
        def k_(a, b): m, v, w, x = a.mean(0), np.maximum(a.var(0), 1e-6), b.mean(0), np.maximum(b.var(0), 1e-6); return float(np.exp(-.25*np.sum(v/x + x/v - 2 + (m-w)**2*(1/v + 1/x))/a.shape[1]))
        K[s] = {a: k_(v, q) for a, v in D.items()}
    r = S.read(RES/"fog.json"); m = lambda f: mean([f(x) for x in r.values()]); g = [x["fog"][-1] - x["fog"][0] for x in r.values()]; S.write(RES/"fog_report.json", dict(point=point, low=lo, high=hi, score=K))
    L = ["# Real fog (HazyDet RDDTS), detector trained on real day photos", "", "No image was altered.", "", f"- fog photos ({n}): before {m(lambda x: x['fog'][0]):.2f}; gain at {S.MS[1:]}: " + ", ".join(f"{m(lambda x: x['fog'][i] - x['fog'][0]):+.2f}" for i in range(1, len(S.MS))) + f"; 95% interval [{lo:+.2f}, {hi:+.2f}]",
        f"- gain in each order: {', '.join(f'{x:+.2f}' for x in g)}; CONFIRMED: {'yes' if mean(g) >= 1 and min(g) > 0 and lo > 0 else 'no'}", f"- other knowledge used in fog: day {m(lambda x: x['day_on_fog'] - x['fog'][0]):+.2f}, night {m(lambda x: x['night_on_fog'] - x['fog'][0]):+.2f}", f"- fog knowledge used on day photos: {m(lambda x: x['fog_on_day'] - x['source_on_day']):+.2f} from {m(lambda x: x['source_on_day']):.2f}",
        f"- score picked the fog knowledge (against day and night) in {sum(max(k, key=k.get) == 'fog' for k in K.values())} of {len(K)}: {K}"]
    (S.V/"FOG_RESULTS.md").write_text("\n".join(L) + "\n"); print("\n".join(L), flush=True)
def smoke():
    global RES
    S.RAW = M.RAW = S.V/"smoke_raw"; RES = S.RES = S.V/"smoke_results"; RES.mkdir(exist_ok=True); S.MS = (0, 8, 16); SEEDS[:] = [1729]
    for k in ("fog_panel", "day_panel"): S.CAT[k] = S.CAT[k][:12]
    run(); report(); (S.V/"FOG_RESULTS.md").rename(S.V/"smoke_results/FOG_RESULTS.md"); print("FOG SMOKE OK", flush=True)
if __name__ == "__main__": M.initialize_imports(S.BASE); RES.mkdir(exist_ok=True); globals()[sys.argv[1]]()
