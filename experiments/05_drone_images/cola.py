"""HAWK (pick one checkpoint) against CoLA (mix all of them) on the drone conditions. Rules: COLA_PREREGISTRATION.md
CoLA follows its official code (tta_library/cola.py), moved from LayerNorm weights to this detector's adapters.
python cola.py smoke | tune | arrival | learned | withheld | report      Finished work is skipped."""
import math, shutil, sys, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import numpy as np, study as S
M, NAMES, SEEDS, RAW, RES = S.M, S.NAMES, S.SEEDS, S.RAW, S.RES; mean = S.mean; TS = (5., 2., 1., .5); OUT = RAW/"cola"
for k in ("panel", "adapt"): S.CAT["cola_" + k] = S.CAT["handoff_" + k]
for s in SEEDS: S.ORD["cola_adapt", s] = S.ORD["handoff_adapt", s]
def weights(dist, T):
    """CoLA forward-only agents: softmax of 1/(distance + 1e-4)/T over the stored domains. T = None is a plain average."""
    if T is None: return {k: 1/len(dist) for k in dist}
    a = {k: 1/(d + 1e-4)/T for k, d in dist.items()}; m = max(a.values()); e = {k: math.exp(v - m) for k, v in a.items()}; return {k: v/sum(e.values()) for k, v in e.items()}
def distances(seed): 
    """CoLA's distance equals -2 ln K for HAWK's descriptor, so both methods see exactly the same information."""
    K = S.read(RES/"hawk_score.json")[str(seed)]; return {c: {a: -2*math.log(K[f"{a}|{c}"]) for a in NAMES} for c in NAMES}
def mix(src, lib, w): return {k: src[k] + sum(w[a]*(lib[a][k] - src[k]) for a in w) for k in src}
def predict(model, panel, c, out, n=None):
    if out.exists(): return
    out.parent.mkdir(parents=True, exist_ok=True); cfg = M.configuration(S.BASE, 2, RAW/"source"); rows = S.CAT[panel]
    M.write_json(out, M.inspect_predictions(model, S.Inputs(cfg, S.BASE, rows, S.P), [r["id"] for r in rows][:n], S.COND[c], 2))
