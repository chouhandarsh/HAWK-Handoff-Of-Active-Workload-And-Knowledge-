"""Published survey methods in HAWK's preserved simulator: DARP + STC (Kapoutsis 2017) and CBBA (Choi 2009).
Same maps, cells, follow-up stops, batteries, swap bays, deadline and photos for every method. mission.py and the simulator are unchanged."""
import sys, types, json, math, importlib.util, contextlib, io; sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent/"mission_quality")); import mission as M
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent/"mission_quality"))
F = M.F; from routes import hold, motion
from terrain import Track
N = 13                                                      # DARP works on 13 x 13 blocks of 2 x 2 camera cells, as STC needs
# ---------- DARP: the authors' published class, unchanged
def darp_class():
    np.float_ = np.float64; v = types.ModuleType("Visualization"); v.darp_area_visualization = None; sys.modules["Visualization"] = v
    s = importlib.util.spec_from_file_location("darp_authors", H.parent/"darp_code/darp.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m.DARP
def starts(a, ring):
    """Distinct starting blocks. All drones launch from the base in the centre, so blocks lie on a ring around it."""
    out = []; free = sorted(((x, y) for x in range(N) for y in range(N)), key=lambda p: (p[0]-6)**2 + (p[1]-6)**2)
    for k in range(a):
        t = 2*math.pi*(k + .5)/a; q = (6 + ring*math.sin(t), 6 + ring*math.cos(t)); b = min((p for p in free if p not in out), key=lambda p: (p[0]-q[0])**2 + (p[1]-q[1])**2); out.append(b)
    return out
def divide(a, ring):
    if a == 1: return np.zeros((N, N), int), True
    with contextlib.redirect_stdout(io.StringIO()): d = darp_class()(N, N, False, [r*N + c for r, c in starts(a, ring)], [], [], False); ok, _ = d.divideRegions()
    return d.A.astype(int), bool(ok)
def stc(blocks, prefer):
    """Spanning tree coverage: closed loop of camera cells around a spanning tree of the region."""
    blocks = set(blocks); E = sorted(((r, c, r+dr, c+dc) for r, c in blocks for dr, dc in ((0, 1), (1, 0)) if (r+dr, c+dc) in blocks), key=lambda e: ((e[0] == e[2]) != prefer, e)); par = {b: b for b in blocks}
    def root(x):
        while par[x] != x: x = par[x]
        return x
    T = set()
    for r, c, s, d in E:
        p, q = root((r, c)), root((s, d))
        if p != q: par[p] = q; T |= {((r, c), (s, d)), ((s, d), (r, c))}
    assert len(T) == 2*(len(blocks)-1), "region not connected"
    adj = {}
    for r, c in blocks:
        for i in (0, 1):
            for j in (0, 1):
                z = (2*r+i, 2*c+j); a = []
                v = (r + (1 if i else -1), c); h = (r, c + (1 if j else -1))
                a.append((z[0] + (1 if i else -1), z[1]) if ((r, c), v) in T else (z[0], 2*c+1-j))       # leave the block vertically, or go along that side
                a.append((z[0], z[1] + (1 if j else -1)) if ((r, c), h) in T else (2*r+1-i, z[1])); adj[z] = a
    s = min(adj, key=lambda z: ((z[0]-12.5)**2 + (z[1]-12.5)**2, z)); path = [s]; prev = None; cur = s
    while True:
        nx = [q for q in adj[cur] if q != prev] if adj[cur][0] != adj[cur][1] else [adj[cur][0]]; prev, cur = cur, nx[0]
        if cur == s: break
        path.append(cur)
    assert len(path) == len(set(path)) == 4*len(blocks), (len(path), 4*len(blocks)); return path
def turns(p): d = [(b[0]-a[0], b[1]-a[1]) for a, b in zip(p, p[1:])]; return sum(x != y for x, y in zip(d, d[1:]))
def layout(a, ring):
    A, ok = divide(a, ring); P = []
    if not ok: return None, False
    for k in range(a): b = [(int(r), int(c)) for r, c in zip(*np.where(A == k))]; P.append(min((stc(b, f) for f in (True, False)), key=turns))      # fewer turns of two trees: in DARP's favour
    return P, ok
LAY = H/"layouts.json"
def layouts(): return {int(k): v for k, v in json.load(open(LAY)).items()}
class DarpMap:
    """The same map, cut into DARP regions instead of the four rectangles."""
    def __init__(s, w, paths):
        s.c, s.setting, s.world, s.n, s.total = w.c, w.setting, w.world, w.n, w.total; s.tracks = {}; ix = {}
        for c in w.world.cells: g = c.grid - 1; ix[c.row + 13*(g//2), c.column + 13*(g % 2)] = c
        for k, p in enumerate(paths, 1): s.tracks[k] = Track(s.c, w.world, types.SimpleNamespace(id=k), s.route([ix[tuple(z)] for z in p]))
        assert sum(t.n for t in s.tracks.values()) == s.n and abs(sum(t.total for t in s.tracks.values()) - s.total) < 1e-6
    def route(s, cells):
        c, O, prev, d0 = s.c, [], None, None
        for x in cells:
            p = x.center
            if prev:
                q = prev.center; d = (np.sign(round(p[0]-q[0], 6)), np.sign(round(p[1]-q[1], 6)))
                if d0 is not None and d != d0: O.append(hold("turn", q, c.turn_90_s, "turn"))
                O.append(motion("scan", q, p, c.survey_speed_mps, "survey")); d0 = d
            O.append(hold("capture", p, 0., "survey", x.id))
            for t in s.world.followups.get(x.id, ()):
                if p != t.point: O += [hold("turn", p, c.turn_90_s, "turn"), motion("observation_transit", p, t.point, c.survey_speed_mps, "survey")]
                O.append(hold("observation", t.point, c.observation_dwell_s, "hover", t.id))
                if p != t.point: O += [hold("turn", t.point, 2*c.turn_90_s, "turn"), motion("observation_transit", t.point, p, c.survey_speed_mps, "survey"), hold("turn", p, c.turn_90_s, "turn")]
            prev = x
        return tuple(O)
    def split(s, a): return [(g, 0, t.n) for g, t in s.tracks.items()]
def darp(w, a, n, paths, pay="", mbps=.5):
    d = DarpMap(w, paths); link = F.Link(payload=pay, mbps=mbps); return F.Mission(d, a, n-a, link=link).run(), link, d
# ---------- CBBA over survey strips, repeated whenever a drone becomes free or ready
class Cbba(F.Mission):
    LT = 3
    def __init__(s, w, a, r, lam, **k):
        super().__init__(w, a, r, assignment=[], **k); s.cap = a; s.lam = lam; s.todo = [(g, lo, hi) for g, t in w.tracks.items() for lo, hi in zip(t.strips, t.strips[1:])]; c = s.config; Z = []
        for g, lo, hi in s.todo: t = w.tracks[g]; o = t.offset[lo]; Z.append((*t.entry[lo], *t.points[hi-1], t.seconds[hi]-o[0], t.joules[hi]-o[1], t.amount(lo, hi), t.ret(t.points[hi-1]) + c.safe_j + s.save_j))
        s.Z = np.array(Z); s.open = np.ones(len(Z), bool)
    def fulfilled(s, u, leg): s.release.append(u.id)
    def dispatch(s): pass
    def value(s, st, seq):
        """Time-discounted reward of a path; seq columns are task indices, one row per candidate path. Infeasible paths give -inf."""
        c = s.config; t = np.full(len(seq), st[0]); x = np.full(len(seq), st[1]); y = np.full(len(seq), st[2]); j = np.full(len(seq), st[3]); S = np.zeros(len(seq)); D = c.deadline_s
        for k in range(seq.shape[1]):
            z = s.Z[seq[:, k]]; tr = np.hypot(z[:, 0]-x, z[:, 1]-y)/c.travel_speed_mps; t = t + tr; j = j - tr*c.power_w["travel"] - z[:, 5]; part = np.clip((D - t)/z[:, 4], 0, 1); t = t + z[:, 4]*part
            S = np.where((j >= z[:, 7]) & (part > 0), S + z[:, 6]*part*s.lam**(t/D), -np.inf); x, y = z[:, 2], z[:, 3]
        return S
    def auction(s, agents):
        n, m = len(agents), len(s.Z); win = np.full(m, -1); bid = np.zeros(m); B = [[] for _ in agents]; P = [[] for _ in agents]; Y = [[] for _ in agents]; opened = s.open
        for _ in range(500):
            new = [(win[j], bid[j]) for j in range(m)]; moved = False; offers = []
            for i, st in enumerate(agents):
                while len(B[i]) < s.LT:
                    J = np.array([j for j in np.where(opened)[0] if j not in B[i]], int)
                    if not len(J): break
                    base = s.value(st, np.array([P[i]], int))[0] if P[i] else 0.; best = np.full(len(J), -np.inf); at = np.zeros(len(J), int)
                    for q in range(len(P[i]) + 1):
                        seq = np.array([P[i][:q] + [0] + P[i][q:]]*len(J), int); seq[:, q] = J; v = s.value(st, seq) - base; u = v > best + 1e-12; best[u] = v[u]; at[u] = q
                    if Y[i]: best = np.minimum(best, Y[i][-1])                              # diminishing bids, as CBBA requires
                    good = (best > 1e-9) & ((best > bid[J] + 1e-9) | ((abs(best - bid[J]) <= 1e-9) & (i < win[J])))
                    if not good.any(): break
                    k = int(np.argmax(np.where(good, best, -np.inf))); j = int(J[k]); B[i].append(j); P[i].insert(int(at[k]), j); Y[i].append(float(best[k])); moved = True
                offers += [(j, y, i) for j, y in zip(B[i], Y[i])]
            w2 = np.full(m, -1); b2 = np.zeros(m)
            for j, y, i in offers:
                if y > b2[j] + 1e-9 or w2[j] < 0 or (abs(y - b2[j]) <= 1e-9 and i < w2[j]): w2[j], b2[j] = i, y
            for i in range(n):                                                              # outbid: drop that task and all added after it
                k = next((k for k, j in enumerate(B[i]) if w2[j] != i), None)
                if k is not None:
                    moved = True
                    for j in B[i][k:]:
                        if w2[j] == i: w2[j], b2[j] = -1, 0.
                    drop = set(B[i][k:]); B[i], Y[i] = B[i][:k], Y[i][:k]; P[i] = [j for j in P[i] if j not in drop]
            win, bid = w2, b2
            if not moved: return P
        raise RuntimeError("CBBA did not converge")
    def review(s):
        air = sorted(s.release); s.release.clear()
        if s.now >= s.config.deadline_s:
            for i in air: s.depart(s.vehicles[i], "complete")
            return
        ground = s.order()[:max(0, s.cap - len(s.busy) - len(air))]; free = air + ground; busy = sorted(s.busy)
        if not free: return
        A = [(s.now, *s.vehicles[i].point, s.vehicles[i].pack.joules) for i in free] + [(s.busy[i].finish, *s.busy[i].point, s.busy[i].left_j) for i in busy]
        for i, p in zip(free, s.auction(A)):
            u = s.vehicles[i]; leg = None
            if p: g, lo, hi = s.todo[p[0]]; leg = s.project(u, F.Request(g, lo, hi), "initial")
            if leg and leg.reason != "battery": s.open[p[0]] = False; s.attach(u, leg, field=i in air)
            elif i in air: s.depart(u, "complete")
def cbba(w, a, n, lam): link = F.Link(payload="", mbps=.5); return Cbba(w, a, n-a, lam, link=link).run(), link, w
# ---------- objects found, with the condition looked up per cell
def score(log, w, cond, rule, photos, link=None):
    """rule 'cold': every flight starts untrained. 'memory': a drone keeps all it learned itself, per condition, also after a battery swap.
    'share': as memory, plus the most trained checkpoint any drone has uploaded for that condition."""
    mem = {}; leg = {}; T, V, R = [], [], []; fa = area = 0.; cells = 0; total = sum(t.weight_wu for k, t in w.world.tasks.items() if k[0] != "B"); acked = {}; pend = {}; last = {}
    for e in log:
        u, k = e["u"], e["e"]
        if k == "assign":
            if rule == "cold": mem[u] = {}
            leg[u] = (e["arrival"], [x for t, x in acked.values() if t <= e["t"] + 1e-9] + ([pend[e["version"]]] if e["version"] in pend else []))
        elif k == "work":
            arr, repo = leg.pop(u); t = w.tracks[e["g"]]; m = mem.setdefault(u, {})
            if rule == "share":
                for c, n in repo: m[c] = max(m.get(c, 0), n)
            for i in range(e["lo"], e["end"]):
                key = t.keys[i]
                if key[0] == "B": continue
                x = w.world.tasks[key]; c = cond[x.grid]; n = m.get(c, 0); q = M.curve(c, n + photos/2); m[c] = n + photos; last[u] = c; a = x.weight_wu
                T.append(arr + t.seconds[i+1] - t.offset[e["lo"]][0]); V.append(a*q[0]); R.append(a); fa += q[1]; cells += 1
        elif k == "recover" and rule == "share" and e["version"] and e["size"] and u in last: pend[e["version"]] = (last[u], mem[u][last[u]])
        elif k == "ack" and e["version"] in pend: acked[e["version"]] = (e["t"], pend.pop(e["version"]))
    o = np.argsort(T); T = np.array(T)[o]; V = np.cumsum(np.array(V)[o])/total; R = np.cumsum(np.array(R)[o])/total
    return dict(found=float(V[-1]), area=float(R[-1]), fa=fa/cells, t30=next((float(x) for x, y in zip(T, V) if y >= .30), None))
def coverage(log, w):
    """When 95% of the area was surveyed, and whether all of it was."""
    T, A = [], []; leg = {}; total = sum(t.weight_wu for k, t in w.world.tasks.items() if k[0] != "B")
    for e in log:
        if e["e"] == "assign": leg[e["u"]] = e["arrival"]
        elif e["e"] == "work":
            t = w.tracks[e["g"]]
            for i in range(e["lo"], e["end"]):
                if t.keys[i][0] != "B": T.append(leg[e["u"]] + t.seconds[i+1] - t.offset[e["lo"]][0]); A.append(w.world.tasks[t.keys[i]].weight_wu)
    o = np.argsort(T); T = np.array(T)[o]; A = np.cumsum(np.array(A)[o])/total; k = np.searchsorted(A, .95 - 1e-9); return dict(t95=float(T[k]) if k < len(T) else None, full=bool(A[-1] > 1 - 1e-9))
