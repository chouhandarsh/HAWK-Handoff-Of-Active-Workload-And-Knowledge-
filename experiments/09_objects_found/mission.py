"""Mission test with measured detection quality. The preserved simulator is imported read-only and unchanged."""
import sys, json, random, hashlib, argparse
sys.dont_write_bytecode = True
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
CODE = Path(__file__).resolve().parent; REPO = CODE.parents[1]; H = REPO / "results/09_objects_found"; LOCK = REPO / "docs/protocols/locked_mission_tests/mission_quality"
sys.path.insert(0, str(REPO / "hawk/simulator/kaho_final_external_validation_v1"))
import fleet as F
C = ("fog_3", "contrast_3", "frost_3", "clean"); MS = (0, 64, 256, 512, 1000); ORDER = 1729; THR = "0.5"; FLEETS = tuple(range(4, 15))
Z = json.load(open(H / "quality.json"))["q"]
def m(key): return np.array(Z[key][THR])                       # (share of objects found, false alarms per image)
CURVE = {c: np.array([m(f"confirm|{c}|{ORDER}|0") if c == "clean" or k == 0 else m(f"confirm|{c}|{ORDER}|1000") if k == 1000 else m(f"recovery|{c}|{ORDER}|{k}") for k in MS]) for c in C}
CURVE["clean"] = np.array([m(f"confirm|clean|{ORDER}|{k}") for k in (0, 0, 0, 512, 1000)])
COLD = {c: CURVE[c][0] for c in C}; FULL = {c: CURVE[c][-1] for c in C}
AB = {(a, b): m(f"ab|{a}|{b}|{ORDER}") if a != b else FULL[a] for a in C for b in C}
SCORE = json.load(open(H / "score.json"))                      # measured K, "stored|target"
def curve(c, n): n = min(n, 1000.); return np.array([np.interp(n, MS, CURVE[c][:, j]) for j in (0, 1)])
def frac(c, n):
    """Share of the learning completed after n photos, from the measured cold-start curve of that condition."""
    if c == "clean": return min(n, 1000.) / 1000
    return float(np.clip((curve(c, n)[0] - COLD[c][0]) / (FULL[c][0] - COLD[c][0]), 0, 1))
def start(c, st):
    """Knowledge st=(condition, photos, start value) applied in condition c -> (photos counted, start value)."""
    if st is None: return 0., COLD[c]
    a, n, v0 = st
    if a == c: return n, v0
    return 0., COLD[c] + (AB[a, c] - COLD[c]) * frac(a, n)
def value(c, n, v0):
    if v0 is COLD[c]: return curve(c, n)
    return v0 + (FULL[c] - v0) * frac(c, n)
def pick(c, own, repo, rule, rng):
    if rule == "cold": return None, False
    if rule == "own": return own, False
    if rule == "random": return (rng.choice(repo), True) if repo else (own, False)
    pool = [(s, True) for s in repo] + ([(own, False)] if own else [])
    if not pool: return None, False
    return max(pool, key=lambda z: (SCORE[f"{z[0][0]}|{c}"], z[0][1], not z[1]))
def score(log, w, cond, rule, photos, link, seed):
    """Walk the log in time order. Each surveyed cell adds area x measured share of objects found at that moment."""
    rng = random.Random(seed); own = {}; leg = {}; acked = {}; pend = {}; T = []; V = []; cells = fa = area = 0.; total = 0.; reg = {g: 0. for g in cond}
    lat = link.receive if rule in ("hawk", "random") else 0.
    for t in w.tracks.values(): total += sum(w.world.tasks[k].weight_wu for k in t.keys if k[0] != "B")
    for e in log:
        k = e["e"]; u = e["u"]
        if k == "assign":
            c = cond[e["g"]]; repo = [s for tt, s in acked.values() if tt <= e["t"] + 1e-9]
            if e["version"] in pend: repo.append(pend[e["version"]])       # simulator already waits for this upload before departure
            st, dl = pick(c, own.get(u), repo, rule, rng)
            before = None if rule == "cold" else own.get(u)
            leg[u] = (c, st, before, e["t"] + (lat if dl and not e["version"] else 0.), e["arrival"])
        elif k == "work":
            c, st, before, ready, arr = leg.pop(u); t = w.tracks[e["g"]]; n, v0 = start(c, st); bn, bv = start(c, before); on = False
            for i in range(e["lo"], e["end"]):
                key = t.keys[i]
                if key[0] == "B": continue
                when = arr + t.seconds[i + 1] - t.offset[e["lo"]][0]; a = w.world.tasks[key].weight_wu
                if when < ready: q = value(c, bn + photos / 2, bv); bn += photos     # download still running: own knowledge
                else: q = value(c, n + photos / 2, v0); n += photos
                T.append(when); V.append(a * q[0]); fa += q[1]; cells += 1; area += a; reg[e["g"]] += a * q[0]
            own[u] = (c, n, v0) if n else (c, bn, bv)
        elif k == "recover":
            if e["version"] and e["size"] and own.get(u): pend[e["version"]] = own[u]
        elif k == "ack" and e["version"] in pend: acked[e["version"]] = (e["t"], pend.pop(e["version"]))
    o = np.argsort(T); T = np.array(T)[o]; V = np.cumsum(np.array(V)[o]) / total
    return dict(found=float(V[-1]), area=float(area / total), fa=float(fa / cells), t30=next((float(x) for x, y in zip(T, V) if y >= .30), None), t35=next((float(x) for x, y in zip(T, V) if y >= .35), None),
        curve=[float(V[np.searchsorted(T, s, "right") - 1]) if T[0] <= s else 0. for s in range(300, int(w.c.deadline_s) + 1, 300)])
