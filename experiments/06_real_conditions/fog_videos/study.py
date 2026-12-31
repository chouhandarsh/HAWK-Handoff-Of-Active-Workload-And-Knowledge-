"""VisDrone v2. Uses the COCO study's maturity.py unchanged; inputs, folders, start weights, statistics and step size are set here.
python study.py smoke | dev | confirm | identify | ab | handoff      Finished work is skipped, so every stage can be started again."""
import hashlib, json, multiprocessing as mp, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/06_real_conditions/fog_videos"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); CODE = REPO/"experiments/02_knowledge_value"; BASE = R/"ContinualTTA_ObjectDetection"
sys.path.insert(0, str(CODE)); import warnings; warnings.filterwarnings("ignore")
import numpy as np
import maturity as M
from prepare import DIRS
F = V/"frozen"; M.FROZEN = F; RAW = M.RAW = V/"raw"; CACHE = V/"cache"; RES = V/"results"
read = lambda p: json.loads(Path(p).read_text())
def write(p, o):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp"); t.write_text(json.dumps(o, indent=1)); t.replace(p)
P = read(F/"protocol.json")
for n, h in P["files"].items(): assert hashlib.sha256((F/n).read_bytes()).hexdigest() == h, f"frozen file changed: {n}"
CAT = read(F/"images.json"); ORD = {(k.split("|")[0] + "_adapt", int(k.split("|")[1])): v for k, v in read(F/"orders.json").items()}
GT = read(F/"annotations.json"); COND = {c["name"]: c for c in P["environment_conditions"]}; NAMES = list(COND); SYN = NAMES[1:]; SEEDS = P["order_seeds"]
KEEP = {c["id"] for c in GT["categories"]}; MS, RMS = tuple(P["milestones"]), tuple(P["recovery_milestones"]); VARIANTS = P["variants"]
say = lambda m: print(f"=== {time.strftime('%F %T')} {m}", flush=True)
mean = lambda v: sum(v)/len(v)

# ---- settings: drone detector, drone statistics, chosen step size
WEIGHTS, STATS, CURRENT = V/"source.pth", V/"source_stats.pt", ["published"]
_configuration = M.configuration
def configuration(*a, **k):
    cfg = _configuration(*a, **k); v = VARIANTS[CURRENT[0]]; cfg.defrost(); cfg.MODEL.WEIGHTS = str(WEIGHTS)
    cfg.TEST.ADAPTATION.SOURCE_FEATS_PATH = str(STATS); cfg.TEST.ADAPTATION.EMA_GAMMA = v["gamma"]; cfg.TEST.ADAPTATION.ALPHA_FOREGROUND = v["foreground"]
    cfg.freeze(); return cfg
M.configuration = configuration

# ---- images
def pixels(row, cond, fmt="BGR", size=(800, 1333)):
    """Decode, corrupt at full resolution (seeded per image), BGR, resize."""
    from PIL import Image, ImageOps
    from detectron2.data import transforms
    from controlled_corruption import transform_rgb
    with Image.open(DIRS[row["split"]]/"images"/row["file_name"]) as im: rgb = np.array(ImageOps.exif_transpose(im).convert("RGB"))
    assert rgb.shape[:2] == (row["height"], row["width"]), row
    if cond["corruption"]: rgb = np.asarray(transform_rgb(rgb, cond["corruption"], cond["severity"], row["id"], P)).astype(np.uint8)
    if fmt == "BGR": rgb = rgb[:, :, ::-1].copy()
    out = transforms.ResizeShortestEdge(size[0], size[1], "choice").get_transform(rgb).apply_image(rgb); assert out.dtype == np.uint8
    return np.ascontiguousarray(out.transpose(2, 0, 1))
def cached(row, cond, *a):
    p = CACHE/cond["name"]/f"{row['id']}.npy"
    if not p.exists():
        x = pixels(row, cond, *a); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_name(f"{row['id']}.{os.getpid()}.tmp")
        with open(t, "wb") as f: np.save(f, x)
        t.replace(p)
    return np.load(p)
