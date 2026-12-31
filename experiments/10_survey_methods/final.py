import json, sys, hashlib, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"hawk/baselines")); import base as B; from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
M, F, H = B.M, B.F, B.H; SIM = {"static": M.SIMS["static"], "field_light": M.SIMS["field_light"]}; ARMS = ["HAWK", "DARP", "CBBA", "Static", "DARP + knowledge handoff", "DARP, untrained each flight", "CBBA, untrained each flight", "Static, untrained each flight"]
def job(z):
    """Finished maps are saved at once and skipped after a restart."""
    p = H/"rows"/f"{z[0]}_{z[1]}.json"
    if p.exists(): return json.load(open(p))
    o = json.loads(json.dumps(compute(z), default=float)); p.parent.mkdir(exist_ok=True); q = p.with_suffix(".part"); q.write_text(json.dumps(o)); q.replace(p); return o
def compute(z):
    st, sd = z; w = F.Map(st, sd); c = M.conditions(w, sd, "weather"); T = json.load(open(H/"tuned.json")); L = json.load(open(B.LAY)); out = []
    for n in range(4, 15):
        def add(arm, log, m, r): out.append(dict(setting=st, seed=sd, fleet=n, arm=arm, **{k: r[k] for k in ("found", "area", "fa", "t30")}, **B.coverage(log, m)))
        x, link = M.simulate(w, "field_light", n, .5); add("HAWK", x.log, w, M.score(x.log, w, c, "hawk", 4, link, sd))
        x, link = M.simulate(w, "static", n, .5); add("Static", x.log, w, B.score(x.log, w, c, "memory", 4)); add(ARMS[7], x.log, w, B.score(x.log, w, c, "cold", 4))
        _, a, v = T[f"DARP|{st}|{n}"]; x, _, d = B.darp(w, a, n, L[f"{a}|{v}"]); add("DARP", x.log, d, B.score(x.log, d, c, "memory", 4)); add(ARMS[5], x.log, d, B.score(x.log, d, c, "cold", 4))
        x, _, d = B.darp(w, a, n, L[f"{a}|{v}"], "light"); add(ARMS[4], x.log, d, B.score(x.log, d, c, "share", 4))
        _, a, v = T[f"CBBA|{st}|{n}"]; x, _, d = B.cbba(w, a, n, v); add("CBBA", x.log, d, B.score(x.log, d, c, "memory", 4)); add(ARMS[6], x.log, d, B.score(x.log, d, c, "cold", 4))
    return out
def fleet(g, col): ok = g.groupby("fleet")[col].mean(); return next((int(n) for n in ok.index if (ok[ok.index >= n] >= .95).all()), None)
def report(rows, tag):
    d = pd.DataFrame(rows); d["k30"] = d.t30.notna(); rng = np.random.default_rng(20261227); L = [f"# HAWK against survey methods ({tag}, {d.seed.nunique()} maps)"]; J = {}
    for st in ("short", "default"):
        g = d[d.setting == st]; p = g.pivot_table(index="seed", columns="arm", values="found")*100; L += [f"\n## {60 if st == 'short' else 90} min\n", "| Method | Found % | HAWK minus this [95%] | Area % | Drones to finish the map | Drones for 30% found | 12 drones: min to 95% area | 12 drones: min to 30% found (maps) | False alarms |", "|---|---|---|---|---|---|---|---|---|"]
        for a in ARMS:
            x = (p["HAWK"] - p[a]).values; b = x[rng.integers(0, len(x), (10000, len(x)))].mean(1); lo, hi = np.quantile(b, [.025, .975]); q = g[g.arm == a]; t = q[q.fleet == 12]
            r = J[f"{st}|{a}"] = dict(found=float(p[a].mean()), diff=[float(x.mean()), float(lo), float(hi)], area=float(q.area.mean()*100), full=fleet(q, "full"), f30=fleet(q, "k30"), t95=float(t.t95.fillna(9e9).median()/60), t30=float(t.t30.fillna(9e9).median()/60), r30=float(t.k30.mean()), fa=float(q.fa.mean()), by_fleet={int(n): float(v*100) for n, v in q.groupby("fleet").found.mean().items()}, area_by_fleet={int(n): float(v*100) for n, v in q.groupby("fleet").area.mean().items()}, full_by_fleet={int(n): float(v) for n, v in q.groupby("fleet").full.mean().items()})
            m = lambda v: f"{v:.1f}" if v < 1e6 else "not reached"; L.append(f"| {a} | {r['found']:.2f} | {x.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] | {r['area']:.1f} | {r['full'] or 'more than 14'} | {r['f30'] or 'more than 14'} | {m(r['t95'])} | {m(r['t30'])} ({100*r['r30']:.0f}%) | {r['fa']:.2f} |")
        L += ["\nFound % by fleet size\n", "| Method | " + " | ".join(map(str, range(4, 15))) + " |", "|---"*12 + "|"] + [f"| {a} | " + " | ".join(f"{J[f'{st}|{a}']['by_fleet'][n]:.1f}" for n in range(4, 15)) + " |" for a in ARMS[:5]]
    for k, a in (("PRIMARY 1", "DARP"), ("PRIMARY 2", "CBBA")): m, lo, hi = J[f"short|{a}"]["diff"]; L.insert(1, f"\n{k}: HAWK minus {a} {m:+.2f} [{lo:+.2f}, {hi:+.2f}]: {'HAWK better' if lo > 0 else a + ' better' if hi < 0 else 'no difference'}")
    (H/f"RESULTS_{tag}.md").write_text("\n".join(L), encoding="utf8"); json.dump(J, open(H/f"results_{tag}.json", "w"), indent=1); print("\n".join(L))
if __name__ == "__main__":
    tag = sys.argv[1]; N, base = (200, 40300000) if tag == "final" else (2, 39910000)
    if tag == "final":
        LOCK = B.REPO/"docs/protocols/locked_mission_tests/survey_baselines"
        for f, h in json.load(open(LOCK/"lock.json")).items(): assert hashlib.sha256((B.HERE/"external/darp.py" if f.endswith("darp.py") else LOCK/f).resolve().read_bytes()).hexdigest() == h, f
    rows = []; J = [(st, base + i) for i in range(N) for st in ("short", "default")]; t = time.time()
    with ProcessPoolExecutor(8) as e:
        for i, o in enumerate(e.map(job, J), 1):
            rows += o
            if i % 20 == 0: print(i, "/", len(J), round(time.time()-t), "s", flush=True)
    F.packed(H/f"rows_{tag}.zst", rows); report(rows, tag); print("ALL DONE")
