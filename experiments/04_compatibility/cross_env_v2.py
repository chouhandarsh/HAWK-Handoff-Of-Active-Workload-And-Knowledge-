"""(v2: phase/donor/receiver arguments) Cross-environment knowledge transfer: does a donor's adapted knowledge help or hurt in another environment?

Evaluation only (no adaptation). For every receiver environment r, the corrupted development panel is
built once; then the frozen source detector and every donor adapter (donor environment d, order seed s,
captured after 1,000 adaptation images in the published study) are evaluated on it.
Also computes the HAWK paper's environmental compatibility K = exp(-D_sym / tau) (Eqs. 26-27) between
each donor's acquisition images and each receiver's descriptor images, from frozen-source backbone features.

Read-only on the original study. Writes only under --out.
Usage:  python cross_env.py --code <study code dir> --legacy <ContinualTTA repo> [--out raw]
"""
import argparse, hashlib, json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / "results/02_knowledge_value"   # frozen inputs are shared with experiment 02
DONORS = ["motion_blur_1", "motion_blur_5", "frost_5", "snow_1", "brightness_5", "archive_fog"]
RECEIVERS = ["clean"] + DONORS
SEEDS = [1729, 2718, 31415]
DESCRIPTOR_IMAGES = 32


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8"); t.replace(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--code", type=Path, required=True, help="folder holding maturity.py etc. and inputs/val2017.zip")
    ap.add_argument("--legacy", type=Path, required=True, help="ContinualTTA_ObjectDetection repo")
    ap.add_argument("--out", type=Path, default=HERE / "raw")
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--smoke", action="store_true", help="8 panel images, 2 receivers, 1 seed")
    ap.add_argument("--phase", choices=("dev", "confirm"), default="dev")
    ap.add_argument("--donors-dir", type=Path, default=HERE / "donors")
    ap.add_argument("--frozen", type=Path, default=HERE / "frozen")
    ap.add_argument("--donor", action="append", help="donor environments (default: the six development donors)")
    ap.add_argument("--receiver", action="append", help="receiver environments (default: clean + donors)")
    args = ap.parse_args()
    import os
    sys.path.insert(0, str(args.code.resolve()))
    from maturity import initialize_imports
    base = args.legacy.resolve()
    initialize_imports(base)
    os.environ["MPLCONFIGDIR"] = str(args.out / ".mpl")          # keep caches out of the code folder
    import torch
    from maturity import Inputs, build, configuration, adapter_state, restore, inspect_predictions
    from score import coco_score

    frozen = args.frozen
    DON = args.donor or DONORS
    REC = args.receiver or (["clean"] + DON)
    DD = args.donors_dir
    protocol, catalog = read(frozen / "protocol.json"), read(frozen / "images.json")
    manifest = read(DD / "manifest.json")
    for rel, digest in manifest["files"].items():
        if sha(DD / rel) != digest:
            raise ValueError(f"Donor file changed: {rel}")
    conditions = {c["name"]: c for c in protocol["environment_conditions"]}
    P = args.phase
    panel = [r["id"] for r in catalog[P + "_panel"]]
    adapt_rows, recovery_rows = catalog[P + "_adapt"], catalog[P + "_recovery"]
    receivers, seeds, donors_desc = list(REC), SEEDS, list(DON)
    if not (base / "datasets/coco/val2017-fog").is_dir():   # historical fog images are not in the portable package
        receivers = [x for x in receivers if x != "archive_fog"]; donors_desc = [x for x in donors_desc if x != "archive_fog"]
        print("historical fog images absent: archive_fog evaluated only as a donor, without a descriptor", flush=True)
    if args.smoke:
        panel, receivers, seeds = panel[:8], ["clean", "motion_blur_1"], [1729]
    out = args.out / (P + ("_smoke" if args.smoke else "_full"))
    out.mkdir(parents=True, exist_ok=True)

    ann = read(base / "datasets/coco/annotations/instances_val2017.json")
    ids = set(panel)
    gt = dict(images=[r for r in catalog[P + "_panel"] if r["id"] in ids], categories=ann["categories"],
              annotations=[a for a in ann["annotations"] if a["image_id"] in ids])

    cfg = configuration(base, args.batch, out)
    inputs = Inputs(cfg, base, adapt_rows + recovery_rows + catalog[P + "_panel"], protocol)
    model, _ = build(cfg)
    source_state = adapter_state(model)
    model.eval()
    model.online_adapt = False

    # ---- descriptors (frozen source backbone, global-average-pooled FPN levels) ----
    feats = {}
    def hook(_m, _i, output):
        if isinstance(output, tuple):      # this fork's backbone returns (features, extras)
            output = output[0]
        feats["v"] = torch.cat([output[k].float().mean(dim=(2, 3)) for k in sorted(output)], dim=1).cpu()
    handle = model.backbone.register_forward_hook(hook)
    def describe(condition, image_ids):
        vecs = []
        restore(model, source_state)
        with torch.no_grad():
            for i in range(0, len(image_ids), args.batch):
                batch = [inputs.image(x, conditions[condition]) for x in image_ids[i:i+args.batch]]
                model.online_adapt = False
                model.inference(batch)
                vecs.append(feats["v"])
        z = torch.cat(vecs).double()
        return z.mean(0), z.var(0, unbiased=False)
    desc_path = out / "descriptors.pt"
    if desc_path.exists():
        desc = torch.load(desc_path)
    else:
        desc = {}
        recovery_ids = [r["id"] for r in recovery_rows][:DESCRIPTOR_IMAGES]
        for d in donors_desc:     # donor descriptor: the donor's own acquisition images (first images of its stream)
            stream = read(DD / f"{d}/1729/complete.json")["stream"][:DESCRIPTOR_IMAGES]
            desc["donor", d] = describe(d, stream)
        for r in receivers:  # receiver descriptor: unseen recovery images in the receiver environment
            desc["receiver", r] = describe(r, recovery_ids)
        torch.save(desc, desc_path)
    handle.remove()
    d_dim = next(iter(desc.values()))[0].numel()
    def compat(d, r, floor=1e-6):
        if ("donor", d) not in desc or ("receiver", r) not in desc:
            return None, None
        (mb, vb), (mk, vk) = desc["receiver", r], desc["donor", d]
        vb, vk = vb.clamp_min(floor), vk.clamp_min(floor)
        dsym = 0.25 * float((vb/vk + vk/vb - 2 + (mb-mk)**2 * (1/vb + 1/vk)).sum())
        return dsym, float(torch.exp(torch.tensor(-dsym / d_dim)))

    # ---- evaluation matrix ----
    rows = []
    results_path = out / "matrix.json"
    done = {(r["receiver"], r["donor"], r["seed"]): r for r in (read(results_path)["rows"] if results_path.exists() else [])}
    for r in receivers:
        cond = conditions[r]
        t0 = time.time()
        cache = {}
        class Cached:          # build each corrupted panel image once per receiver
            def image(self, x, c):
                if x not in cache:
                    cache[x] = inputs.image(x, c)
                return cache[x]
        cached = Cached()
        def evaluate(state):
            restore(model, state)
            preds = inspect_predictions(model, cached, panel, cond, args.batch)
            return preds, coco_score(gt, panel, preds)["AP"]
        key = (r, "source", 0)
        if key not in done:
            _, ap0 = evaluate(source_state)
            done[key] = dict(receiver=r, donor="source", seed=0, AP=ap0)
        ap0 = done[key]["AP"]
        for d in DON:
            for s in seeds:
                key = (r, d, s)
                if key in done:
                    continue
                payload = torch.load(DD / f"{d}/{s}/1000_adapter.pth", map_location="cpu", weights_only=True)
                preds, ap = evaluate(payload)
                check = published_ap = None
                if not args.smoke and (d == r or r == "clean"):
                    # same panel the published study scored: compare with its stored predictions (bit-exact on the
                    # original GPU; on another GPU, record the AP difference instead of failing)
                    archived = read(DD / f"{d}/{s}/1000_{'target' if d == r else 'clean'}.json")
                    check = archived == preds
                    published_ap = coco_score(gt, panel, archived)["AP"]
                dsym, k = compat(d, r)
                done[key] = dict(receiver=r, donor=d, seed=s, AP=ap, gain=ap - ap0, D_sym=dsym, K=k, reproduces_published=check, published_AP=published_ap)
                write(results_path, dict(note=__doc__.splitlines()[0], panel_images=len(panel), descriptor_dim=d_dim,
                                         rows=sorted(done.values(), key=lambda x: (x["receiver"], x["donor"], x["seed"]))))
                print(f"{r:<14} <- {d:<14} seed {s:<6} AP {ap:6.2f}  gain {ap-ap0:+6.2f}  K {k:.3f}", flush=True)
        print(f"receiver {r} done in {time.time()-t0:.0f} s (source AP {ap0:.2f})", flush=True)
    write(results_path, dict(note=__doc__.splitlines()[0], panel_images=len(panel), descriptor_dim=d_dim, complete=True,
                             rows=sorted(done.values(), key=lambda x: (x["receiver"], x["donor"], x["seed"]))))
    print("complete:", results_path)


if __name__ == "__main__":
    main()