class Inputs:
    archive = None
    def __init__(self, cfg, base, rows, protocol):
        self.rows = {r["id"]: r for r in rows}; self.a = (cfg.INPUT.FORMAT, (cfg.INPUT.MIN_SIZE_TEST, cfg.INPUT.MAX_SIZE_TEST)); assert self.a == ("BGR", (800, 1333)), self.a
    def image(self, i, cond):
        import torch
        r = self.rows[i]; return dict(image_id=i, height=r["height"], width=r["width"], image=torch.from_numpy(cached(r, cond, *self.a)))
M.Inputs = Inputs
def warm(j): r, c = j; (CACHE/c["name"]/f"{r['id']}.npy").exists() or cached(r, c); return 1
def warm_rows(keys, conds=NAMES):
    jobs = [(r, COND[c]) for c in conds for k in keys for r in CAT[k] if not (CACHE/c/f"{r['id']}.npy").exists()]
    if not jobs: return
    t = time.time()
    with ProcessPoolExecutor(10, mp_context=mp.get_context("spawn")) as pool: list(pool.map(warm, jobs, chunksize=8))
    say(f"prepared {len(jobs)} images in {time.time()-t:.0f} s")

# ---- scoring (stored beside each prediction file)
def score_file(j):
    p, phase = j; p = Path(p); f = p.with_name(p.stem + ".score.json")
    if not f.exists():
        from score import coco_score
        write(f, coco_score(GT, [r["id"] for r in CAT[phase + "_panel"]], [x for x in read(p) if x["category_id"] in KEEP]))
    return read(f)
def scores(jobs):
    with ProcessPoolExecutor(5, mp_context=mp.get_context("spawn")) as pool: return list(pool.map(score_file, [(str(p), ph) for p, ph in jobs]))
def folder(phase, c, s, v=None): return RAW/"maturity"/phase/c/(v or CURRENT[0])/str(s)
def adapt(phase, c, s, ms=None):
    d = folder(phase, c, s); ms = ms or MS
    if not (d/"complete.json").exists(): say(f"{phase} {c} {CURRENT[0]} order {s}"); M.trajectory(BASE, P, CAT, ORD, COND[c], phase, s, P["batch"], ms, False, CURRENT[0])
    return d
def curves(phase, items, ms):
    """{item: [AP at each milestone]}"""
    r = iter(scores([(folder(phase, c, s, v)/f"{n:04d}_target.json", phase) for c, s, v in items for n in ms])); return {k: [next(r)["AP"] for _ in ms] for k in items}
def detector():
    m, _ = M.build(M.configuration(BASE, 2, RAW/"source")); return m
def predict(model, c, out):
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True); cfg = M.configuration(BASE, 2, RAW/"source")
        M.write_json(out, M.inspect_predictions(model, Inputs(cfg, BASE, CAT["confirm_panel"], P), [r["id"] for r in CAT["confirm_panel"]], COND[c], 2))
def payload(c, s):
    import torch
    return torch.load(folder("confirm", c, s)/"1000_adapter.pth", map_location="cpu", weights_only=True)
def choose(): CURRENT[0] = read(RES/"development.json")["chosen"]

# ---- stages
def dev():
    warm_rows(["dev_adapt", "dev_panel"]); items = []
    for c in NAMES:
        for v in VARIANTS: CURRENT[0] = v; adapt("dev", c, 1729); items.append((c, 1729, v))
    a = curves("dev", items, MS); g = {v: {c: dict(source=a[c, 1729, v][0], G512=a[c, 1729, v][1]-a[c, 1729, v][0], G1000=a[c, 1729, v][2]-a[c, 1729, v][0]) for c in NAMES} for v in VARIANTS}
    avg = {v: mean([g[v][c]["G1000"] for c in SYN]) for v in VARIANTS}; best = max(avg, key=avg.get)
    write(RES/"development.json", dict(gains=g, average=avg, chosen=best, handoff=[c for c in SYN if g[best][c]["G1000"] >= 1]))
    for v in VARIANTS: print(f"DEV {v:18s} average {avg[v]:+.2f} | " + "  ".join(f"{c} {g[v][c]['G512']:+.2f}/{g[v][c]['G1000']:+.2f}" for c in NAMES), flush=True)
    say(f"chosen setting: {best}")
