"""Best setup of DARP (drones launched at once, start ring) and CBBA (drones allowed out at once, time discount) per fleet size and deadline,
chosen on practice maps only, by objects found with the 'memory' rule. HAWK and static keep their old setup."""
import json, collections, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"hawk/baselines")); import base as B; from concurrent.futures import ProcessPoolExecutor
SEEDS = {"DARP": range(39910000, 39910024), "CBBA": range(39910000, 39910008)}
def f(z):
    m, st, sd = z; w = B.F.Map(st, sd); c = B.M.conditions(w, sd, "weather"); o = []; L = json.load(open(B.LAY)) if m == "DARP" else None
    for n in range(4, 15):
        for a in range(max(4, n-5), n+1):
            for v in ([1, 2, 3, 4, 5] if L else [.5, .1]):
                if L and f"{a}|{v}" not in L: continue
                if not L and a < n-3 : continue
                y, _, d = B.darp(w, a, n, L[f"{a}|{v}"]) if L else B.cbba(w, a, n, v); o.append((m, st, n, a, v, B.score(y.log, d, c, "memory", 4)["found"]))
    return o
if __name__ == "__main__":
    J = [(m, st, s) for m in ("DARP", "CBBA") for s in SEEDS[m] for st in ("short", "default")]; R = collections.defaultdict(list); t = time.time()
    with ProcessPoolExecutor(8) as e:
        for i, o in enumerate(e.map(f, J), 1):
            for *k, x in o: R[tuple(k)].append(x)
            print(i, "/", len(J), round(time.time()-t), "s", flush=True)
    best = {}
    for (m, st, n, a, v), x in R.items(): q = sum(x)/len(x); k = f"{m}|{st}|{n}"; best[k] = max(best.get(k, (-1,)), (q, a, v))
    json.dump(best, open(B.H/"tuned.json", "w"), indent=1); print("TUNE DONE")