SEL = F.read(F.OLD / "phase7_fleet_reduction/selection.json")
SIMS = {"static": ("A", F.Mission, ""), "joint_none": ("G", F.Joint, ""), "joint_full": ("G", F.Joint, "full"), "joint_light": ("G", F.Joint, "light"), "field_light": ("F", F.Field, "light")}
ARMS = {"1 Static, start from zero": ("static", "cold"), "2 Work handoff, start from zero": ("joint_none", "cold"), "2b Work handoff, drone keeps own knowledge": ("joint_none", "own"),
        "3 Work handoff + full model": ("joint_full", "hawk"), "5 HAWK": ("joint_light", "hawk"), "6 HAWK, random stored knowledge": ("joint_light", "random"), "7 Field-only help + knowledge handoff": ("field_light", "hawk")}
def simulate(w, sim, n, mbps):
    sel, cls, pay = SIMS[sim]; a = SEL[f"short/{sel}/{n}"]; r = n - a; link = F.Link(payload=pay, mbps=mbps); plan = None
    if cls is F.Joint and r > 1 and a >= len(w.tracks):
        plan, _ = F.allocation(w, min(r - 1, len(w.tracks)), "Nash", list(w.teams(a).values()), link); a, r = len(plan), n - len(plan)
    x = cls(w, a, r, link=link, assignment=plan); x.policy = "B6"; x.extra = {}
    return x.run(), link
def conditions(w, seed, case):
    g = sorted(w.tracks)
    if case == "clear": return {i: "clean" for i in g}
    c = list(C); random.Random(seed).shuffle(c); return dict(zip(g, c))
def job(a):
    seed, setting, mbps, fleets, cases = a; w = F.Map(setting, seed); out = []
    for n in fleets:
        S = {s: simulate(w, s, n, mbps) for s in SIMS}
        for case, photos in cases:
            cond = conditions(w, seed, case)
            for arm, (s, rule) in ARMS.items():
                x, link = S[s]; out.append(dict(seed=seed, setting=setting, mbps=mbps, fleet=n, case=case, photos=photos, arm=arm, **score(x.log, w, cond, rule, photos, link, seed)))
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("split", choices=["practice", "final"]); ap.add_argument("--workers", type=int, default=4); a = ap.parse_args()
    N, base = (4, 39900000) if a.split == "practice" else (200, 40100000)
    if a.split == "final":
        lock = json.load(open(LOCK / "lock.json"))
        for f, d in lock["sha256"].items(): assert hashlib.sha256((LOCK / f).read_bytes()).hexdigest() == d, f
    J = [(base + i, "short", .5, FLEETS, (("weather", 4), ("weather", 1), ("weather", 8), ("clear", 4))) for i in range(N)]
    J += [(base + i, "default", .5, FLEETS, (("weather", 4),)) for i in range(N)] + [(base + i, "short", 10., FLEETS, (("weather", 4),)) for i in range(N)]
    rows = []
    with ProcessPoolExecutor(a.workers) as e:
        for k, r in enumerate(e.map(job, J, chunksize=2), 1):
            rows += r
            if k % 60 == 0: print(k, "/", len(J), flush=True)
    F.packed(H / f"{a.split}.zst", rows); print("rows", len(rows))
if __name__ == "__main__": main()
