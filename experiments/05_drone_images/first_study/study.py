"""VisDrone knowledge-handoff study. Uses the COCO study's maturity.py unchanged; only inputs, folders and start weights are replaced.
Usage: python study.py cache|smoke|run"""
import hashlib, json, multiprocessing as mp, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; V = REPO/"results/05_drone_images/first_study"; R = Path(__import__("os").environ.get("HAWK_DATA", REPO/"data")); CODE = REPO/"experiments/02_knowledge_value"; BASE = R/"ContinualTTA_ObjectDetection"
sys.path.insert(0, str(CODE)); import warnings; warnings.filterwarnings("ignore")
import numpy as np
import maturity as M
F = V/"frozen"; M.FROZEN = F; RAW = M.RAW = V/"raw"; CACHE = V/"cache"
read = lambda p: json.loads(Path(p).read_text())
def write(p, o):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp"); t.write_text(json.dumps(o, indent=1)); t.replace(p)
P = read(F/"protocol.json")
for n, h in P["files"].items(): assert hashlib.sha256((F/n).read_bytes()).hexdigest() == h, f"frozen file changed: {n}"
CAT = read(F/"images.json"); ORD = {(k.split("|")[0] + "_adapt", int(k.split("|")[1])): v for k, v in read(F/"orders.json").items()}
GT = read(F/"annotations.json"); COND = {c["name"]: c for c in P["environment_conditions"]}; NAMES = list(COND); SEEDS = P["order_seeds"]
KEEP = {c["id"] for c in GT["categories"]}; MS, RMS = tuple(P["milestones"]), tuple(P["recovery_milestones"])
IMG = dict(train=R/"visdrone/VisDrone2019-DET-train/images", val=R/"visdrone/VisDrone2019-DET-val/images")

def pixels(row, cond, fmt="BGR", size=(800, 1333)):
    """Same steps as the COCO study: decode, corrupt at full resolution (seeded per image), BGR, resize."""
    from PIL import Image, ImageOps
    from detectron2.data import transforms
    from controlled_corruption import transform_rgb
    with Image.open(IMG[row["split"]]/row["file_name"]) as im: rgb = np.array(ImageOps.exif_transpose(im).convert("RGB"))
    assert rgb.shape[:2] == (row["height"], row["width"]), row
    if cond["corruption"]: rgb = transform_rgb(rgb, cond["corruption"], cond["severity"], row["id"], P)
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
        self.rows = {r["id"]: r for r in rows}; self.a = (cfg.INPUT.FORMAT, (cfg.INPUT.MIN_SIZE_TEST, cfg.INPUT.MAX_SIZE_TEST))
        assert self.a == ("BGR", (800, 1333)), self.a
    def image(self, i, cond):
        import torch
        r = self.rows[i]; return dict(image_id=i, height=r["height"], width=r["width"], image=torch.from_numpy(cached(r, cond, *self.a)))
M.Inputs = Inputs

def ap(preds, phase, full=False):
    from score import coco_score
    s = coco_score(GT, [r["id"] for r in CAT[phase + "_panel"]], [p for p in (preds if isinstance(preds, list) else read(preds)) if p["category_id"] in KEEP])
    return s if full else s["AP"]
def folder(phase, c, s, variant="published"): return RAW/"maturity"/phase/c/variant/str(s)
def adapt(phase, c, s, ms=MS, clean=False, variant="published"):
    d = folder(phase, c, s, variant)
    if not (d/"complete.json").exists():
        print(f"=== {time.strftime('%F %T')} {phase} {c} order {s}", flush=True)
        M.trajectory(BASE, P, CAT, ORD, COND[c], phase, s, P["batch"], ms, clean, variant)
    return d
def gains(phase, c, seeds):
    out = {}
    for s in seeds:
        d = folder(phase, c, s); f = d/"gains.json"
        if not f.exists():
            a = [ap(d/f"{n:04d}_target.json", phase, True) for n in MS]
            g = dict(source=a[0]["AP"], G512=a[1]["AP"]-a[0]["AP"], G1000=a[2]["AP"]-a[0]["AP"], full=a)
            if (d/"1000_clean.json").exists(): g["clean_change"] = ap(d/"1000_clean.json", phase) - ap(d/"0000_clean.json", phase)
            write(f, g)
        out[s] = read(f)
    return out
