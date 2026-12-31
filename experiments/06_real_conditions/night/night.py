"""A detector trained on real DAY drone photos meets real NIGHT photos. python night.py smoke | run | report"""
import sys, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import numpy as np, study as S
M, SEEDS, RES = S.M, S.SEEDS, S.RES; mean = S.mean; C = "clean"; KINDS = ("night", "day")      # C: the photo is used exactly as it is
def ms(k): return S.MS[:-1] + (min(S.MS[-1], 600),) if k == "day" else S.MS      # 600 day photos are available
def end(k): return f"{ms(k)[-1]:04d}"
def cross(k, o, s): return S.RAW/f"cross/{k}_on_{o}_{s}.json"
def run():
    import torch
    for s in SEEDS:
        for k in KINDS: S.adapt(k, C, s, ms(k))
        model = S.detector(); load = lambda k: torch.load(S.folder(k, C, s)/f"{end(k)}_adapter.pth", map_location="cpu", weights_only=True)
        for k, o in (KINDS, KINDS[::-1]):
            if not cross(k, o, s).exists():
                cross(k, o, s).parent.mkdir(parents=True, exist_ok=True); M.restore(model, load(k)); cfg = M.configuration(S.BASE, 2, S.RAW/"source")
                M.write_json(cross(k, o, s), M.inspect_predictions(model, S.Inputs(cfg, S.BASE, S.CAT[o + "_panel"], S.P), [r["id"] for r in S.CAT[o + "_panel"]], S.COND[C], 2))
        del model; S.adapt("recovery", C, s, S.RMS); build, start, p = M.build, M.panel_at_start, load("night")
        def with_payload(*a, **k): m, o = build(*a, **k); M.restore(m, p); return m, o
        M.build = with_payload; M.panel_at_start = lambda m, i, pn, st, cfg, *a: M.inspect_predictions(m, i, pn, st, cfg.SOLVER.IMS_PER_BATCH_TEST)
        try: S.adapt("handoff", C, s, S.RMS)
        finally: M.build, M.panel_at_start = build, start
        S.say(f"night study order {s} done")
        summary([x for x in SEEDS if (S.folder("handoff", C, x)/"complete.json").exists()])
    if not (RES/"night_score.json").exists():      # the paper's score, 32 unlabeled photos, nothing tuned
        model = S.detector(); K = {}
        for s in SEEDS:
            f = lambda key, cat: np.concatenate([v.double().numpy() for _, v in sorted(S.features(model, S.ORD[key + "_adapt", s][:32], C, S.CAT[cat]).items())], 1); D = {k: f(k, k + "_adapt") for k in KINDS}; Q = dict(night=f("recovery", "recovery_adapt"), day=f("query", "day_query"))
            def k_(a, b): m, v, n, w = a.mean(0), np.maximum(a.var(0), 1e-6), b.mean(0), np.maximum(b.var(0), 1e-6); return float(np.exp(-.25*np.sum(v/w + w/v - 2 + (m-n)**2*(1/v + 1/w))/a.shape[1]))
            K[s] = {f"{a}|{b}": k_(D[a], Q[b]) for a in KINDS for b in KINDS}
        S.write(RES/"night_score.json", K); print("score", K, flush=True)
def summary(seeds):
    jobs = [(S.folder(k, C, s)/f"{n:04d}_target.json", k) for s in seeds for k in KINDS for n in ms(k)] + [(cross(k, o, s), o) for s in seeds for k, o in (KINDS, KINDS[::-1])] + [(S.folder(p, C, s)/f"{n:04d}_target.json", p) for s in seeds for p in ("recovery", "handoff") for n in S.RMS]
    r = dict(zip([str(j[0]) for j in jobs], [x["AP"] for x in S.scores(jobs)])); a = lambda p: r[str(p)]
    out = {s: dict(**{k: [a(S.folder(k, C, s)/f"{n:04d}_target.json") for n in ms(k)] for k in KINDS}, night_on_day=a(cross("night", "day", s)), day_on_night=a(cross("day", "night", s)), **{p: [a(S.folder(p, C, s)/f"{n:04d}_target.json") for n in S.RMS] for p in ("recovery", "handoff")}) for s in seeds}
    S.write(RES/"night.json", out); print("NIGHT", out, flush=True)