def tuned(): return S.read(RES/"cola_tune.json")["chosen"]
def tune():
    """Temperature chosen on development images only (548 val images, order 1729)."""
    import torch
    if (RES/"cola_tune.json").exists(): return
    model = S.detector(); src = M.adapter_state(model); lib = {c: torch.load(S.folder("dev", c, 1729)/"1000_adapter.pth", map_location="cpu", weights_only=True) for c in NAMES}
    f = lambda key, ids, c: np.concatenate([v.double().numpy() for k, v in sorted(S.features(model, ids, c, S.CAT[key]).items())], 1)
    D = {c: f("dev_adapt", S.ORD["dev_adapt", 1729][:32], c) for c in NAMES}; pick = [r["id"] for r in S.CAT["dev_panel"]]; pick = pick[::len(pick)//32][:32]; Q = {c: f("dev_panel", pick, c) for c in NAMES}
    def dist(a, b): m, v, n, w = a.mean(0), np.maximum(a.var(0), 1e-6), b.mean(0), np.maximum(b.var(0), 1e-6); return float(np.mean(v/w + w/v - 2 + (m-n)**2*(1/v + 1/w))/2)
    d = {c: {a: dist(D[a], Q[c]) for a in NAMES} for c in NAMES}; jobs = []
    for T in TS:
        for c in NAMES: p = OUT/f"dev/T{T}/{c}.json"; jobs.append((p, "dev")); p.exists() or (M.restore(model, mix(src, lib, weights(d[c], T))), predict(model, "dev_panel", c, p))
    r = [x["AP"] for x in S.scores(jobs)]; avg = {T: mean(r[i*len(NAMES):(i+1)*len(NAMES)]) for i, T in enumerate(TS)}; best = max(avg, key=avg.get)
    S.write(RES/"cola_tune.json", dict(average_ap=avg, chosen=best)); S.say(f"CoLA temperature: {best} from {avg}")
def arms(): return {"cola5": 5., **({"colaT": tuned()} if tuned() != 5 else {}), "average": None}
def evaluate(tag, leave):
    model = S.detector(); src = M.adapter_state(model)
    for s in SEEDS:
        lib = {a: S.payload(a, s) for a in NAMES}; d = distances(s)
        for arm, T in arms().items():
            for c in NAMES:
                p = OUT/f"{tag}/{arm}/{s}/{c}.json"
                if not p.exists(): M.restore(model, mix(src, lib, weights({a: x for a, x in d[c].items() if not (leave and a == c)}, T))); predict(model, "confirm_panel", c, p)
        S.say(f"CoLA {tag} order {s} done")
    r = iter(S.scores([(OUT/f"{tag}/{arm}/{s}/{c}.json", "confirm") for arm in arms() for s in SEEDS for c in NAMES])); S.write(RES/f"cola_{tag}.json", {arm: {s: {c: next(r)["AP"] for c in NAMES} for s in SEEDS} for arm in arms()})
def arrival(): evaluate("arrival", False)
def withheld(): evaluate("withheld", True)
def hook(model, opt, src, lib, seed):
    """CoLA agents with backpropagation: adapter = source + sum softmax(alpha*scale)_k delta_k + eps. The detector's own SGD step is the eps step;
    alpha and scale use AdamW, lr 0.1, as in the official code. The source is entry 0 with a zero delta."""
    import torch
    ps = {k: p for k, p in model.named_parameters() if p.requires_grad}; assert ps.keys() == src.keys(); g = torch.Generator().manual_seed(seed); dev = next(iter(ps.values())).device
    D = {k: torch.stack([torch.zeros_like(src[k])] + [lib[a][k] - src[k] for a in NAMES]).to(dev) for k in src}; alpha = torch.randn(len(NAMES) + 1, generator=g).to(dev).requires_grad_(); scale = torch.ones(1, device=dev, requires_grad=True)
    own = torch.optim.AdamW([dict(params=[alpha], weight_decay=.1), dict(params=[scale], weight_decay=0.)], lr=.1); w = lambda: torch.softmax(alpha*scale, 0)
    add = lambda dw: [p.add_(torch.tensordot(dw, D[k], 1).to(p.dtype)) for k, p in ps.items()]
    with torch.no_grad(): [p.copy_(src[k]) for k, p in ps.items()]; add(w())
    def before(*_):
        with torch.no_grad(): dl = sum((D[k].flatten(1) @ p.grad.flatten().to(D[k].dtype)) for k, p in ps.items() if p.grad is not None)
        own.zero_grad()
        with torch.enable_grad(): (w()*dl).sum().backward()
    def after(*_):
        with torch.no_grad(): old = w().clone()
        own.step()
        with torch.no_grad(): add(w() - old)
        model.cola_weights = w().detach().cpu().tolist()
    opt.register_step_pre_hook(before); opt.register_step_post_hook(after)
def learn(c, s, variant, ms):
    d = RAW/"maturity"/"cola"/c/variant/str(s)
    if (d/"complete.json").exists(): return d
    if d.exists(): shutil.rmtree(d)   # alpha is not stored in the resume file, so an interrupted run starts again
    build, start = M.build, M.panel_at_start; lib = {a: S.payload(a, s) for a in NAMES}; first, keep = [True], []
    def patched(*a, **k):
        m, o = build(*a, **k)
        if first[0]: first[0] = False; keep.append(m); hook(m, o, M.adapter_state(m), lib, s)
        return m, o
    M.build = patched; M.panel_at_start = lambda m, i, pn, st, cfg, *a: M.inspect_predictions(m, i, pn, st, cfg.SOLVER.IMS_PER_BATCH_TEST)
    try: M.trajectory(S.BASE, S.P, S.CAT, S.ORD, S.COND[c], "cola", s, S.P["batch"], ms, False, variant)
    finally: M.build, M.panel_at_start = build, start
    S.write(d/"weights.json", dict(zip(["source"] + NAMES, keep[0].cola_weights))); return d
def learned():
    todo = S.read(RES/"development.json")["handoff"]
    for s in SEEDS:
        ds = {c: learn(c, s, S.CURRENT[0], S.RMS) for c in todo}; r = iter(S.scores([(ds[c]/f"{n:04d}_target.json", "handoff") for c in todo for n in S.RMS]))
        S.write(RES/f"cola_learned_{s}.json", {c: [next(r)["AP"] for _ in S.RMS] for c in todo}); S.say(f"CoLA learned weights order {s} done")
def paired(c, draws=300):
    """HAWK minus each arm in condition c, resampling whole video sequences. Same resamples in every condition."""
    import analyze as A
    S.choose(); H = [A.evaluator(S.folder("confirm", c, s)/"1000_target.json") for s in SEEDS]; E = {a: [A.evaluator(OUT/f"arrival/{a}/{s}/{c}.json") for s in SEEDS] for a in arms()}
    seq = {r["id"]: r["sequence"] for r in S.CAT["confirm_panel"]}; ids = H[0]._ids; g = {}
    for i, x in enumerate(ids): g.setdefault(seq[x], []).append(i)
    names = sorted(g); rng = np.random.default_rng(20261227)
    def f(pick): h = mean([A.score(e, pick) for e in H]); return {a: float(h - mean([A.score(e, pick) for e in v])) for a, v in E.items()}
    return c, dict(point=f(list(range(len(ids)))), draws=[f([i for k in rng.choice(len(names), len(names)) for i in g[names[k]]]) for _ in range(draws)])
def report():
    if not (RES/"cola_intervals.json").exists():
        with ProcessPoolExecutor(4, mp_context=mp.get_context("spawn")) as pool: r = dict(pool.map(paired, NAMES))
        o = {}
        for a in arms():
            q = lambda v: [float(x) for x in np.percentile(v, [2.5, 97.5])]; o[a] = {c: [r[c]["point"][a]] + q([d[a] for d in r[c]["draws"]]) for c in NAMES}
            o[a]["mean"] = [mean([r[c]["point"][a] for c in NAMES])] + q([mean([r[c]["draws"][i][a] for c in NAMES]) for i in range(300)])
        S.write(RES/"cola_intervals.json", o)
    o = S.read(RES/"cola_intervals.json"); t = S.read(RES/"cola_tune.json"); L = ["# HAWK against CoLA on held-out drone images", "", f"CoLA temperature chosen on development images: {t['chosen']} {t['average_ap']}", "", "Positive = HAWK is better. AP points [95% interval].", ""]
    for a in o: L += [f"{a}: " + "; ".join(f"{c} {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]" for c, v in o[a].items()), ""]
    ab = {s: S.read(RES/f"ab_{s}.json") for s in SEEDS}; src = S.curves("confirm", [(c, s, S.CURRENT[0]) for c in NAMES for s in SEEDS], (0,)); base = {(c, s): src[c, s, S.CURRENT[0]][0] for c in NAMES for s in SEEDS}
    if (RES/"cola_withheld.json").exists():
        w = S.read(RES/"cola_withheld.json"); L += ["Right knowledge withheld, mean gain over the source detector:", ""]; near = lambda c, s: min([a for a in NAMES if a != c], key=lambda a: distances(s)[c][a])
        L += [f"- HAWK picks nearest {mean([ab[s][near(c, s) + '|' + c] for c in NAMES for s in SEEDS]):+.2f}"] + [f"- {a} {mean([w[a][str(s)][c] - base[c, s] for c in NAMES for s in SEEDS]):+.2f}" for a in w] + [""]
    both = [s for s in SEEDS if (RES/f"cola_learned_{s}.json").exists() and (RES/f"handoff_{s}.json").exists()]
    if both:
        l = {s: S.read(RES/f"cola_learned_{s}.json") for s in both}; h = {s: S.read(RES/f"handoff_{s}.json") for s in both}; L += [f"Orders with both methods: {both}", ""] + [f"After replacement, AP at {S.RMS} new images (HAWK / CoLA learned weights / cold start):", ""]
        for c in l[both[0]]: z = lambda f: " ".join(f"{mean([f(s)[i] for s in both]):.2f}" for i in range(len(S.RMS))); L += [f"- {c}: {z(lambda s: h[s][c]['transfer'])} / {z(lambda s: l[s][c])} / {z(lambda s: h[s][c]['cold'])}"]
    (S.V/"COLA_RESULTS.md").write_text("\n".join(L) + "\n"); print("\n".join(L), flush=True)
def smoke():
    import torch
    assert [r["id"] for r in S.CAT["handoff_panel"]] == [r["id"] for r in S.CAT["confirm_panel"]]
    s = 1729; model = S.detector(); src = M.adapter_state(model); lib = {a: S.payload(a, s) for a in NAMES}; d = distances(s)
    one = mix(src, lib, weights(d["fog_3"], 1e-3)); print("sharp mix equals the picked checkpoint, largest difference", max(float((one[k] - lib["fog_3"][k]).abs().max()) for k in src)); t = OUT/"smoke"; shutil.rmtree(t, ignore_errors=True)
    M.restore(model, one); predict(model, "confirm_panel", "fog_3", t/"a.json", 8); full = {}
    for x in S.read(S.folder("confirm", "fog_3", s)/"1000_target.json"): full.setdefault(x["image_id"], []).append(x["score"])
    now = {}
    for x in S.read(t/"a.json"): now.setdefault(x["image_id"], []).append(x["score"])
    print("largest score difference on 8 images", max(max(map(abs, np.subtract(sorted(now[i])[-20:], sorted(full[i])[-20:]))) for i in now))
    del model; q = learn("fog_3", s, "smoke_cola", (0, 16)); print("learned weights", S.read(q/"weights.json")); a, b = (torch.load(q/f"{n}_adapter.pth", weights_only=True) for n in ("0000", "0016")); print("adapter change", float(sum((a[k]-b[k]).square().sum() for k in a).sqrt()), "finite", all(torch.isfinite(v).all() for v in b.values())); print("COLA SMOKE OK", flush=True)
if __name__ == "__main__": M.initialize_imports(S.BASE); S.choose(); globals()[sys.argv[1]]()
