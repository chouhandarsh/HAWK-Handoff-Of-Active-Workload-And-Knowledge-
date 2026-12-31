"""Read-only check: HAWK with the real checkpoint size and the final helper rule, on the maps used in the paper.
Imports the project's scripts unchanged; writes only next to this file."""
import sys, json, time; sys.dont_write_bytecode = True
from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
CODE = Path(__file__).resolve().parent; R = CODE.parents[1]; OUT = R/"results/09_objects_found/real_size_check"
sys.path[:0] = [str(R/"hawk/baselines"), str(CODE)]
import base as B, share as SH
M, F = B.M, B.F; G = F.Link.size.fget.__globals__["MEASURED"]; ORIG = (G["sizes"]["payload_bytes"], dict(G["median_ms"]))
def size(real):
    G["sizes"]["payload_bytes"] = 867875 if real else ORIG[0]; G["median_ms"].update(ORIG[1])
    if real: G["median_ms"].update(serialize_ms=14.5, deserialize_ms=0., restore_ms=75.1)
def job(z):
    st, sd, full = z; w = F.Map(st, sd); c = M.conditions(w, sd, "weather"); o = []
    T = json.load(open(B.H/"tuned.json")); L = json.load(open(B.LAY))
    for n in range(4, 15):
        for real in (0, 1):
            size(real); x, l = M.simulate(w, "field_light", n, .5); tag = "real" if real else "orig"
            for a in ("OLD", "SHARE_FROZEN"): o.append((st, sd, n, f"{a}|{tag}", SH.score(x.log, w, c, 4, l, sd, *SH.ARMS[a])["found"]))
            if full:
                _, a, v = T[f"DARP|{st}|{n}"]; y, _, d = B.darp(w, a, n, L[f"{a}|{v}"], "light"); o.append((st, sd, n, f"DARP+handoff|{tag}", B.score(y.log, d, c, "share", 4)["found"]))
        size(0)
        if not full:
            sel = M.SEL[f"short/F/{n}"]; l = F.Link(payload="", mbps=.5); x = F.Field(w, sel, n - sel, link=l, assignment=None); x.policy = "B6"; x.extra = {}
            o.append((st, sd, n, "COLD", M.score(x.run().log, w, c, "cold", 4, l, sd)["found"]))
    return o
if __name__ == "__main__":
    name, st, base, N, full, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); t = time.time(); rows = []
    with ProcessPoolExecutor(W) as e:
        for r in e.map(job, [(st, base+i, full) for i in range(N)], chunksize=2): rows += r
    json.dump(rows, open(OUT/f"{name}.json", "w")); print(name, len(rows), round(time.time()-t, 1), "s")
