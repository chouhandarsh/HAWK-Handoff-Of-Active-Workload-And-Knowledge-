"""Helper takes the current checkpoint of the UAV working in the late grid. mission.py is imported unchanged."""
import sys, json, random; sys.dont_write_bytecode = True
from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
CODE = Path(__file__).resolve().parent; H = CODE.parents[1]/"results/09_objects_found/helper_rule"; sys.path.insert(0, str(CODE))
import numpy as np, mission as M
sys.path.insert(0, str(M.CODE)); assert hasattr(M, "SCORE")
ARMS = {"OLD": (0, 0), "SHARE": (1, 0), "SHARE_FROZEN": (1, 1), "OLD_FROZEN": (0, 1)}
def score(log, w, cond, photos, link, seed, share, frozen):
    """Same walk as mission.score with rule 'hawk'; differences only in legs of kind 'field'."""
    rng = random.Random(seed); own, leg, acked, pend, info = {}, {}, {}, {}, {}; cells = fa = got = total = helped = match_help = help_cells = 0.; last = None
    total = sum(w.world.tasks[k].weight_wu for t in w.tracks.values() for k in t.keys if k[0] != "B")
    def state(v, now):
        """Knowledge the working UAV v holds at time now."""
        c, st, before, ready, arr = leg[v]; g, lo, hi = info[v]; t = w.tracks[g]; n, v0 = M.start(c, st); bn, bv = M.start(c, before)
        for i in range(lo, hi):
            if t.keys[i][0] == "B": continue
            when = arr + t.seconds[i + 1] - t.offset[lo][0]
            if when > now: break
            if when < ready: bn += photos
            else: n += photos
        return (c, n, v0) if n else (c, bn, bv) if bn else None
    for e in log:
        k, u = e["e"], e["u"]
        if k == "trim": last = u
        elif k == "assign":
            c = cond[e["g"]]; f = e["kind"] == "field"; repo = [s for tt, s in acked.values() if tt <= e["t"] + 1e-9]
            if e["version"] in pend: repo.append(pend[e["version"]])
            st, dl = M.pick(c, own.get(u), repo, "hawk", rng); lat = link.receive
            if f:
                helped += 1; s = state(last, e["t"]) if share else None
                if s: st, dl, lat = s, True, link.save + link.receive
                match_help += bool(st and st[0] == c and st[1] > 0)
            leg[u] = (c, st, own.get(u), e["t"] + (lat if dl and not e["version"] else 0.), e["arrival"]); info[u] = (e["g"], e["lo"], e["hi"]); info[u, "f"] = f
        elif k == "work":
            c, st, before, ready, arr = leg.pop(u); t = w.tracks[e["g"]]; n, v0 = M.start(c, st); bn, bv = M.start(c, before); f = info[u, "f"]; p = 0 if frozen and f else photos
            for i in range(e["lo"], e["end"]):
                if t.keys[i][0] == "B": continue
                when = arr + t.seconds[i + 1] - t.offset[e["lo"]][0]; a = w.world.tasks[t.keys[i]].weight_wu
                if when < ready: q = M.value(c, bn + p/2, bv); bn += p
                else: q = M.value(c, n + p/2, v0); n += p
                got += a*q[0]; fa += q[1]; cells += 1; help_cells += f
            own[u] = (c, n, v0) if n else (c, bn, bv)
        elif k == "recover":
            if e["version"] and e["size"] and own.get(u): pend[e["version"]] = own[u]
        elif k == "ack" and e["version"] in pend: acked[e["version"]] = (e["t"], pend.pop(e["version"]))
    return dict(found=float(got/total), fa=float(fa/cells), helped=helped, match=match_help, help_share=help_cells/cells)
def job(seed):
    w = M.F.Map("short", seed); cond = M.conditions(w, seed, "weather"); out = []
    for n in M.FLEETS:
        x, link = M.simulate(w, "field_light", n, .5); ref = M.score(x.log, w, cond, "hawk", 4, link, seed)["found"]
        r = {a: score(x.log, w, cond, 4, link, seed, *o) for a, o in ARMS.items()}; assert abs(r["OLD"]["found"] - ref) < 1e-12, (seed, n)
        out += [dict(seed=seed, fleet=n, arm=a, save_s=link.save, rx_s=link.receive, save_j=x.save_j, cap=x.config.capacity_j, **v) for a, v in r.items()]
    return out
if __name__ == "__main__":
    N, base = (4, 39900000) if sys.argv[1] == "practice" else (200, 40400000); rows = []
    with ProcessPoolExecutor(8) as e:
        for r in e.map(job, range(base, base + N), chunksize=4): rows += r
    json.dump(rows, open(H/f"rows_{sys.argv[1]}.json", "w")); rng = np.random.default_rng(20261230)
    f = {a: np.array([[r["found"] for r in rows if r["arm"] == a and r["seed"] == s] for s in range(base, base + N)])*100 for a in ARMS}; L = [f"# Helper knowledge ({sys.argv[1]}, {N} maps)", ""]
    for a in ARMS:
        q = [r for r in rows if r["arm"] == a]; L.append(f"{a}: found {f[a].mean():.3f}%, false alarms per cell {np.mean([r['fa'] for r in q]):.3f}, helpers per mission {np.mean([r['helped'] for r in q]):.2f}, helpers starting with matching knowledge {100*sum(r['match'] for r in q)/max(1, sum(r['helped'] for r in q)):.0f}%, cells surveyed by helpers {100*np.mean([r['help_share'] for r in q]):.1f}%")
    for name, a, b in (("PRIMARY 1", "SHARE", "OLD"), ("PRIMARY 2", "SHARE_FROZEN", "OLD"), ("cost of no adaptation", "SHARE_FROZEN", "SHARE"), ("old rule, no adaptation", "OLD_FROZEN", "OLD")):
        x = (f[a] - f[b]).mean(1); lo, hi = np.quantile(x[rng.integers(0, N, (10000, N))].mean(1), [.025, .975]); L.append(f"{name}: {a} minus {b} = {x.mean():+.3f} [{lo:+.3f}, {hi:+.3f}]; by fleet " + " ".join(f"{n}:{v:+.2f}" for n, v in zip(M.FLEETS, (f[a] - f[b]).mean(0))))
    r = rows[0]; L.append(f"upload {r['save_s']:.2f} s, download {r['rx_s']:.2f} s, upload energy {r['save_j']:.1f} J of {r['cap']:.0f} J"); (H/f"RESULTS_{sys.argv[1]}.md").write_text("\n".join(L), encoding="utf8"); print("\n".join(L))
