"""DARP divisions for every number of drones and five start rings. Only divisions that converged are kept."""
import json, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"hawk/baselines")); import base as B
from concurrent.futures import ProcessPoolExecutor
def f(z): t = time.time(); p, ok = B.layout(*z); return z, p, ok, time.time()-t
if __name__ == "__main__":
    out = {}
    with ProcessPoolExecutor(8) as e:
        for (a, r), p, ok, s in e.map(f, [(a, r) for r in (3, 4, 5, 2, 1) for a in range(1, 15)]):
            print(a, r, ok, round(s, 1), [len(q) for q in p] if ok else "", flush=True)
            if ok: out[f"{a}|{r}"] = p; json.dump(out, open(B.H/"layouts.json", "w"))
    print("LAYOUTS DONE", len(out))
