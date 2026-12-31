"""Confirmation of the field-only design on new maps. Uses mission.py unchanged."""
import sys, json, hashlib, argparse; sys.dont_write_bytecode = True
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, mission as M
sys.path.insert(0, str(M.CODE))      # an archived simulator file is also called mission.py; workers copy this path
assert hasattr(M, "SCORE")
NEW = "HAWK new: field-only help + knowledge"; OLD = "HAWK old: spares also help + knowledge"; NOK = "Field-only help, start from zero"; OWN = "Field-only help, drone keeps own knowledge"
M.SIMS = {"static": M.SIMS["static"], "joint_none": M.SIMS["joint_none"], "joint_light": M.SIMS["joint_light"], "field_none": ("F", M.F.Field, ""), "field_light": M.SIMS["field_light"]}
M.ARMS = {"Static, start from zero": ("static", "cold"), "Spares also help, start from zero": ("joint_none", "cold"), OLD: ("joint_light", "hawk"), NOK: ("field_none", "cold"), OWN: ("field_none", "own"), "Field-only help, random stored knowledge": ("field_light", "random"), NEW: ("field_light", "hawk")}
_pick, _score, S = M.pick, M.score, []
def pick(c, own, repo, rule, rng):
    r = _pick(c, own, repo, rule, rng); s = r[0]; S.append(s[1] if s and s[0] == c else 0.); return r
def score(*a):
    S.clear(); r = _score(*a); r["legs"] = len(S); r["zero"] = float(np.mean([x == 0 for x in S])); return r
M.pick, M.score = pick, score
def report(rows, split):
    d = pd.DataFrame(rows); rng = np.random.default_rng(20261227); L = [f"# Confirmation ({split}, {d.seed.nunique()} new maps)"]; out = []
    for (st, case), g in d.groupby(["setting", "case"], sort=False):
        p = g.pivot_table(index="seed", columns="arm", values="found") * 100; L += [f"\n## {case}, {'60' if st == 'short' else '90'} min\n", "| Method | Found % | Area % | False alarms per cell | Starts without matching knowledge % | New HAWK minus this | 95% interval | Fleet for 30% | Median min to 30%, 12 drones (maps reaching) |", "|---|---|---|---|---|---|---|---|---|"]
        for arm in M.ARMS:
            a = g[g.arm == arm]; x = (p[NEW] - p[arm]).values; b = x[rng.integers(0, len(x), (10000, len(x)))].mean(1); lo, hi = np.quantile(b, [.025, .975]); ok = a.assign(k=a.t30.notna()).groupby("fleet").k.mean(); fl = next((int(n) for n in ok.index if (ok[ok.index >= n] >= .95).all()), None); t = a[a.fleet == 12].t30
            out.append(dict(setting=st, case=case, arm=arm, found=float(p[arm].mean()), zero=float(a.zero.mean()), diff=[float(x.mean()), float(lo), float(hi)], fleet30=fl, by_fleet={int(n): 100 * float(v) for n, v in a.groupby("fleet").found.mean().items()}))
            L.append(f"| {arm} | {p[arm].mean():.2f} | {100*a.area.mean():.1f} | {a.fa.mean():.2f} | {100*a.zero.mean():.0f} | {x.mean():+.2f} | {lo:+.2f} to {hi:+.2f} | {fl or 'none'} | {t.median()/60:.1f} ({100*t.notna().mean():.0f}%) |")
    z = {o["arm"]: o["diff"] for o in out if (o["setting"], o["case"]) == ("short", "weather")}
    L.insert(1, "\n".join(f"\nPRIMARY {i}: new HAWK minus '{k}': {z[k][0]:+.2f} [{z[k][1]:+.2f}, {z[k][2]:+.2f}] {'CONFIRMED' if z[k][1] > 0 else 'NOT CONFIRMED'}" for i, k in ((1, OLD), (2, NOK))))
    (M.H / f"CONFIRM_{split}.md").write_text("\n".join(L), encoding="utf8"); json.dump(out, open(M.H / f"confirm_{split}.json", "w"), indent=1); print("\n".join(L))
if __name__ == "__main__":
    split = sys.argv[1]; N, base = (4, 39900000) if split == "practice" else (200, 40200000)
    if split == "final":
        for f, h in json.load(open(M.LOCK / "lock_confirm.json"))["sha256"].items(): assert hashlib.sha256((M.LOCK / f).read_bytes()).hexdigest() == h, f
    J = [(base + i, "short", .5, M.FLEETS, (("weather", 4), ("clear", 4))) for i in range(N)] + [(base + i, "default", .5, M.FLEETS, (("weather", 4),)) for i in range(N)]; rows = []
    with ProcessPoolExecutor(8) as e:
        for r in e.map(M.job, J, chunksize=2): rows += r
    M.F.packed(M.H / f"confirm_{split}.zst", rows); report(rows, split)