def qualifies(g):
    v = list(g.values()); m = lambda k: sum(x[k] for x in v)/len(v)
    return len(v) == 3 and m("G512") >= 1 and m("G1000") >= 1 and all(x["G1000"] > 0 for x in v)

def handoff(c, s):
    """P3: a fresh detector receives the outgoing UAV's adapter, then keeps adapting with a new optimizer and new alignment statistics."""
    import torch
    donor = folder("confirm", c, s); payload = torch.load(donor/"1000_adapter.pth", map_location="cpu", weights_only=True)
    build, start = M.build, M.panel_at_start
    def with_payload(*a, **k): m, o = build(*a, **k); M.restore(m, payload); return m, o
    M.build = with_payload; M.panel_at_start = lambda m, i, p, st, cfg, *a: M.inspect_predictions(m, i, p, st, cfg.SOLVER.IMS_PER_BATCH_TEST)
    try: d = adapt("handoff", c, s, RMS)
    finally: M.build, M.panel_at_start = build, start
    same = read(d/"0000_target.json") == read(donor/"1000_target.json"); write(d/"restore_check.json", dict(identical_predictions=same)); assert same, "restored detector differs"

def cache():
    from concurrent.futures import ProcessPoolExecutor
    first = [r for k in ("dev_adapt", "dev_panel", "confirm_panel") for r in CAT[k]]; jobs = [(r, COND[c]) for c in NAMES for r in first]
    t = time.time(); pool = ProcessPoolExecutor(12, mp_context=mp.get_context("spawn"))
    for i, _ in enumerate(pool.map(warm, jobs, chunksize=8), 1):
        if i % 2000 == 0: print(f"images prepared {i}/{len(jobs)} {time.time()-t:.0f} s", flush=True)
    pool.shutdown()
def warm(j): cached(*j); return 1
def warm_rows(keys, conds):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(12, mp_context=mp.get_context("spawn")) as pool: list(pool.map(warm, [(r, COND[c]) for c in conds for k in keys for r in CAT[k]], chunksize=8))

def smoke():
    import torch
    global RAW
    RAW = M.RAW = V/"raw_smoke"; big = sorted((r for k in CAT for r in CAT[k]), key=lambda r: -r["width"]*r["height"])[0]; print("largest image", big["width"], big["height"])
    for c in NAMES: t = time.time(); x = pixels(big, COND[c]); print(f"  {c:20s} {time.time()-t:5.2f} s per image, output {x.shape}", flush=True)
    panel = {k: CAT[k + "_panel"] for k in ("dev", "confirm", "recovery", "handoff")}
    for k in panel: CAT[k + "_panel"] = panel[k][:8]
    for c in ("clean", "motion_blur_1"):
        t = time.time(); d = adapt("confirm", c, 1729, (0, 8, 16), True); m = read(d/"0016_measurement.json"); print(f"{c}: {time.time()-t:.0f} s, peak {m['peak']/2**30:.2f} GiB, adapter change {m['adapter_l2']:.4f}, adapt {m['wall_s']/16:.3f} s/image", flush=True)
    # stop and resume: 8 images, then continue to 16, must equal the uninterrupted run
    d1 = folder("confirm", "motion_blur_1", 1729); calls = M.save_resume
    class Stop(Exception): pass
    def stopping(path, model, opt, step, c): calls(path, model, opt, step, c); (_ for _ in ()).throw(Stop()) if step == 8 else None
    M.save_resume = stopping
    try: adapt("confirm", "motion_blur_1", 1729, (0, 8, 16), True, "resumed")
    except Stop: pass
    M.save_resume = calls; d2 = adapt("confirm", "motion_blur_1", 1729, (0, 8, 16), True, "resumed")
    a, b = (torch.load(d/"0016_adapter.pth", weights_only=True) for d in (d1, d2)); assert (d2/"complete.json").exists()
    print("resume: largest weight difference", max(float((a[k]-b[k]).abs().max()) for k in a), "| same predictions", read(d1/"0016_target.json") == read(d2/"0016_target.json"))
    # restore into a fresh model
    cfg = M.configuration(BASE, 2, RAW/"x"); model, _ = M.build(cfg); M.restore(model, a); ids = [r["id"] for r in CAT["confirm_panel"]]
    same = M.inspect_predictions(model, Inputs(cfg, BASE, CAT["confirm_panel"], P), ids, COND["motion_blur_1"], 2) == read(d1/"0016_target.json"); assert same; print("restore into a fresh detector: identical predictions")
    print("SMOKE OK")