def confirm():
    choose(); warm_rows(["confirm_adapt", "confirm_panel"])
    for s in SEEDS:
        for c in NAMES: adapt("confirm", c, s)
        a = curves("confirm", [(c, s, CURRENT[0]) for c in NAMES], MS); print(f"HELD-OUT order {s}: " + "  ".join(f"{c} {v[0]:.2f} {v[1]-v[0]:+.2f}/{v[2]-v[0]:+.2f}" for (c, _, _), v in a.items()), flush=True)
def features(model, ids, c, rows):
    """Mean image features of the frozen detector (no adapter, no labels)."""
    import torch
    inp = Inputs(M.configuration(BASE, 2, RAW/"source"), BASE, rows, P); out = []
    with torch.no_grad():
        for i in range(0, len(ids), 2):
            f = model.backbone(model.preprocess_image([inp.image(j, COND[c]) for j in ids[i:i+2]]).tensor); f = f[0] if isinstance(f, tuple) else f
            out.append({k: v.mean(dim=[2, 3]).cpu() for k, v in f.items()})
    return {k: torch.cat([o[k] for o in out]) for k in out[0]}
def identify():
    """Which condition is this? Nearest stored signature (Gaussian distance with the source covariance)."""
    import torch
    if (RES/"identification.json").exists(): return
    choose(); warm_rows(["confirm_recovery"]); model = detector(); st = torch.load(STATS, map_location="cpu", weights_only=True)["gl"]; prec = {k: torch.linalg.inv((c + torch.eye(len(m))*c.max()/30).double()) for k, (m, c) in st.items()}
    sig = {c: {k: v.double().mean(0) for k, v in features(model, ORD["confirm_adapt", 1729][:256], c, CAT["confirm_adapt"]).items()} for c in NAMES}; torch.save(sig, RES/"signatures.pt")
    qids = ORD["recovery_adapt", 1729]; q = {c: features(model, qids, c, CAT["confirm_recovery"]) for c in NAMES}; at = {i: n for n, i in enumerate(qids)}; rng = np.random.default_rng(20261226); res, first = {}, {}
    near = lambda x: min(NAMES, key=lambda c: sum(float((x[k]-sig[c][k]) @ prec[k] @ (x[k]-sig[c][k])) for k in x))
    for n in (1, 4, 16, 32):
        t = {c: {} for c in NAMES}
        for c in NAMES:
            for _ in range(300):
                pick = rng.integers(0, len(qids) - n + 1); g = near({k: v[pick:pick+n].double().mean(0) for k, v in q[c].items()}); t[c][g] = t[c].get(g, 0) + 1
        res[n] = dict(accuracy=100*mean([t[c].get(c, 0)/300 for c in NAMES]), confusion=t)
    for c in NAMES:
        for s in SEEDS: i = [at[x] for x in ORD["recovery_adapt", s][:16]]; first[f"{c}|{s}"] = near({k: v[i].double().mean(0) for k, v in q[c].items()})
    write(RES/"identification.json", dict(windows=res, chosen_from_first_16=first)); print("IDENTIFICATION " + "  ".join(f"{n} images {r['accuracy']:.1f}%" for n, r in res.items()), flush=True)
def ab():
    """Every adapter on every condition."""
    choose(); model = detector()
    for s in SEEDS:
        jobs = []
        for a in NAMES:
            p = payload(a, s)
            for c in NAMES:
                f = RAW/"ab"/str(s)/f"{a}_on_{c}.json"; jobs.append((a, c, f if a != c else folder("confirm", c, s)/"1000_target.json"))
                if a != c and not f.exists(): M.restore(model, p); predict(model, c, f)
        r = scores([(f, "confirm") for _, _, f in jobs]); src = curves("confirm", [(c, s, CURRENT[0]) for c in NAMES], (0,))
        write(RES/f"ab_{s}.json", {f"{a}|{c}": x["AP"] - src[c, s, CURRENT[0]][0] for (a, c, _), x in zip(jobs, r)}); say(f"A/B matrix order {s} done")
