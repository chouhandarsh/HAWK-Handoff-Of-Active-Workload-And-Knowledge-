"""Paired summary. python analyze.py practice|final"""
import sys, json; sys.dont_write_bytecode = True
import numpy as np, pandas as pd, mission as M
split = sys.argv[1]; d = pd.DataFrame(M.F.unpack(M.H / f"{split}.zst")); rng = np.random.default_rng(20261227); HK = "5 HAWK"; out = []; L = []
def ci(x): b = x[rng.integers(0, len(x), (10000, len(x)))].mean(1); return x.mean(), *np.quantile(b, [.025, .975])
for (st, mb, case, ph), g in d.groupby(["setting", "mbps", "case", "photos"]):
    name = f"{case}, {ph} photos per cell, {'60' if st == 'short' else '90'} min, {mb} Mbps"; L += [f"\n## {name}\n", "| Method | Objects found % | Area % | False alarms per cell | HAWK minus this (points) | 95% interval | Fleet reaching 30% in 95% of maps |", "|---|---|---|---|---|---|---|"]
    p = g.pivot_table(index="seed", columns="arm", values="found"); 
    for arm in M.ARMS:
        a = g[g.arm == arm]; diff = (p[HK] - p[arm]).values * 100; c = ci(diff); ok = a.assign(k=a.t30.notna()).groupby("fleet").k.mean(); fl = next((int(n) for n in ok.index if (ok[ok.index >= n] >= .95).all()), None)
        t = a[a.fleet == 12].t30; out.append(dict(name=name, arm=arm, found=100 * a.found.mean(), area=100 * a.area.mean(), fa=a.fa.mean(), diff=c, fleet30=fl, t30_fleet12_min=float(t.median() / 60) if t.notna().mean() > .5 else None, reach12=float(t.notna().mean()), by_fleet={int(n): 100 * v for n, v in a.groupby("fleet").found.mean().items()}))
        L.append(f"| {arm} | {100*a.found.mean():.2f} | {100*a.area.mean():.1f} | {a.fa.mean():.2f} | " + ("| | " if arm == HK else f"{c[0]:+.2f} | {c[1]:+.2f} to {c[2]:+.2f} | ") + f"{fl or 'none up to 14'} |")
r = next(x for x in out if x["name"] == "weather, 4 photos per cell, 60 min, 0.5 Mbps" and x["arm"].startswith("2 ")); L.insert(0, f"# Mission test ({split}, {d.seed.nunique()} maps)\n\nPRIMARY: HAWK minus work handoff from zero {r['diff'][0]:+.2f} points [{r['diff'][1]:+.2f}, {r['diff'][2]:+.2f}]: {'CONFIRMED' if r['diff'][1] > 0 else 'NOT CONFIRMED'}")
(M.H / f"RESULTS_{split}.md").write_text("\n".join(L), encoding="utf8"); json.dump(out, open(M.H / f"results_{split}.json", "w"), indent=1); print("\n".join(L))
