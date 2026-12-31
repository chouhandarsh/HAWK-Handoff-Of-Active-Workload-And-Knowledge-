"""Summarize the overnight server run (read-only). Writes SUMMARY.md and summary.json next to this file's parent.
Usage: python summarize.py <server_addon dir> <ContinualTTA repo>
"""
import json, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

A, REPO = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
S = A / "hawk_server_v1"
sys.path.insert(0, str(S))
from score import coco_score, read_json   # noqa: E402

catalog = read_json(S / "frozen/images.json")
ann = read_json(REPO / "datasets/coco/annotations/instances_val2017.json")
panel = [r["id"] for r in catalog["confirm_panel"]]
ids = set(panel)
gt = dict(images=catalog["confirm_panel"], categories=ann["categories"],
          annotations=[a for a in ann["annotations"] if a["image_id"] in ids])
lines, out = ["# Overnight server run: results", ""], {}


def curve(run):
    spec = read_json(run / "complete.json")
    res = {}
    for p in ("target", "clean"):
        res[p] = {n: coco_score(gt, panel, run / f"{n:04d}_{p}.json")["AP"]
                  for n in spec["milestones"] if (run / f"{n:04d}_{p}.json").exists()}
    return res


# ---- A: held-out maturity of the extra donor environments ----
lines += ["## A. Held-out knowledge value (confirmation images, 3 orders, checkpoints 0/512/1000)", "",
          "| Environment | AP(0) | G(512) | G(1000) | orders G(1000) | clean change |", "|---|---|---|---|---|---|"]
out["A"] = {}
for cond in ["motion_blur_5", "frost_5", "snow_1", "brightness_5"]:
    runs = sorted((S / f"raw/maturity/confirm/{cond}/screen").glob("*/complete.json"))
    if not runs:
        lines.append(f"| {cond} | not run | | | | |"); continue
    cs = [curve(r.parent) for r in runs]
    g = {n: [c["target"][n] - c["target"][0] for c in cs if n in c["target"]] for n in (512, 1000)}
    cl = [c["clean"][1000] - c["clean"][0] for c in cs if 1000 in c["clean"]]
    out["A"][cond] = dict(AP0=cs[0]["target"][0], G512=g[512], G1000=g[1000], clean=cl)
    lines.append(f"| {cond} | {cs[0]['target'][0]:.2f} | {mean(g[512]):+.2f} | {mean(g[1000]):+.2f} | "
                 + " ".join(f"{x:+.2f}" for x in g[1000]) + f" | {mean(cl):+.2f} |")