def run():
    from subprocess import run as sh
    say = lambda m: print(f"=== {time.strftime('%F %T')} {m}", flush=True)
    say("STAGE 1 source accuracy, all conditions")
    import torch; cfg = M.configuration(BASE, 2, RAW/"source"); model = None; src = read(V/"results/source.json") if (V/"results/source.json").exists() else {}
    for phase in ("dev", "confirm"):
        for c in NAMES:
            f = RAW/"source_panels"/phase/"R50/batch2"/f"{c}.json"
            if not f.exists():
                if model is None: model, _ = M.build(cfg)
                M.write_json(f.parent.mkdir(parents=True, exist_ok=True) or f, M.inspect_predictions(model, Inputs(cfg, BASE, CAT[phase + "_panel"], P), [r["id"] for r in CAT[phase + "_panel"]], COND[c], 2))
            if f"{phase}|{c}" not in src: src[f"{phase}|{c}"] = ap(f, phase, True); write(V/"results/source.json", src)
            print(f"source {phase:8s}{c:20s} AP {src[f'{phase}|{c}']['AP']:.2f}", flush=True)
    del model; torch.cuda.empty_cache()
    say("STAGE 2 development"); dev = {}
    for c in NAMES:
        adapt("dev", c, 1729); g = gains("dev", c, [1729])
        if c == "clean" or min(g[1729]["G512"], g[1729]["G1000"]) >= 1:
            for s in SEEDS[1:]: adapt("dev", c, s)
            g = gains("dev", c, SEEDS)
        dev[c] = g; print(f"DEV {c:20s} " + "  ".join(f"{s}: {x['G512']:+.2f}/{x['G1000']:+.2f}" for s, x in g.items()) + ("  QUALIFIES" if qualifies(g) else ""), flush=True)
    mean = lambda g: sum(x["G1000"] for x in g.values())/len(g)
    good = [c for c in NAMES if qualifies(dev[c])]; gate = bool(good); best = max(NAMES[1:], key=lambda c: mean(dev[c]))
    held = NAMES[:1] + [c for c in NAMES[1:] if c in good] if gate else ["clean", best]
    chosen = max(good, key=lambda c: mean(dev[c])) if gate else None
    write(V/"results/decision.json", dict(qualified=good, held_out=held, handoff_condition=chosen, gate_passed=gate)); say(f"STAGE 3 held-out: {held}")
    warm_rows(["confirm_adapt"], held)
    for s in SEEDS:
        for c in held: adapt("confirm", c, s, MS, True); g = gains("confirm", c, [s])[s]; print(f"HELD-OUT {c:20s} order {s}: {g['G512']:+.2f}/{g['G1000']:+.2f}", flush=True)
    if gate:
        say("STAGE 4 natural adapters on corrupted images"); cross = read(V/"results/natural_on_corrupted.json") if (V/"results/natural_on_corrupted.json").exists() else {}
        model, _ = M.build(cfg); ids = [r["id"] for r in CAT["confirm_panel"]]; inp = Inputs(cfg, BASE, CAT["confirm_panel"], P)
        for c in NAMES[1:]:
            for s in SEEDS:
                k = f"{c}|{s}"
                if k in cross: continue
                M.restore(model, torch.load(folder("confirm", "clean", s)/"1000_adapter.pth", map_location="cpu", weights_only=True))
                cross[k] = ap(M.inspect_predictions(model, inp, ids, COND[c], 2), "confirm") - src[f"confirm|{c}"]["AP"]; write(V/"results/natural_on_corrupted.json", cross); print(f"natural adapter on {k}: {cross[k]:+.2f}", flush=True)
        del model; torch.cuda.empty_cache()
        say(f"STAGE 5 handoff under {chosen}"); warm_rows(["confirm_recovery"], [chosen])
        for s in SEEDS: adapt("recovery", chosen, s, RMS); handoff(chosen, s)
    say("STAGES COMPLETE")
if __name__ == "__main__":
    M.initialize_imports(BASE); os.environ["MPLCONFIGDIR"] = str(V/".mpl"); {"cache": cache, "smoke": smoke, "run": run}[sys.argv[1]]()
