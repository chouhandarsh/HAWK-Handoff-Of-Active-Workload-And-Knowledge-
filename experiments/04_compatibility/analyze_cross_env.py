"""Analyse the cross-environment matrix (read-only)."""
import json, sys
from collections import defaultdict
from statistics import mean
from scipy.stats import spearmanr
d = json.load(open(sys.argv[1]))
rows = [r for r in d["rows"] if r["donor"] != "source"]
src = {r["receiver"]: r["AP"] for r in d["rows"] if r["donor"] == "source"}
print("complete:", d.get("complete"), "rows:", len(d["rows"]))
g = defaultdict(list); K = {}
for r in rows:
    g[r["receiver"], r["donor"]].append(r["gain"]); K[r["receiver"], r["donor"]] = r["K"]
recv = ["clean","motion_blur_1","motion_blur_5","frost_5","snow_1","brightness_5","archive_fog"]
don = ["motion_blur_1","motion_blur_5","frost_5","snow_1","brightness_5","archive_fog"]
print("\nmean gain (AP) over 3 orders; rows=receiver, cols=donor")
print(f"{'receiver':<14}{'srcAP':>7} " + "".join(f"{x[:12]:>13}" for x in don))
for r in recv:
    print(f"{r:<14}{src[r]:>7.2f} " + "".join(f"{mean(g[r,x]):>+13.2f}" for x in don))
chk = [(r["receiver"], r["donor"], r["seed"], r["reproduces_published"], r["AP"]-r["published_AP"]) for r in rows if r.get("reproduces_published") is not None]
print("\npublished-prediction checks:", sum(1 for c in chk if c[3]), "of", len(chk), "exact; max |AP diff|", max(abs(c[4]) for c in chk))
off = [(r, x) for r in recv for x in don if r != x]
harm = [(r, x, mean(g[r, x])) for r, x in off if mean(g[r, x]) < 0]
print(f"\noff-diagonal pairs: {len(off)}, harmful (mean<0): {len(harm)}, harmful < -0.5: {sum(1 for h in harm if h[2] < -0.5)}, < -1: {sum(1 for h in harm if h[2] < -1)}")
for h in sorted(harm, key=lambda h: h[2])[:8]:
    print(f"   {h[0]:<14} <- {h[1]:<14} {h[2]:+.2f}  K={K[h[0], h[1]]}")
helpful = [(r, x, mean(g[r, x])) for r, x in off if mean(g[r, x]) >= 1]
print("helpful off-diagonal (>= +1):", [(a, b, round(c, 2)) for a, b, c in helpful])
# compatibility vs gain
pairs = [(K[r, x], mean(g[r, x])) for r, x in g if K[r, x] is not None]
rho = spearmanr([p[0] for p in pairs], [p[1] for p in pairs])
print(f"\nSpearman(K, gain) over {len(pairs)} pairs incl. diagonal: rho={rho.statistic:+.3f} p={rho.pvalue:.3g}")
pairs_off = [(K[r, x], mean(g[r, x])) for r, x in off if K[r, x] is not None]
rho2 = spearmanr([p[0] for p in pairs_off], [p[1] for p in pairs_off])
print(f"Spearman(K, gain) off-diagonal only ({len(pairs_off)}): rho={rho2.statistic:+.3f} p={rho2.pvalue:.3g}")
# per receiver: does highest-K donor = best donor? policy comparison
print("\nper receiver: best donor, highest-K donor, own donor, always-transfer-own loss")
pol = defaultdict(list)
for r in recv:
    cands = [x for x in don if K.get((r, x)) is not None]
    best = max(don, key=lambda x: mean(g[r, x])); hk = max(cands, key=lambda x: K[r, x]) if cands else None
    print(f"  {r:<14} best={best:<14}({mean(g[r,best]):+.2f})  highest-K={hk}({mean(g[r,hk]):+.2f})" if hk else f"  {r:<14} best={best}")
    if hk: pol["highest_K"].append(mean(g[r, hk]))
    pol["best_oracle"].append(mean(g[r, best])); pol["random_donor"].append(mean(mean(g[r, x]) for x in don))
    pol["no_transfer"].append(0.0)
for k, v in pol.items(): print(f"  policy {k:<13} mean gain over receivers {mean(v):+.2f}  (n={len(v)})")