# ---- B: held-out cross-environment matrix ----
mfile = A / "cross_env_raw/confirm_full/matrix.json"
lines += ["", "## B. Held-out cross-environment transfer (512-image confirmation panel)", ""]
if mfile.exists():
    d = read_json(mfile)
    rows = [r for r in d["rows"] if r["donor"] != "source"]
    src = {r["receiver"]: r["AP"] for r in d["rows"] if r["donor"] == "source"}
    g, K = defaultdict(list), {}
    for r in rows:
        g[r["receiver"], r["donor"]].append(r["gain"]); K[r["receiver"], r["donor"]] = r["K"]
    recv = sorted(src, key=lambda x: (x != "clean", x)); don = sorted({r["donor"] for r in rows})
    lines += ["Mean gain over 3 orders (rows = receiver, columns = donor); complete: " + str(d.get("complete")), "",
              "| receiver | source AP | " + " | ".join(don) + " |", "|---|---|" + "---|" * len(don)]
    for r in recv:
        lines.append(f"| {r} | {src[r]:.2f} | " + " | ".join(f"{mean(g[r, x]):+.2f}" if (r, x) in g else "" for x in don) + " |")
    off = [(r, x) for r in recv for x in don if r != x and (r, x) in g]
    harm = [m for m in (mean(g[k]) for k in off) if m < 0]
    chk = [r for r in rows if r.get("published_AP") is not None]
    pol = defaultdict(list)
    for r in recv:
        c = [x for x in don if (r, x) in g and K[r, x] is not None]
        if not c: continue
        hk = max(c, key=lambda x: K[r, x]); best = max(c, key=lambda x: mean(g[r, x]))
        pol["highest_K"].append(mean(g[r, hk])); pol["oracle"].append(mean(g[r, best]))
        pol["random"].append(mean(mean(g[r, x]) for x in c)); pol["hit"].append(hk == best)
        c2 = [x for x in c if x != r]
        hk2 = max(c2, key=lambda x: K[r, x]); best2 = max(c2, key=lambda x: mean(g[r, x]))
        pol["loo_highest_K"].append(mean(g[r, hk2])); pol["loo_oracle"].append(mean(g[r, best2]))
        pol["loo_random"].append(mean(mean(g[r, x]) for x in c2)); pol["loo_hit"].append(hk2 == best2)
    lines += ["", f"- Mismatched pairs harmful: {len(harm)} of {len(off)}; below -1 AP: {sum(1 for m in harm if m < -1)}; "
              f"worst {min(harm, default=0):+.2f}",
              f"- Highest-K donor is the best donor for {sum(pol['hit'])} of {len(pol['hit'])} receivers; "
              f"mean gain highest-K {mean(pol['highest_K']):+.2f}, oracle {mean(pol['oracle']):+.2f}, random {mean(pol['random']):+.2f}",
              f"- Own environment withheld: highest-K best for {sum(pol['loo_hit'])} of {len(pol['loo_hit'])}; mean highest-K "
              f"{mean(pol['loo_highest_K']):+.2f}, oracle {mean(pol['loo_oracle']):+.2f}, random {mean(pol['loo_random']):+.2f}",
              f"- Same-panel checks vs the donors' own stored predictions: max |AP diff| "
              f"{max((abs(r['AP'] - r['published_AP']) for r in chk), default=float('nan')):.3f} over {len(chk)} checks"]
    out["B"] = dict(policies={k: v for k, v in pol.items()}, harmful=len(harm), mismatched=len(off))
else:
    lines.append("not run")

# ---- C: recovery speed vs learning rate ----
lines += ["", "## C. Cold-start recovery vs learning rate (motion_blur_1, confirmation images, 3 orders)", ""]
out["C"] = {}
curves = {}
for lr in ("0.001", "0.003"):
    runs = sorted((S / f"raw/maturity/confirm/motion_blur_1/R50_lr{lr}").glob("*/complete.json"))
    if runs:
        curves[lr] = [curve(r.parent) for r in runs]
if "0.001" in curves:
    donor = mean(c["target"][1000] for c in curves["0.001"])   # standard-rate knowledge after 1,000 images
    ns = sorted(curves["0.001"][0]["target"])
    lines += [f"Reference: standard-rate (0.001) AP after 1,000 images = {donor:.2f} (what a transferred checkpoint gives at once).", "",
              "| lr | " + " | ".join(f"n={n}" for n in ns) + " | clean change at 1000 |", "|---|" + "---|" * (len(ns) + 1)]
    for lr, cs in curves.items():
        gaps = [mean(c["target"][n] for c in cs) - donor for n in ns]
        cl = mean(c["clean"][1000] - c["clean"][0] for c in cs)
        lines.append(f"| {lr} | " + " | ".join(f"{x:+.2f}" for x in gaps) + f" | {cl:+.2f} |")
        first = {tol: next((n for n, x in zip(ns, gaps) if x >= -tol), None) for tol in (0.25, 0.5, 1.0)}
        out["C"][lr] = dict(gap_to_donor=dict(zip(ns, gaps)), clean=cl, first_within=first)
        lines.append(f"|  | first n within 0.25 / 0.5 / 1.0 AP of the donor: {first[0.25]} / {first[0.5]} / {first[1.0]} | |")
else:
    lines.append("not run")
(A / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(A / "summary.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
print("\n".join(lines))