def handoff():
    import torch
    choose(); todo = read(RES/"development.json")["handoff"]; say(f"handoff conditions: {todo}"); warm_rows(["confirm_recovery"], todo)
    build, start = M.build, M.panel_at_start
    for s in SEEDS:
        for c in todo:
            adapt("recovery", c, s, RMS); donor = folder("confirm", c, s); p = payload(c, s)
            def with_payload(*a, **k): m, o = build(*a, **k); M.restore(m, p); return m, o
            M.build = with_payload; M.panel_at_start = lambda m, i, pn, st, cfg, *a: M.inspect_predictions(m, i, pn, st, cfg.SOLVER.IMS_PER_BATCH_TEST)
            try: d = adapt("handoff", c, s, RMS)
            finally: M.build, M.panel_at_start = build, start
            assert read(d/"0000_target.json") == read(donor/"1000_target.json"), "restored detector differs"
        if todo:
            k = [(c, s, CURRENT[0]) for c in todo]; x, y = curves("recovery", k, RMS), curves("handoff", k, RMS)
            write(RES/f"handoff_{s}.json", {c: dict(cold=x[c, s, CURRENT[0]], transfer=y[c, s, CURRENT[0]]) for c in todo}); say(f"handoff order {s} done")
def smoke():
    """The whole chain on a few images, with a 60-iteration detector. Numbers mean nothing; only errors and speed matter."""
    import torch
    global RAW, RES, WEIGHTS, STATS, CACHE, MS, RMS
    import source
    S = V/"smoke"; S.mkdir(exist_ok=True); WEIGHTS, STATS, RAW, RES = V/"source_smoke/model_final.pth", S/"stats.pt", S/"raw", S/"results"; M.RAW = RAW; RES.mkdir(exist_ok=True)
    source.stats(200, WEIGHTS, STATS); big = max((r for k in CAT for r in CAT[k]), key=lambda r: r["width"]*r["height"])
    for c in NAMES: t = time.time(); x = pixels(big, COND[c]); print(f"  {c:16s}{time.time()-t:5.1f} s for the largest image {big['width']}x{big['height']}, mean pixel {x.mean():.0f}", flush=True)
    for k in ("dev", "confirm", "recovery", "handoff"): CAT[k + "_panel"] = CAT[k + "_panel"][:12]
    for k in ("dev_adapt", "confirm_adapt", "confirm_recovery"): CAT[k] = CAT[k][:32]
    for p, k in (("recovery", "confirm_recovery"), ("handoff", "confirm_recovery")): CAT[p + "_adapt"] = CAT[k]
    for (k, s) in list(ORD): ORD[k, s] = [r["id"] for r in CAT[k]]
    P["order_seeds"] = SEEDS[:] = [1729]; MS, RMS = (0, 16, 32), (0, 8, 16)
    globals()["payload"] = lambda c, s: torch.load(folder("confirm", c, s)/"0032_adapter.pth", map_location="cpu", weights_only=True)
    global folder, scores
    base_folder = folder
    def alias(d):
        a, b = d/"0032_target.json", d/"1000_target.json"
        if a.exists() and not b.exists(): b.write_bytes(a.read_bytes())
        return d
    folder = lambda *a: alias(base_folder(*a))
    scores = lambda jobs: [__import__("score").coco_score(GT, [r["id"] for r in CAT[ph + "_panel"]], [x for x in read(p) if x["category_id"] in KEEP]) for p, ph in jobs]
    dev(); d = read(RES/"development.json"); d["handoff"] = ["fog_3"]; write(RES/"development.json", d)
    m = read(base_folder("dev", "fog_3", 1729, "gentle")/"0032_measurement.json"); print("adapt", m["wall_s"]/32, "s/image, adapter change", m["adapter_l2"], "bytes", m["bytes"])
    confirm(); identify(); ab(); handoff(); print("SMOKE OK", flush=True)
if __name__ == "__main__":
    M.initialize_imports(BASE); RES.mkdir(exist_ok=True); os.environ["MPLCONFIGDIR"] = str(V/".mpl"); globals()[sys.argv[1]]()