def interval(k, draws=1000):
    import analyze as A
    S.CAT["confirm_panel"] = S.CAT[k + "_panel"]; src = A.evaluator(S.folder(k, C, SEEDS[0])/"0000_target.json"); E = [A.evaluator(S.folder(k, C, s)/f"{end(k)}_target.json") for s in SEEDS]; q = {r["id"]: r["sequence"] for r in S.CAT[k + "_panel"]}; g = {}
    for i, x in enumerate(src._ids): g.setdefault(q[x], []).append(i)
    names = sorted(g); rng = np.random.default_rng(20261227); f = lambda p: float(mean([A.score(e, p) for e in E]) - A.score(src, p)); d = [f([i for j in rng.choice(len(names), len(names)) for i in g[names[j]]]) for _ in range(draws)]
    return k, dict(point=f(list(range(len(src._ids)))), low=float(np.percentile(d, 2.5)), high=float(np.percentile(d, 97.5)), blocks=len(names))
def report():
    if not (RES/"night_intervals.json").exists():
        with ProcessPoolExecutor(2, mp_context=mp.get_context("spawn")) as p: S.write(RES/"night_intervals.json", dict(p.map(interval, KINDS)))
    r, ci, K = S.read(RES/"night.json"), S.read(RES/"night_intervals.json"), S.read(RES/"night_score.json"); m = lambda f: mean([f(x) for x in r.values()]); g = [x["night"][-1] - x["night"][0] for x in r.values()]; i = ci["night"]
    L = ["# Real night: detector trained on real day photos", "", "No image was altered.", ""] + [f"- {k} photos ({len(S.CAT[k + '_panel'])}, {ci[k]['blocks']} blocks): before {m(lambda x: x[k][0]):.2f}; gain at {ms(k)[1:]}: " + ", ".join(f"{m(lambda x: x[k][n] - x[k][0]):+.2f}" for n in range(1, len(S.MS))) + f"; 95% interval [{ci[k]['low']:+.2f}, {ci[k]['high']:+.2f}]" for k in KINDS]
    L += [f"- night gain in each order: {', '.join(f'{x:+.2f}' for x in g)}; CONFIRMED: {'yes' if mean(g) >= 1 and min(g) > 0 and i['low'] > 0 else 'no'}", f"- wrong knowledge: night on day {m(lambda x: x['night_on_day'] - x['day'][0]):+.2f}, day on night {m(lambda x: x['day_on_night'] - x['night'][0]):+.2f}"]
    L += [f"- new drone at night after {n} photos: from zero {m(lambda x: x['recovery'][j]):.2f}, handoff {m(lambda x: x['handoff'][j]):.2f}" for j, n in enumerate(S.RMS)] + [f"- score picked the matching knowledge in {sum(max(KINDS, key=lambda a: k[f'{a}|{b}']) == b for k in K.values() for b in KINDS)} of {2*len(K)}"]
    (S.V/"NIGHT_RESULTS.md").write_text("\n".join(L) + "\n"); print("\n".join(L), flush=True)
def smoke():
    global RES
    S.WEIGHTS, S.STATS = S.REPO/"results/05_drone_images/main/source.pth", S.REPO/"results/05_drone_images/main/source_stats.pt"; S.RAW = M.RAW = S.V/"smoke_raw"; RES = S.RES = S.V/"smoke_results"; S.MS, S.RMS = (0, 8, 16), (0, 8); SEEDS[:] = [1729]
    for k in ("night", "day", "recovery", "handoff"): S.CAT[k + "_panel"] = S.CAT[k + "_panel"][:24]
    run(); print("NIGHT SMOKE OK", flush=True)
if __name__ == "__main__": M.initialize_imports(S.BASE); RES.mkdir(exist_ok=True); globals()[sys.argv[1]]()
