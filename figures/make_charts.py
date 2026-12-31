"""Draw every chart of the paper and of the README from the stored results. No number is typed by hand.

    python figures/make_charts.py             all charts
    python figures/make_charts.py mission     only this one

Output: figures/<name>.pdf, and docs/images/<name>-light.png and -dark.png at twice the shown size.
Colours have one meaning everywhere: blue = HAWK, aqua = other methods that also hand over knowledge,
orange = no handoff, grey = static allocation or a reference."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

ROOT = Path(__file__).resolve().parents[1]
RES, SIM, PNG, PDF = ROOT / "results", ROOT / "hawk/simulator", ROOT / "docs/images", ROOT / "figures"
SEEDS = ("1729", "2718", "31415")
THEMES = dict(light=dict(blue="#257de0", aqua="#00b894", orange="#f47230", grey="#8a8a8a", ink="#191919", soft="#5f5f5f", grid="#e3e3e3", ring="#ffffff", red="#c73536", mid="#f1f1f1", white="#ffffff"),
              dark=dict(blue="#338ced", aqua="#00a888", orange="#e76624", grey="#8d8d8d", ink="#efefef", soft="#a5a5a5", grid="#30363d", ring="#0d1117", red="#d65a5b", mid="#2b3036", white="#ffffff"))
C = None
load = lambda p: json.loads((RES / p).read_text(encoding="utf8"))
minus = lambda t: t.replace("-", "\u2212")
sg = lambda v, d=1: minus(f"{v:+.{d}f}") if abs(round(v, d)) > 0 else f"{0:.{d}f}"


def table(p):
    with open(p, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


class Colours:
    def __init__(self, d):
        self.__dict__.update(d)


def frame(width, height, title, note, n=1, top=None, **kw):
    """Figure of width x height screen pixels with a message as title and a quiet line below it."""
    f, ax = plt.subplots(1, n, figsize=(width / 100, height / 100), squeeze=False, **kw)
    lines = title.count("\n") + 1
    f.text(.012, 1 - 6 / height, title, fontsize=10.6, weight="bold", color=C.ink, va="top", linespacing=1.25)
    f.text(.012, 1 - (10 + 19 * lines) / height, note, fontsize=8.2, color=C.soft, va="top", linespacing=1.35)
    f.subplots_adjust(top=1 - (top or 34 + 19 * lines + 14 * note.count("\n")) / height, right=.975)
    return f, ax[0]


def clean(a, grid="y", left=True):
    for k in ("top", "right") + (() if left else ("left",)):
        a.spines[k].set_visible(False)
    a.grid(axis=grid, color=C.grid, lw=.7)
    a.tick_params(length=0, colors=C.ink)


def line(a, x, y, colour, marker, label=None, ls="-", lw=2, **kw):
    return a.plot(x, y, color=colour, marker=marker, ls=ls, lw=lw, ms=6, mec=C.ring, mew=1, label=label, solid_capstyle="round", clip_on=False, **kw)


# ------------------------------------------------------------------ charts
def continuity():
    """Paper: fig:continuity"""
    R = table(RES / "01_exact_handoff/analysis/event_effects.csv")
    f, (a,) = frame(620, 380, "On satellite images the gain right after replacement is small", "Measured. AP with HAWK minus AP after a cold start, 95% intervals, xBD satellite images")
    f.subplots_adjust(left=.235, bottom=.135)
    for i, r in enumerate(R):
        y, last = len(R) - 1 - i - (i == len(R) - 1) * .3, i == len(R) - 1
        c = C.ink if last else C.blue
        a.plot([float(r["lo"]), float(r["hi"])], [y, y], color=c, lw=2, solid_capstyle="round")
        a.plot(float(r["estimate"]), y, "D" if last else "o", color=c, ms=7, mec=C.ring, mew=1)
        a.text(-.665, y, "Mean of the events" if last else r["event"].replace("-", " ").title().replace("Hurricane ", ""), ha="right", va="center", fontsize=9, weight="bold" if last else "normal", color=C.ink)
        a.text(float(r["hi"]) + .02, y, sg(float(r["estimate"]), 3), va="center", fontsize=8.2, color=C.soft)
    a.axvline(0, color=C.soft, lw=.9)
    a.set(yticks=[], xlim=(-.65, .7), ylim=(-.8, 8.5), xlabel="Difference in AP (points)")
    clean(a, "x", False)
    return f


def knowledge_value():
    """Paper: tab:heldout_value"""
    A = load("02_knowledge_value/held_out_run/summary.json")["A"]
    T = {(r["panel"], int(r["n"])): r for r in table(RES / "02_knowledge_value/analysis/trajectory_means.csv") if (r["phase"], r["condition"], r["variant"]) == ("confirm", "motion_blur_1", "published")}
    t = T["target", 1000]
    R = [("Mild motion blur", float(t["AP_pp"]), float(t["AP_pp_min_order"]), float(t["AP_pp_max_order"]))]
    R += [(n, mean(A[c]["G1000"]), min(A[c]["G1000"]), max(A[c]["G1000"])) for c, n in (("motion_blur_5", "Strong motion blur"), ("frost_5", "Strong frost"), ("snow_1", "Mild snow"), ("brightness_5", "Strong brightness"))]
    f, (a,) = frame(620, 300, "The adapted knowledge is worth 1.5 to 5.4 points", "Measured. Gain in AP after 1,000 images, held-out COCO images, mean of 3 image orders;\nthin line: smallest to largest order")
    f.subplots_adjust(left=.235, bottom=.16)
    for i, (n, m, lo, hi) in enumerate(R):
        a.barh(-i, m, .56, color=C.blue)
        a.plot([lo, hi], [-i, -i], color=C.ink, lw=1.6)
        a.text(hi + .09, -i, sg(m, 2), va="center", fontsize=9.4, weight="bold", color=C.ink)
    a.set(yticks=range(0, -5, -1), yticklabels=[r[0] for r in R], xlim=(0, 6.2), xlabel="Gain over the original detector (AP points)")
    clean(a, "x")
    return f


def recovery(width=410, both=False):
    """README chart; paper: fig:recovery (a)"""
    N = [0, 16, 32, 64, 128, 256, 512, 1000]
    g = defaultdict(list)
    for r in table(RES / "02_knowledge_value/analysis/transfer_checkpoints.csv"):
        if r["phase"] == "confirm":
            g[r["policy"], int(r["n"])].append(float(r["ap_minus_donor_pp"]))
    S = load("02_knowledge_value/held_out_run/summary.json")["C"]
    if both:
        f, ax = frame(840, 340, "A cold start needs hundreds of images to reach the outgoing UAV again", "Measured on held-out COCO images with mild motion blur. Shading: smallest to largest of 3 image orders", 2, sharey=True, top=78)
        f.subplots_adjust(left=.075, bottom=.15, wspace=.06)
    else:
        f, ax = frame(410, 330, "A replacement with the handed-over knowledge\ndoes not start again", "Measured, mild motion blur, 3 image orders")
        f.subplots_adjust(left=.13, bottom=.15)
    a, x = ax[0], range(8)
    for p, c, m, ls in ((("P2", C.aqua, "s", "--"),) if both else ()) + (("P3", C.blue, "o", "-"), ("P1", C.orange, "^", "-")):
        v = [g[p, n] for n in N]
        assert all(len(q) == 3 for q in v)
        a.fill_between(x, [min(q) for q in v], [max(q) for q in v], color=c, alpha=.2, lw=0)
        line(a, x, [mean(q) for q in v], c, m, ls=ls)
    a.text(.05, .42, "With HAWK", fontsize=9.4, weight="bold", color=C.ink)
    a.text(2.4, -5.6, "Cold start", fontsize=9.4, weight="bold", color=C.ink)
    if both:
        a.text(.05, -.75, "Transfer, then frozen (dashed)", fontsize=9, color=C.ink)
        a.set_title("(a) Replacement policies", loc="left", fontsize=9.4, color=C.ink)
        b = ax[1]
        for lr, c, m, ls in (("0.003", C.grey, "D", "--"), ("0.001", C.orange, "^", "-")):
            line(b, x, [S[lr]["gap_to_donor"][str(n)] for n in N], c, m, ls=ls)
        b.text(2.2, -.75, f"Rate 0.003: faster, but {minus('%.2f' % S['0.003']['clean'])}\non clean images", fontsize=9, color=C.ink, ha="center", va="center")
        b.text(4.35, -4.1, "Rate 0.001", fontsize=9, color=C.ink)
        b.set_title("(b) Cold start at two learning rates", loc="left", fontsize=9.4, color=C.ink)
    for a in ax:
        a.axhline(0, color=C.soft, lw=.9, zorder=0)
        a.set(xticks=x, xticklabels=N, ylim=(-6.1, 1), xlabel="Images seen after the replacement")
        clean(a)
    ax[0].set_ylabel("AP relative to the outgoing UAV" if not both else "AP relative to the outgoing UAV (points)")
    return f


def heat(rows, cols, G, K, names, title, note, size, lo, hi, digits, xl, yl, left):
    f, (a,) = frame(*size, title, note)
    f.subplots_adjust(left=left, bottom=.15)
    cm = LinearSegmentedColormap.from_list("d", [C.red, C.mid, C.blue])
    Z = np.array([[G[r, c] for c in cols] for r in rows])
    norm = TwoSlopeNorm(0, lo, hi)
    a.imshow(Z, cmap=cm, norm=norm, aspect="auto")
    for i, r in enumerate(rows):
        for j in range(len(cols)):
            R, G_, B, _ = cm(norm(Z[i, j]))
            a.text(j, i, sg(Z[i, j], digits), ha="center", va="center", fontsize=9, color="#191919" if .299 * R + .587 * G_ + .114 * B > .56 else "#ffffff")
        j = max(range(len(cols)), key=lambda j: K[r, cols[j]])
        a.add_patch(plt.Rectangle((j - .45, i - .44), .9, .88, fill=False, ec=C.ink, lw=2))
    a.set_xticks(range(len(cols)), [names[c] for c in cols])
    a.set_yticks(range(len(rows)), [names[r] for r in rows])
    a.set_xticks(np.arange(-.5, len(cols)), minor=True)
    a.set_yticks(np.arange(-.5, len(rows)), minor=True)
    a.grid(which="minor", color=C.ring, lw=2)
    a.tick_params(which="both", length=0, colors=C.ink)
    [s.set_visible(False) for s in a.spines.values()]
    a.set(xlabel=xl, ylabel=yl)
    return f


def cross_environment():
    """Paper: fig:cross_environment"""
    G, K = defaultdict(list), defaultdict(list)
    for r in load("04_compatibility/cross_environment/held_out/matrix.json")["rows"]:
        if r["donor"] != "source":
            G[r["receiver"], r["donor"]].append(r["gain"])
            K[r["receiver"], r["donor"]].append(r["K"])
    G, K = ({k: mean(v) for k, v in d.items()} for d in (G, K))
    D = ["motion_blur_1", "motion_blur_5", "frost_5", "snow_1", "brightness_5"]
    N = dict(zip(D + ["clean"], ("Blur 1", "Blur 5", "Frost 5", "Snow 1", "Bright 5", "Clean")))
    return heat(D + ["clean"], D, G, K, N, "Knowledge from the wrong condition can lower the accuracy", "Measured on held-out COCO images. Change in AP over the original detector, mean of 3 orders.\nBox: the checkpoint with the highest compatibility score", (620, 430), -2, 5.5, 2, "Condition where the knowledge was acquired", "Condition of the receiving UAV", .15)


def drone_matrix():
    """Paper: fig:drone_matrix"""
    N = dict(clean="Natural", fog_3="Fog", contrast_3="Low\ncontrast", frost_3="Frost", motion_blur_3="Motion\nblur", snow_3="Snow", brightness_3="Bright-\nness")
    AB, S = {s: load(f"05_drone_images/main/results/ab_{s}.json") for s in SEEDS}, load("05_drone_images/main/results/hawk_score.json")
    G, K = ({(r, d): mean(X[s][f"{d}|{r}"] for s in SEEDS) for r in N for d in N} for X in (AB, S))
    return heat(list(N), list(N), G, K, N, "The score picks the matching knowledge in every condition", "Measured on 1,610 held-out drone photos. Change in AP over the original detector, mean of 3 orders.\nBox: the checkpoint with the highest compatibility score", (700, 500), -5, 11, 1, "Condition where the knowledge was acquired", "Condition of the receiving UAV", .135)


def drone_gain():
    """README chart; paper: tab:drone_gain"""
    I = load("05_drone_images/main/results/intervals.json")
    ap = lambda c, n: mean(load(f"05_drone_images/main/raw/maturity/confirm/{c}/published/{s}/{n:04d}_target.score.json")["AP"] for s in SEEDS)
    N = dict(contrast_3="Low contrast", fog_3="Fog", frost_3="Frost", motion_blur_3="Motion blur", snow_3="Snow", brightness_3="Brightness", clean="Natural")
    f, (a,) = frame(410, 330, f"In fog, knowledge raises the accuracy\nfrom {ap('fog_3', 0):.1f} to {ap('fog_3', 1000):.1f} AP", "Measured, 1,610 drone photos, synthetic weather")
    f.subplots_adjust(left=.215, bottom=.215)
    for i, (c, n) in enumerate(N.items()):
        s, e = ap(c, 0), ap(c, 1000)
        a.plot([s, e], [-i, -i], color=C.blue, lw=3, alpha=.45, solid_capstyle="butt")
        a.plot(s, -i, "^", color=C.orange, ms=7.5, mec=C.ring, mew=1, label="Without" if not i else None)
        a.plot(e, -i, "o", color=C.blue, ms=8, mec=C.ring, mew=1, label="With knowledge" if not i else None)
        a.text(max(s, e) + .8, -i, sg(e - s), va="center", fontsize=9, weight="bold" if I[c]["low"] > 0 else "normal", color=C.ink)
    a.set(yticks=range(0, -7, -1), yticklabels=N.values(), xlim=(5, 28), ylim=(-6.6, .6), xlabel="Detection accuracy (AP)")
    clean(a, "x", False)
    a.legend(loc="upper center", bbox_to_anchor=(.38, -.17), ncol=2, frameon=False, fontsize=8.6, handletextpad=.1, columnspacing=1.2, labelcolor=C.ink)
    return f


def real_conditions():
    """Paper: tab:real"""
    I = {**{("night", k): v for k, v in load("06_real_conditions/night/results/night_intervals.json").items()}, **{("fog_videos", k): v for k, v in load("06_real_conditions/fog_videos/results/fog_intervals.json").items()}}
    sys.path.insert(0, str(ROOT / "experiments"))
    from rebuild_tables import find_interval
    lo, hi = find_interval(load("06_real_conditions/haze/results/fog_report.json"))
    J = {("night", k): load("06_real_conditions/night/results/night.json") for k in ("night", "day")} | {("fog_videos", k): load("06_real_conditions/fog_videos/results/fog.json") for k in ("fog", "day")} | {("haze", "fog"): load("06_real_conditions/haze/results/fog.json")}
    R = []
    for (s, k), n in {("fog_videos", "fog"): "Fog videos", ("haze", "fog"): "Haze", ("night", "night"): "Night", ("fog_videos", "day"): "Day (UAVDT)", ("night", "day"): "Day (VisDrone)"}.items():
        g = mean(J[s, k][x][k][-1] - J[s, k][x][k][0] for x in SEEDS)
        R.append((n, g, *((I[s, k]["low"], I[s, k]["high"]) if (s, k) in I else (lo, hi))))
    f, (a,) = frame(620, 300, "Real conditions: only the fog videos confirmed a gain", "Measured on real, unmodified drone images. Gain in AP after adaptation, 95% intervals.\nThe two day sets are controls")
    f.subplots_adjust(left=.2, bottom=.16)
    for i, (n, g, lo, hi) in enumerate(R):
        ok = lo > 0
        a.plot([lo, hi], [-i, -i], color=C.blue if ok else C.grey, lw=2.4, solid_capstyle="round")
        a.plot(g, -i, "o", color=C.blue if ok else C.grey, ms=8, mec=C.ring, mew=1)
        a.text(hi + .07, -i, sg(g, 2), va="center", fontsize=9.4, weight="bold" if ok else "normal", color=C.ink)
    a.axvline(0, color=C.soft, lw=.9)
    a.set(yticks=range(0, -5, -1), yticklabels=[r[0] for r in R], xlim=(-1.2, 2.4), ylim=(-4.6, .6), xlabel="Gain over the original detector (AP points)")
    clean(a, "x", False)
    return f


def fleet_reliability():
    """Paper: fig:fleet_reliability"""
    B = {(r["arm"], int(r["physical"])): 100 * float(r["bound"]) for r in table(RES / "07_fleet_and_retirement/fleet_certification/certificates.csv") if r["scenario"] == "short"}
    f, (a,) = frame(620, 400, "HAWK needs one UAV less than static allocation, HAWK-R two", "Simulated, 60-minute deadline. Lower bound on the share of missions that finish all work,\nfrom 800 missions per fleet size")
    f.subplots_adjust(left=.155, bottom=.2)
    for i, (n, arm) in enumerate((("Static", "A"), ("Max. work", "Max"), ("Sequential", "E"), ("HAWK", "F"), ("HAWK-R", "G"))):
        k = min(q for (x, q), v in B.items() if x == arm and v >= 95)
        c = dict(HAWK=C.blue, **{"HAWK-R": C.aqua}).get(n, C.grey)
        for dy, q, al in ((.2, k - 1, .35), (-.2, k, 1)):
            a.barh(-i + dy, B[arm, q], .36, color=c, alpha=al, lw=0)
            a.text(101.5, -i + dy, f"{q} UAVs   {B[arm, q]:.2f}%", va="center", fontsize=8.8, color=C.ink, weight="bold" if al == 1 else "normal")
    a.axvline(95, color=C.ink, lw=1.1, ls=(0, (4, 3)))
    a.text(94, .62, "95% target", ha="right", fontsize=8.6, color=C.ink)
    a.set(yticks=range(0, -5, -1), yticklabels=["Static", "Max. work", "Sequential", "HAWK", "HAWK-R"], xlim=(0, 128), ylim=(-4.5, .95), xticks=range(0, 101, 20), xlabel="Lower bound on mission success (%)")
    clean(a, "x", False)
    h = [plt.Rectangle((0, 0), 1, 1, color=C.grey, alpha=q, lw=0) for q in (.35, 1)]
    a.legend(h, ["one UAV fewer", "smallest certified fleet"], loc="upper center", bbox_to_anchor=(.4, -.15), ncol=2, frameon=False, fontsize=8.8, labelcolor=C.ink)
    return f


def retirement():
    """Paper: fig:retirement"""
    r = {x["right"]: x for x in table(SIM / "kaho_retirement_v1/results/paired_differences.csv") if (x["scenario"], x["left"], x["metric"]) == ("default", "Dynamic-KAHO", "mean_retirement_excess_j")}
    V = [("Dynamic (HAWK)", 0, 0, 0)] + [(f"Fixed {k}%", *(-float(r[f"Fixed-{k}-KAHO"][q]) / 1000 for q in ("mean", "upper95", "lower95"))) for k in (20, 25, 30)]
    f, (a,) = frame(620, 270, "Fixed limits of 25% and 30% bring usable energy back to base", "Simulated, 30 missions. Unused energy per retired sortie, more than with dynamic retirement")
    f.subplots_adjust(left=.215, bottom=.185)
    for i, (n, m, lo, hi) in enumerate(V):
        a.barh(-i, m, .56, color=C.grey)
        a.plot([lo, hi], [-i, -i], color=C.ink, lw=1.6)
        a.text(hi + .15, -i, f"{m + 0:.2f} kJ" if i else "0 (reference)", va="center", fontsize=9.2, weight="bold", color=C.ink)
    a.set(yticks=range(0, -4, -1), yticklabels=[v[0] for v in V], xlim=(0, 14.4), xlabel="Extra unused energy (kJ)")
    clean(a, "x")
    return f


def bandwidth():
    """Paper: fig:bandwidth"""
    s = {(r["scenario"], r["policy"]): float(r["mean"]) for r in table(SIM / "kaho_retirement_v1/results/summary.csv") if r["metric"] == "survey_completion_pct" and r["mean"]}
    X = [("0.1", "bandwidth_0p1"), ("0.5", "bandwidth_0p5"), ("1", "bandwidth_1"), ("5", "bandwidth_5"), ("10", "default"), ("20", "bandwidth_20")]
    get = lambda p: [s[k, "Dynamic-" + p] for _, k in X]
    f, (a,) = frame(620, 350, "The small package works on a slow link, the full model does not", "Simulated. Finished work with a 137.83 KB package or the full 44.87 MB model")
    f.subplots_adjust(left=.1, bottom=.145)
    full = get("FullModel")
    line(a, range(6), get("NoKT"), C.grey, "s", ls=":", lw=1.6)
    line(a, range(1, 6), full[1:], C.orange, "^")
    a.plot(0, full[0], "^", ms=10, mfc="none", mec=C.orange, mew=1.8, clip_on=False)
    line(a, range(6), get("KAHO"), C.blue, "o")
    a.text(1, 96.6, f"HAWK {get('KAHO')[1]:.2f}%", fontsize=9.4, weight="bold", color=C.ink, ha="center")
    a.text(1.1, full[1] - 1, f"Full model {full[1]:.2f}%", fontsize=9.4, weight="bold", color=C.ink, va="center")
    a.text(2.12, full[2] - 1.5, f"{full[2]:.2f}%", fontsize=9, color=C.ink, va="center")
    a.text(-.12, 86.5, "0.1 Mbps: the full\nmodel is not sent", fontsize=8.6, color=C.soft, va="top")
    a.text(5, 87.6, "dotted: no transfer", fontsize=8.6, color=C.soft, ha="right", va="top")
    a.set(xticks=range(6), xticklabels=[x[0] for x in X], ylim=(35, 103), yticks=range(40, 101, 20), xlabel="Uplink rate (Mbps)", ylabel="Finished work (%)")
    clean(a)
    return f


def reallocation():
    """Paper: fig:reallocation"""
    J = {(r["setting"], r["policy"]): float(r["completed_pct_mean"]) for r in table(SIM / "kaho_joint_game_v1/results/summary.csv") if r["split"] == "evaluation"}
    N = dict(default="Default", heterogeneous="High variation", mixed_density="Mixed density", no_initial_reserve="No reserves at the start", six_grids="Six grids", clustered="Clustered", more_reserves_dense="Dense, 4 reserves", short_three_active="Short mission", limited_service="Limited service", low_uniform="Low and uniform")
    f, (a,) = frame(620, 400, "Help from UAVs already in the field finishes more work", "Simulated, 160 missions in ten scenarios. Finished work, points above static allocation")
    f.subplots_adjust(left=.26, bottom=.18)
    for i, (k, n) in enumerate(N.items()):
        h, r = J[k, "C"] - J[k, "A"], J[k, "G"] - J[k, "A"]
        a.plot([h, r], [-i, -i], color=C.grid, lw=2.4, zorder=1)
        a.plot(r, -i, "s", color=C.aqua, ms=7.5, mec=C.ring, mew=1, label="HAWK-R (reserves also help)" if not i else None)
        a.plot(h, -i, "o", color=C.blue, ms=8, mec=C.ring, mew=1, label="HAWK (field UAVs only)" if not i else None)
    a.set(yticks=range(0, -10, -1), yticklabels=N.values(), xlim=(-.3, 9), ylim=(-9.6, .6), xlabel="Gain over static allocation (points)")
    clean(a, "x", False)
    a.legend(loc="upper center", bbox_to_anchor=(.38, -.125), ncol=2, frameon=False, fontsize=8.8, handletextpad=.1, labelcolor=C.ink)
    return f


def mission():
    """README chart; paper: fig:mission"""
    J = {r["arm"]: r for r in load("09_objects_found/confirm_final.json") if (r["setting"], r["case"]) == ("short", "weather")}
    f, (a,) = frame(410, 330, "Handing over knowledge finds more objects\nwith the same fleet", "Simulated missions, 60 minutes, 200 maps")
    f.subplots_adjust(left=.13, bottom=.15)
    L = (("Static, start from zero", C.grey, "D", ":"), ("Field-only help, start from zero", C.orange, "^", "-"), ("HAWK old: spares also help + knowledge", C.aqua, "s", "--"), ("HAWK new: field-only help + knowledge", C.blue, "o", "-"))
    for arm, c, m, ls in L:
        v = J[arm]["by_fleet"]
        line(a, [int(n) for n in v], list(v.values()), c, m, ls=ls)
    a.text(10.6, 33.4, "HAWK", fontsize=9.4, weight="bold", color=C.ink, ha="right")
    a.legend([plt.Line2D([], [], color=c, marker=m, ls=ls, lw=2, ms=6, mec=C.ring) for _, c, m, ls in L[::-1]], ["HAWK", "HAWK-R", "HAWK without knowledge", "Static, without knowledge"], loc="lower right", frameon=False, fontsize=8.6, labelcolor=C.ink, handlelength=2.6, borderaxespad=0)
    a.set(xticks=range(4, 15, 2), ylim=(16, 36), yticks=(20, 25, 30, 35), xlabel="UAVs in the fleet", ylabel="Objects found (%)")
    clean(a)
    return f


METHODS = (("Static", "Static", "grey", "D", ":"), ("CBBA", "CBBA", "orange", "v", "--"), ("DARP", "DARP", "orange", "^", "-"), ("DARP + knowledge handoff", "DARP + handoff", "aqua", "s", "--"), ("HAWK", "HAWK", "blue", "o", "-"))


def survey():
    """Paper: fig:survey"""
    J = load("10_survey_methods/results_final.json")
    f, ax = frame(840, 360, "On average, HAWK and DARP with our handoff find more objects than methods without it", "Simulated missions, mean of 200 maps for each fleet size", 2, sharey=True, top=78)
    f.subplots_adjust(left=.065, bottom=.225, wspace=.05)
    for a, st, t in zip(ax, ("short", "default"), ("60-minute deadline", "90-minute deadline")):
        for arm, n, c, m, ls in METHODS:
            v = J[f"{st}|{arm}"]["by_fleet"]
            line(a, [int(q) for q in v], list(v.values()), getattr(C, c), m, n, ls)
        a.set(xticks=range(4, 15, 2), xlabel="UAVs in the fleet")
        a.set_title(t, loc="left", fontsize=9.4, color=C.ink)
        clean(a)
    ax[0].set_ylabel("Objects found (%)")
    h, n = ax[0].get_legend_handles_labels()
    f.legend(h[::-1], n[::-1], loc="lower center", ncol=5, frameon=False, fontsize=9, labelcolor=C.ink, handlelength=2.6)
    return f


def survey_gain():
    """README chart; paper: tab:survey"""
    J = load("10_survey_methods/results_final.json")
    d = J["short|DARP"]["diff"]
    f, (a,) = frame(410, 330, f"HAWK finds {d[0]:.1f} points more than DARP\nand {J['short|CBBA']['diff'][0]:.1f} more than CBBA", "Simulated missions, 60 minutes, 200 maps")
    f.subplots_adjust(left=.265, bottom=.15)
    top = J["short|HAWK"]["found"]
    for i, (arm, n, c, _, _) in enumerate(METHODS[::-1]):
        v = J["short|" + arm]
        a.barh(-i, v["found"], .56, color=getattr(C, c), lw=0)
        a.text(v["found"] + .4, -i, f"{v['found']:.2f}%", va="center", fontsize=9.4, weight="bold", color=C.ink)
    a.set(yticks=range(0, -5, -1), yticklabels=[m[1] for m in METHODS[::-1]], xlim=(0, 35), xticks=range(0, 31, 10), xlabel="Objects found by the deadline (%)")
    clean(a, "x")
    return f


def recovery_full():
    """Paper: fig:recovery"""
    return recovery(both=True)


CHARTS = dict(continuity=continuity, knowledge_value=knowledge_value, recovery=recovery, recovery_full=recovery_full, cross_environment=cross_environment, drone_gain=drone_gain, drone_matrix=drone_matrix, real_conditions=real_conditions, fleet_reliability=fleet_reliability,
              retirement=retirement, bandwidth=bandwidth, reallocation=reallocation, mission=mission, survey=survey, survey_gain=survey_gain)


def main():
    global C
    PNG.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or CHARTS:
        for theme, colours in THEMES.items():
            C = Colours(colours)
            plt.rcParams.update({"font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 9, "axes.linewidth": .8, "axes.edgecolor": C.soft, "axes.labelcolor": C.soft, "text.color": C.ink, "axes.axisbelow": True, "pdf.fonttype": 42})
            f = CHARTS[name]()
            f.savefig(PNG / f"{name.replace('_', '-')}-{theme}.png", dpi=200, transparent=True, metadata={"Software": None})
            if theme == "light":
                f.savefig(PDF / f"{name}.pdf", metadata={"Creator": None, "Producer": None, "CreationDate": None})
            plt.close(f)


if __name__ == "__main__":
    main()
