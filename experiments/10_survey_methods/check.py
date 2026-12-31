import sys, time, collections, numpy as np; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"hawk/baselines")); import base as B
M, F = B.M, B.F
w = F.Map("short", 39900000); cond = M.conditions(w, 39900000, "weather")
def cells(log, w):
    c = collections.Counter(w.tracks[e["g"]].keys[i] for e in log if e["e"] == "work" for i in range(e["lo"], e["end"])); assert max(c.values()) == 1; return len(c)
x, link = M.simulate(w, "static", 8, .5); a, b = M.score(x.log, w, cond, "cold", 4, link, 1), B.score(x.log, w, cond, "cold", 4); print("static old scorer", a["found"], "new", b["found"], a["area"], b["area"]); assert abs(a["found"]-b["found"]) < 1e-12 and abs(a["fa"]-b["fa"]) < 1e-9
for n, a in ((6, 4), (10, 8), (14, 12)):
    L = B.json.load(open(B.LAY)); p = next(v for k, v in L.items() if k.split('|')[0] == str(a)); t = time.time(); y, l, d = B.darp(w, a, n, p); print("DARP", n, a, [len(q) for q in p][:14], [B.turns(q) for q in p][:4], cells(y.log, d), "of", w.n, B.score(y.log, d, cond, "memory", 4), B.coverage(y.log, d), round(time.time()-t, 2), "s")
    t = time.time(); y, l, d = B.cbba(w, a, n, .1); print("CBBA", n, a, cells(y.log, d), B.score(y.log, d, cond, "memory", 4), B.coverage(y.log, d), round(time.time()-t, 2), "s")
