"""Rebuild every table of the paper from the stored result files and compare each value with the printed one.

    python experiments/rebuild_tables.py                 all tables and the main numbers in the text
    python experiments/rebuild_tables.py mission survey  only these parts
    python experiments/rebuild_tables.py --save          also write results/CHECK_AGAINST_PAPER.md

Runs on a normal laptop in less than a minute. No GPU, no dataset and no simulation is needed.
Each part returns rows (label, value in the paper, value rebuilt here). Values are compared as printed."""
import argparse
import contextlib
import csv
import io
import json
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import mean

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
RES, SIM = ROOT / "results", ROOT / "hawk/simulator"
SEEDS = ("1729", "2718", "31415")


def load(path):
    return json.loads((RES / path).read_text(encoding="utf8"))


def table(path):
    with open(path, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def s2(x, d=2):
    """Signed number as printed in the paper; rounding to zero gives +0.00."""
    t = f"{x:+.{d}f}"
    return t.replace("-", "+") if float(t) == 0 else t


def cells(row, paper, rebuilt):
    return [(f"{row}: {name}", p, r) for (name, p), r in zip(paper.items(), rebuilt)]


# ---------------------------------------------------------------- tables
def knowledge_value():
    """Table: Knowledge gain across conditions, development data (tab:knowledge_value)"""
    P = """Clean|clean|1|47.43|-0.48|-0.02|--
Fog 1|fog_1|1|45.79|-0.13|+0.34|-0.37
Fog 5|fog_5|1|41.94|+0.17|+0.68|-0.32
Fog (archived)|archive_fog|3|40.33|+0.43|+0.74|-0.26
Snow 1|snow_1|3|36.33|+1.19|+1.68|-1.12
Snow 5|snow_5|1|21.55|+0.69|+1.35|-1.24
Frost 1|frost_1|1|41.27|+0.98|+1.37|-0.60
Frost 5|frost_5|3|26.58|+1.15|+3.08|-0.18
Brightness 1|brightness_1|1|46.20|+0.40|+0.72|-0.02
Brightness 5|brightness_5|3|42.05|+0.96|+1.26|-0.03
Motion blur 1|motion_blur_1|3|34.57|+4.13|+5.37|-0.12
Motion blur 5|motion_blur_5|3|11.28|+1.60|+2.96|-0.11"""
    T = {(r["condition"], r["variant"], r["panel"], int(r["n"])): r for r in table(RES / "02_knowledge_value/analysis/trajectory_means.csv") if r["phase"] == "dev"}
    out = []
    for line in P.split("\n"):
        name, c, orders, *paper = line.split("|")
        v = next(v for v in ("published", "screen") if (c, v, "target", 1000) in T and T[c, v, "target", 1000]["orders"] == orders)
        got = [f"{float(T[c, v, 'target', 0]['AP']):.2f}"] + [s2(float(T[c, v, "target", n]["AP_pp"])) for n in (512, 1000)]
        got.append("--" if c == "clean" else s2(float(T[c, v, "clean", 1000]["AP_pp"])))
        out += cells(name, dict(zip(("Source", "G(512)", "G(1000)", "Clean change"), paper)), got)
    return out


def heldout_value():
    """Table: Knowledge gain on held-out ground-level images (tab:heldout_value)"""
    P = """Motion blur 1|motion_blur_1|35.53|+4.34|+5.43|+5.38 to +5.53|+0.11
Motion blur 5|motion_blur_5|10.39|+1.94|+3.56|+3.50 to +3.64|-0.12
Frost 5|frost_5|27.24|+1.84|+2.98|+2.96 to +3.02|-0.16
Snow 1|snow_1|37.48|+1.49|+2.09|+1.80 to +2.41|-0.18
Brightness 5|brightness_5|42.35|+0.98|+1.50|+1.49 to +1.52|+0.09"""
    A = load("02_knowledge_value/held_out_run/summary.json")["A"]
    T = {(r["panel"], int(r["n"])): r for r in table(RES / "02_knowledge_value/analysis/trajectory_means.csv") if (r["phase"], r["condition"], r["variant"]) == ("confirm", "motion_blur_1", "published")}
    out = []
    for line in P.split("\n"):
        name, c, *paper = line.split("|")
        if c in A:
            a = A[c]
            got = [f"{a['AP0']:.2f}", s2(mean(a["G512"])), s2(mean(a["G1000"])), f"{s2(min(a['G1000']))} to {s2(max(a['G1000']))}", s2(mean(a["clean"]))]
        else:
            t = T["target", 1000]
            got = [f"{float(T['target', 0]['AP']):.2f}", s2(float(T["target", 512]["AP_pp"])), s2(float(t["AP_pp"])), f"{s2(float(t['AP_pp_min_order']))} to {s2(float(t['AP_pp_max_order']))}", s2(float(T["clean", 1000]["AP_pp"]))]
        out += cells(name, dict(zip(("Source", "G(512)", "G(1000)", "Range", "Clean change"), paper)), got)
    return out


def drone_ap(condition, seed, n):
    return load(f"05_drone_images/main/raw/maturity/confirm/{condition}/published/{seed}/{n:04d}_target.score.json")["AP"]


def confirmed(gains, low):
    """Rule fixed before the tests: mean of at least one point, every order positive, interval above zero."""
    return "yes" if mean(gains) >= 1 and min(gains) > 0 and low > 0 else "no"


def drone_gain():
    """Table: Knowledge gain on held-out drone images (tab:drone_gain)"""
    P = """Natural|clean|23.76|+0.02|+0.00|[-0.11,+0.09]|no
Fog|fog_3|11.60|+8.40|+8.58|[+6.93,+9.14]|yes
Low contrast|contrast_3|8.42|+10.39|+10.83|[+8.49,+13.09]|yes
Frost|frost_3|11.11|+1.03|+1.79|[+1.07,+2.54]|yes
Motion blur|motion_blur_3|7.21|+1.75|+1.78|[+1.25,+2.35]|yes
Snow|snow_3|10.80|+0.60|+1.21|[+0.45,+1.68]|yes
Brightness|brightness_3|20.33|+0.27|+0.53|[+0.22,+0.89]|no"""
    I = load("05_drone_images/main/results/intervals.json")
    out = []
    for line in P.split("\n"):
        name, c, *paper = line.split("|")
        ap = {n: [drone_ap(c, s, n) for s in SEEDS] for n in (0, 512, 1000)}
        g = {n: [a - b for a, b in zip(ap[n], ap[0])] for n in (512, 1000)}
        lo, hi = I[c]["low"], I[c]["high"]
        got = [f"{mean(ap[0]):.2f}", s2(mean(g[512])), s2(mean(g[1000])), f"[{s2(lo)},{s2(hi)}]", confirmed(g[1000], lo)]
        out += cells(name, dict(zip(("Source", "G(512)", "G(1000)", "95% interval", "Confirmed"), paper)), got)
    return out


def real():
    """Table: Knowledge gain in real conditions (tab:real)"""
    F = RES / "06_real_conditions"
    J = {k: load(f"06_real_conditions/{k}/results/{f}.json") for k, f in (("night", "night"), ("fog_videos", "fog"), ("haze", "fog"))}
    I = dict(night=load("06_real_conditions/night/results/night_intervals.json"), fog_videos=load("06_real_conditions/fog_videos/results/fog_intervals.json"))
    H = load("06_real_conditions/haze/results/fog_report.json")
    size = {k: {q: len(v) for q, v in json.loads((F / k / "frozen/images.json").read_text()).items() if q.endswith("_panel")} for k in J}
    P = """Night (VisDrone)|night|night|582|17.48|-0.29|[-0.92,+0.32]|no
Haze (HazyDet)|haze|fog|200|25.55|+0.06|[-0.81,+1.05]|no
Fog videos (UAVDT)|fog_videos|fog|546|3.87|+1.18|[+0.62,+1.96]|yes
Day control (VisDrone)|night|day|553|26.90|+0.08|[-0.10,+0.25]|--
Day control (UAVDT)|fog_videos|day|342|17.16|+0.13|[-0.98,+0.93]|--"""
    out = []
    for line in P.split("\n"):
        name, study, kind, *paper = line.split("|")
        rows = [J[study][s][kind] for s in SEEDS]
        g = [r[-1] - r[0] for r in rows]
        lo, hi = (I[study][kind]["low"], I[study][kind]["high"]) if study in I else find_interval(H)
        got = [str(size[study][f"{kind}_panel"]), f"{rows[0][0]:.2f}", s2(mean(g)), f"[{s2(lo)},{s2(hi)}]", "--" if kind == "day" else confirmed(g, lo)]
        out += cells(name, dict(zip(("Test images", "Source", "Gain", "95% interval", "Confirmed"), paper)), got)
    return out


def find_interval(d):
    if "low" in d:
        return d["low"], d["high"]
    for v in d.values():
        if isinstance(v, dict):
            r = find_interval(v)
            if r:
                return r
        if isinstance(v, list) and len(v) == 2 and v[0] < v[1]:
            return v
    return None


def parameters():
    """Table: Default simulation parameters (tab:parameters)"""
    import yaml
    c = yaml.safe_load((SIM / "kaho_mission_v1/configs/default.yaml").read_text(encoding="utf8"))
    p, b = c["power_w"], c["buildings"]
    kt = load("knowledge_transfer/summary.json")["sizes"]
    s = json.loads((SIM / "kaho_remaining_validation_v1/configs/scenarios.json").read_text())
    short, long = s["short"]["deadline_s"], s["long"]["deadline_s"]
    return cells("Setting", {
        "Area; grids": "2x2 km; 4", "Initial active and reserve UAVs": "4 and 2", "Survey and transit speed": "5 and 10 m/s", "Strip spacing; follow-up time": "80 m; 5 s",
        "Follow-up density": "48 per km2", "Survey, transit; hover, upload": "150, 180; 150, 160 W", "Battery; endurance": "270 kJ; 30 min", "Landing energy reserve": "20%", "Deadline": "90 min (short: 60; long: 120)", "Knowledge payload": "137.83 KB"},
        [f"{c['area_m'][0]//1000}x{c['area_m'][1]//1000} km; {c['grid_shape'][0]*c['grid_shape'][1]}", f"{c['initial_active']} and {c['physical_fleet']-c['initial_active']}", f"{c['survey_speed_mps']} and {c['travel_speed_mps']} m/s",
         f"{c['camera_footprint_m'][0]*(1-c['cross_overlap']):.0f} m; {c['observation_dwell_s']} s", f"{b['density_per_km2']*b['followup_probability']:.0f} per km2", f"{p['survey']}, {p['travel']}; {p['hover']}, {p['communication']} W",
         f"{p['survey']*c['endurance_s']/1000:.0f} kJ; {c['endurance_s']//60} min", f"{100*c['safety_fraction']:.0f}%", f"{c['deadline_s']//60} min (short: {short//60}; long: {long//60})", f"{kt['payload_bytes']/1000+.0001:.2f} KB"])


def fleet_requirement():
    """Table: Physical UAVs required for 95% mission completion reliability (tab:fleet_requirement)"""
    R = defaultdict(dict)
    for r in table(RES / "07_fleet_and_retirement/fleet_certification/certificates.csv"):
        R[r["scenario"], r["arm"]][int(r["physical"])] = float(r["bound"]) >= .95 and float(r["violations"]) == 0

    def smallest(scenario, arm):
        d = R[scenario, arm]
        return next((str(n) for n in sorted(d) if d[n]), "--")      # smallest certified fleet, as in fleet_certification/fleet.csv
    P = """Default|default|10|9|10
Low workload|low|6|6|6
High workload|high|--|13|12
Short deadline|short|14|13|12
Long deadline|long|8|7|7"""
    out = []
    for line in P.split("\n"):
        name, s, *paper = line.split("|")
        out += cells(name, dict(zip(("Static", "HAWK", "HAWK-R"), paper)), [smallest(s, a) for a in "AFG"])
    return out


def quiet_report(module, path, home, tag="final"):
    """Run the study's own report function on the stored rows. It writes to a temporary folder, never into results/."""
    keep = home.H
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        home.H = Path(t)
        if module is not home and hasattr(module, "H"):
            module.H = Path(t)
        rows = home.F.unpack(path) if hasattr(home, "F") else module.F.unpack(path)
        module.report(rows, tag)
        files = {p.name: json.loads(p.read_text(encoding="utf8")) for p in Path(t).glob("*.json")}
    home.H = keep
    return files, rows


def mission():
    """Table: Objects found by the deadline (tab:mission). Means and intervals are computed again from the rows of all missions."""
    sys.path.insert(0, str(ROOT / "experiments/09_objects_found"))
    import confirm as C
    files, rows = quiet_report(C, RES / "09_objects_found/confirm_final.zst", C.M)
    J = files["confirm_final.json"]
    assert J == load("09_objects_found/confirm_final.json"), "summary file differs from the rows"
    R = {(r["setting"], r["case"], r["arm"]): r for r in J}
    P = """Static, no knowledge|Static, start from zero|25.96|+2.50|[+2.44,+2.55]|100%
HAWK, no knowledge|Field-only help, start from zero|26.36|+2.10|[+2.06,+2.13]|100%
HAWK, own knowledge only|Field-only help, drone keeps own knowledge|26.70|+1.76|[+1.72,+1.79]|94%
HAWK, random checkpoint|Field-only help, random stored knowledge|27.48|+0.97|[+0.93,+1.02]|78%
HAWK-R|HAWK old: spares also help + knowledge|27.57|+0.89|[+0.80,+0.97]|66%
HAWK|HAWK new: field-only help + knowledge|28.45|--|--|44%"""
    out = []
    for line in P.split("\n"):
        name, arm, *paper = line.split("|")
        r = R["short", "weather", arm]
        d = r["diff"]
        got = [f"{r['found']:.2f}"] + (["--", "--"] if name == "HAWK" else [s2(d[0]), f"[{s2(d[1])},{s2(d[2])}]"]) + [f"{100*r['zero']:.0f}%"]
        out += cells(name, dict(zip(("Found", "Gain", "95% interval", "Untrained starts"), paper)), got)
    N, G, S = "HAWK new: field-only help + knowledge", "HAWK old: spares also help + knowledge", "Field-only help, start from zero"
    out.append(("Text: gain with a 90-minute deadline", "3.11", f"{R['default', 'weather', S]['diff'][0]:.2f}"))
    out.append(("Text: gain when all grids are clear", "-0.03", s2(R["short", "clear", S]["diff"][0])))
    out.append(("Text: 14 UAVs, HAWK-R and HAWK", "32.1% and 31.2%", f"{R['short', 'weather', G]['by_fleet']['14']:.1f}% and {R['short', 'weather', N]['by_fleet']['14']:.1f}%"))
    first = {(r["name"], r["arm"]): r for r in load("09_objects_found/results_final.json")}
    d = first["weather, 4 photos per cell, 60 min, 0.5 Mbps", "2 Work handoff, start from zero"]["diff"]
    out.append(("Text: first study, HAWK-R against no knowledge", "1.17 [+1.13,+1.23]", f"{d[0]:.2f} [{s2(d[1])},{s2(d[2])}]"))
    out.append(("Text: first study, HAWK-R below field-only help by", "0.85", f"{-first['weather, 4 photos per cell, 60 min, 0.5 Mbps', '7 Field-only help + knowledge handoff']['diff'][0]:.2f}"))
    e = [first[f"weather, {n} photos per cell, 60 min, 0.5 Mbps", "2 Work handoff, start from zero"]["diff"][0] for n in (1, 8)]
    out.append(("Text: first study, one and eight images per cell", "0.21 and 1.65", f"{e[0]:.2f} and {e[1]:.2f}"))
    return out


def survey():
    """Table: HAWK and published survey methods (tab:survey). Means and intervals are computed again from the rows of all missions."""
    sys.path[:0] = [str(ROOT / "hawk/baselines"), str(ROOT / "experiments/10_survey_methods"), str(ROOT / "experiments/09_objects_found")]
    import final as X
    files, rows = quiet_report(X, RES / "10_survey_methods/rows_final.zst", X.B)
    J = files["results_final.json"]
    assert J == load("10_survey_methods/results_final.json"), "summary file differs from the rows"
    P = """Static|Static|26.10|+2.35 [2.29,2.40]|30.43|14/14|12/8
CBBA|CBBA|26.65|+1.79 [1.72,1.87]|29.66|11/9|11/8
DARP|DARP|27.07|+1.38 [1.31,1.45]|30.42|12/9|10/8
DARP+handoff|DARP + knowledge handoff|28.16|+0.29 [0.22,0.36]|32.23|12/10|10/6
HAWK|HAWK|28.45|--|33.12|13/10|10/6"""
    out = []
    for line in P.split("\n"):
        name, arm, *paper = line.split("|")
        a, b = J["short|" + arm], J["default|" + arm]
        d = a["diff"]
        got = [f"{a['found']:.2f}", "--" if name == "HAWK" else f"{s2(d[0])} [{d[1]:.2f},{d[2]:.2f}]", f"{b['found']:.2f}", f"{a['full']}/{b['full']}", f"{a['f30']}/{b['f30']}"]
        out += cells(name, dict(zip(("Found, 60 min", "HAWK gain", "Found, 90 min", "UAVs, full map", "UAVs, 30% found"), paper)), got)
    out.append(("Text: area covered, DARP and HAWK", "85.9% and 84.2%", f"{J['short|DARP']['area']:.1f}% and {J['short|HAWK']['area']:.1f}%"))
    out.append(("Text: minutes to 95% of the area with 12 UAVs (HAWK, DARP, CBBA, static)", "47, 43, 37, 22", ", ".join(f"{J['short|' + a]['t95']:.0f}" for a in ("HAWK", "DARP", "CBBA", "Static"))))
    return out


# ---------------------------------------------------------------- main numbers in the text and in the figures
def text_numbers():
    """Main numbers in the text and the figures"""
    out = []

    def add(label, paper, got):
        out.append((label, paper, got))
    a = load("01_exact_handoff/analysis/summary.json")
    t, p = a["timing"], a["primary"]
    add("Exact handoff: transfers, tiles, detections", "384, 18,048, 1,393,357", f"{t['count']}, {t['prediction_tiles']:,}, {t['detections']:,}")
    k = load("knowledge_transfer/summary.json")["sizes"]
    add("Payload smaller than the full state by", "99.69%", f"{100 * (1 - k['payload_bytes'] / k['full_bytes']):.2f}%")
    add("Median save and load time", "5.8 and 17.8 ms", f"{t['serialize_ms']['median']:.1f} and {t['load_ms']['median']:.1f} ms")
    add("HAWK over a cold start right after replacement (Fig. continuity)", "+0.046 [-0.004,0.098]", f"{p['map50_95_pp']:+.3f} [{p['map50_95_pp_lo']:.3f},{p['map50_95_pp_hi']:.3f}]")
    r = [x for x in table(RES / "01_exact_handoff/analysis/paired_missions.csv") if (x["scenario"], x["uavs"], x["policy"], x["comparator"]) == ("main", "5", "P3", "P1")][0]
    add("The same over the whole mission", "+0.029 [-0.006,0.070]", f"{float(r['average_map50_95_pp']):+.3f} [{float(r['average_map50_95_pp_lo']):.3f},{float(r['average_map50_95_pp_hi']):.3f}]")
    g = defaultdict(list)
    for r in table(RES / "02_knowledge_value/analysis/transfer_checkpoints.csv"):
        if r["phase"] == "confirm":
            g[r["policy"], int(r["n"])].append(float(r["ap_minus_donor_pp"]))
    add("Cold start behind the outgoing UAV after 0, 256, 512 images (Fig. recovery a)", "5.43, 2.49, 1.12", ", ".join(f"{-mean(g['P1', n]):.2f}" for n in (0, 256, 512)))
    add("Third order after 1,000 images; HAWK after 1,000 images", "-0.13; +0.21", f"{min(g['P1', 1000]):+.2f}; {mean(g['P3', 1000]):+.2f}")
    c = load("02_knowledge_value/held_out_run/summary.json")["C"]
    add("Rate 0.003: behind at 256 images; clean images (Fig. recovery b)", "0.60; -1.16", f"{-c['0.003']['gap_to_donor']['256']:.2f}; {c['0.003']['clean']:+.2f}")
    x = load("04_compatibility/xbd_similarity/summary.json")
    add("Compatibility on xBD: same acquisition, California to Florence", "0.870, 0.295", f"{x['matched_within_K']:.3f}, {x['matched_cross_K']:.3f}")
    x = load("04_compatibility/xbd_transfer_test/summary.json")["primary"]
    add("Mean Spearman on xBD", "-0.155 [-0.322,0.149]", f"{x['estimate']:.3f} [{x['lower']:.3f},{x['upper']:.3f}]")
    b = load("02_knowledge_value/held_out_run/summary.json")["B"]
    q = b["policies"]
    add("Mismatched knowledge that lowers accuracy (Fig. cross_environment)", "13 of 25", f"{b['harmful']} of {b['mismatched']}")
    add("Gain of the highest score and of a random checkpoint", "2.60, 0.61", f"{mean(q['highest_K']):.2f}, {mean(q['random']):.2f}")
    add("Matching checkpoint withheld: score, best, random; best found", "0.21, 1.10, 0.12; 2 of 6", f"{mean(q['loo_highest_K']):.2f}, {mean(q['loo_oracle']):.2f}, {mean(q['loo_random']):.2f}; {sum(q['loo_hit'])} of 6")
    N = ["clean", "fog_3", "contrast_3", "frost_3", "motion_blur_3", "snow_3", "brightness_3"]
    AB = {s: load(f"05_drone_images/main/results/ab_{s}.json") for s in SEEDS}
    K = load("05_drone_images/main/results/hawk_score.json")
    G = {(d, r): mean(AB[s][f"{d}|{r}"] for s in SEEDS) for d in N for r in N}
    bad = [G[d, r] for d in N[1:] for r in N if d != r]
    add("Drone images: mismatched knowledge that lowers accuracy; worst (Fig. drone_matrix)", "25 of 36; -4.00", f"{sum(v < 0 for v in bad)} of {len(bad)}; {min(bad):.2f}")
    pick = {(s, r): max(N, key=lambda d: K[s][f"{d}|{r}"]) for s in SEEDS for r in N}
    add("Matching checkpoint selected", "21 of 21", f"{sum(pick[s, r] == r for s in SEEDS for r in N)} of {len(pick)}")
    add("Mean gain, selected and random checkpoint", "3.53, 0.17", f"{mean(AB[s][f'{pick[s, r]}|{r}'] for s in SEEDS for r in N):.2f}, {mean(G.values()):.2f}")
    d = load("05_drone_images/main/results/development.json")["gains"]["published"]["clean"]
    add("Unmodified development images: source and change", "27.20, -0.12", f"{d['source']:.2f}, {d['G1000']:.2f}")
    F = RES / "07_fleet_and_retirement"
    f = table(F / "fleet_estimate/sizing.csv")
    add("Fleet estimate too small", "1,003 of 1,100", f"{sum(float(r['predicted']) < float(r['exact']) for r in f):,} of {len(f):,}")
    r = [r for r in table(F / "reserve_sizing/sizing.csv") if (r["scenario"], r["active"], r["target"], r["model"]) == ("default", "4", "0.95", "prediction")][0]
    add("Reserves: Poisson model and simulation", "15, 8", f"{float(r['predicted']):.0f}, {float(r['smallest_certified']):.0f}")
    r = [r for r in table(F / "reserve_sizing/summary.csv") if (r["scenario"], r["active"], r["reserve"]) == ("heterogeneous", "4", "6")][0]
    done = next((v for k, v in r.items() if k in ("full_successes", "complete_successes", "mission_successes")), None)
    add("Strong heterogeneity, six reserves: missions finished", "21 of 800", f"{float(done):.0f} of {float(r['n']):.0f}" if done else "column not found")
    c = {(r["scenario"], r["arm"], r["physical"]): r for r in table(F / "fleet_certification/certificates.csv")}
    e = {(r["arm"], r["physical"]): r for r in table(F / "cbba_comparison/summary.csv")}
    add("12 UAVs, 60 minutes: HAWK, HAWK-R (Fig. fleet_reliability)", "727, 792 of 800", f"{c['short', 'F', '12']['full_successes']}, {c['short', 'G', '12']['full_successes']} of 800")
    add("Adjusted lower bound of HAWK-R with 12 UAVs", "97.30%", f"{100 * float(c['short', 'G', '12']['bound']):.2f}%")
    first = lambda arm: min(int(n) for (a_, n), v in e.items() if a_ == arm and v["certified"] == "1")
    add("Adapted CBBA and one-pass greedy, both with reserves, need", "12, 12", f"{first('CBBA')}, {first('greedy')}")
    from scipy.stats import beta
    add("Successes out of 800 needed for certification", "779", str(next(x for x in range(1, 800) if beta.ppf(.05 / 75, x, 801 - x) >= .95)))
    T = SIM / "kaho_retirement_v1/results"
    r = {(r["right"], r["metric"]): float(r["mean"]) for r in table(T / "paired_differences.csv") if (r["scenario"], r["left"]) == ("default", "Dynamic-KAHO") and r["mean"]}
    add("Dynamic retirement against fixed 25% and 30%: survey time (s)", "36.17, 351.67", ", ".join(f"{r[f'Fixed-{k}-KAHO', 'productive_survey_s']:.2f}" for k in (25, 30)))
    add("The same, completed workload (points)", "0.33, 3.02", ", ".join(f"{r[f'Fixed-{k}-KAHO', 'survey_completion_pct']:.2f}" for k in (25, 30)))
    add("Extra unused energy per retired sortie (Fig. retirement)", "0.80, 11.99 kJ", ", ".join(f"{-r[f'Fixed-{k}-KAHO', 'mean_retirement_excess_j'] / 1000:.2f}" for k in (25, 30)) + " kJ")
    m = {(r["policy"], r["noise"], int(r["level"])): r for r in table(F / "margin_test/retirement.csv")}
    add("Returns 5% costlier: missions with a violation, without margin", "92", m["dynamic", "False", 5]["violating"])
    add("With margin, errors up to 20%: missions with a violation", "0", str(sum(int(m["robust", n, k]["violating"]) for n in ("False", "True") for k in (0, 2, 5, 10, 15, 20) if ("robust", n, k) in m)))
    r = [r for r in table(F / "margin_test/retirement_paired.csv") if (r["noise"], r["level"], r["metric"], r["ref"]) == ("False", "0", "pct", "dynamic")][0]
    add("Cost of the margin (points)", "0.66 [0.55,0.76]", f"{-float(r['gain']):.2f} [{-float(r['high']):.2f},{-float(r['low']):.2f}]")
    r = [r for r in table(F / "retirement_stress/summary.csv") if r["case"] == "return_105" and r["arm"].lower() == "dynamic"][0]
    add("Stress test without margin, 5% error: missions with a violation", "99 of 100", f"{float(r['any_violation_successes']):.0f} of {r['n']}")
    v = [r for r in table(F / "retirement_stress/sortie_outcomes.csv") if r["arm"] == "Dynamic" and r["case"] in ("return_105", "timeout_600")]
    low = max(54000 - float(r["remaining_j"]) for r in v if r["case"] == "return_105") / 1000
    add("The same: largest shortfall of the reserve", "1.1 kJ (0.4%)", f"{low:.1f} kJ ({100 * low / 270:.1f}%)")
    add("Unexpected wait of 600 s: UAVs that still return", "0", str(sum(r["outcome"] != "depleted" for r in v if r["case"] == "timeout_600")))
    s = {(r["scenario"], r["policy"]): float(r["mean"]) for r in table(T / "summary.csv") if r["metric"] == "survey_completion_pct" and r["mean"]}
    add("Workload at 0.5 Mbps: HAWK, full model, no transfer (Fig. bandwidth)", "94.03%, 40.03%, 94.16%", ", ".join(f"{s['bandwidth_0p5', 'Dynamic-' + k]:.2f}%" for k in ("KAHO", "FullModel", "NoKT")))
    h = [s[f"bandwidth_{b_}", "Dynamic-KAHO"] for b_ in ("0p1", "0p5", "1", "5", "20")] + [s["default", "Dynamic-KAHO"]]
    add("HAWK over all link rates", "93.67-94.15%", f"{min(h):.2f}-{max(h):.2f}%")
    j = {(r["setting"], r["policy"]): r for r in table(SIM / "kaho_joint_game_v1/results/summary.csv") if r["split"] == "evaluation"}
    gain = lambda st, p_: float(j[st, p_]["completed_pct_mean"]) - float(j[st, "A"]["completed_pct_mean"])
    sets = sorted({k[0] for k in j})
    add("Reallocation over static, default and heterogeneous: HAWK (Fig. reallocation)", "8.45, 8.31", f"{gain('default', 'C'):.2f}, {gain('heterogeneous', 'C'):.2f}")
    add("The same for HAWK-R", "7.21, 6.92", f"{gain('default', 'G'):.2f}, {gain('heterogeneous', 'G'):.2f}")
    add("Scenarios where HAWK equals or exceeds HAWK-R; missions", "8 of 10; 160", f"{sum(gain(x, 'C') >= gain(x, 'G') - 1e-9 for x in sets)} of {len(sets)}; {sum(int(j[x, 'A']['missions']) for x in sets)}")
    x = (RES / "09_objects_found/real_size_check/RESULTS.txt").read_text(encoding="utf8")
    short = x[x.index("## f_short"):x.index("## f_long")]
    conf = x[x.index("## f_conf"):x.index("## f_short")]
    v = lambda text, key: re.search(re.escape(key) + r"\s+\+?(-?[\d.]+)", text).group(1)
    add("Real checkpoint size and final helper rule: HAWK over DARP, CBBA, no knowledge", "1.16, 1.58, 1.86", ", ".join((v(short, "final HAWK minus DARP"), v(short, "final HAWK minus CBBA"), v(conf, "final HAWK minus COLD"))))
    add("The same: handoff added to DARP", "0.85", v(short, "DARP+handoff(real) minus DARP"))
    return out


def more_text_numbers():
    """More numbers from the text"""
    import numpy as np
    from scipy.stats import spearmanr
    out = []

    def add(label, paper, got):
        out.append((label, paper, got))
    r = [x for x in table(RES / "01_exact_handoff/analysis/recovery_curve.csv") if (x["policy"], x["tolerance_pp"], x["offset"]) == ("P1", "0.1", "0")][0]
    add("xBD: cold starts that match at once (tolerance 0.10)", "92 of 96", f"{round(float(r['cumulative']) * int(r['matched_rows']))} of {r['matched_rows']}")
    r = [x for x in load("02_knowledge_value/analysis/paired_intervals.json") if (x["phase"], x["condition"], x["panel"]) == ("confirm", "motion_blur_1", "target")][0]
    add("Mild motion blur, held-out: gain and jackknife interval", "+5.43 [3.95,6.91]", f"{r['gain_pp']:+.2f} [{r['lo_pp']:.2f},{r['hi_pp']:.2f}]")
    add("Clean images after recovery at the published rate", "+0.09", f"{load('02_knowledge_value/held_out_run/summary.json')['C']['0.001']['clean']:+.2f}")
    g, k = defaultdict(list), defaultdict(list)
    for r in (x for x in load("04_compatibility/cross_environment/held_out/matrix.json")["rows"] if "K" in x):
        g[r["donor"], r["receiver"]].append(r["gain"])
        k[r["donor"], r["receiver"]].append(r["K"])
    g, k = {x: mean(v) for x, v in g.items()}, {x: mean(v) for x, v in k.items()}
    bad = [x for x in g if x[0] != x[1]]
    add("COCO: worst mismatched knowledge", "-1.33", f"{min(g[x] for x in bad):.2f}")
    add("Strong blur knowledge under mild blur; the reverse", "4.89; 0.87", f"{g['motion_blur_5', 'motion_blur_1']:.2f}; {g['motion_blur_1', 'motion_blur_5']:.2f}")
    add("Spearman of score and gain, mismatched pairs", "0.28", f"{spearmanr([k[x] for x in bad], [g[x] for x in bad]).statistic:.2f}")
    b = load("02_knowledge_value/held_out_run/summary.json")["B"]["policies"]["loo_highest_K"]
    add("Matching checkpoint withheld: receivers that lose accuracy", "2", str(sum(v < 0 for v in b)))
    x = (RES / "05_drone_images/first_study/RESULTS.md").read_text(encoding="utf8")
    r = [c.strip() for c in x[x.index("## Held-out gains"):].split("| natural |")[1].split("\n")[0].split("|")]
    add("First drone study, unmodified images: source, change", "16.04, -3.29 [-3.94, -2.59]", f"{r[0]}, {r[2]} {r[3]}")
    N = ["clean", "fog_3", "contrast_3", "frost_3", "motion_blur_3", "snow_3", "brightness_3"]
    AB = {s: load(f"05_drone_images/main/results/ab_{s}.json") for s in SEEDS}
    K = load("05_drone_images/main/results/hawk_score.json")
    G = {(d, r): mean(AB[s][f"{d}|{r}"] for s in SEEDS) for d in N for r in N}
    S = {(d, r): mean(K[s][f"{d}|{r}"] for s in SEEDS) for d in N for r in N}
    pick = {r: max((d for d in N if d != r), key=lambda d: S[d, r]) for r in N}
    best = {r: max((d for d in N if d != r), key=lambda d: G[d, r]) for r in N}
    add("Drone images, matching checkpoint withheld: best one found; frost gets", "5 of 7; snow_3 -2.90", f"{sum(pick[r] == best[r] for r in N)} of 7; {pick['frost_3']} {G[pick['frost_3'], 'frost_3']:.2f}")
    add("Brightness: best knowledge", "frost_3", max(N, key=lambda d: G[d, "brightness_3"]))
    F = load("06_real_conditions/fog_videos/results/fog.json")
    H = load("06_real_conditions/haze/results/fog.json")
    W = load("06_real_conditions/night/results/night.json")
    d = [F[s]["fog"][-1] - F[s]["fog"][0] for s in SEEDS]
    add("Fog videos: gain across orders; score after 1,000 images", "1.06 to 1.29; 5.05", f"{min(d):.2f} to {max(d):.2f}; {mean(F[s]['fog'][-1] for s in SEEDS):.2f}")
    add("Fog knowledge on day images of the same dataset", "+0.66", f"{mean(F[s]['fog_on_day'] - F[s]['day'][0] for s in SEEDS):+.2f}")
    add("Fog videos: replacement after 400 images, handoff and cold start", "3.82, 2.79", f"{mean(F[s]['handoff'][-1] for s in SEEDS):.2f}, {mean(F[s]['recovery'][-1] for s in SEEDS):.2f}")
    add("Haze: day, matching and night knowledge", "+0.62, +0.06, -1.00", ", ".join(f"{mean(v):+.2f}" for v in ([H[s]["day_on_fog"] - H[s]["fog"][0] for s in SEEDS], [H[s]["fog"][-1] - H[s]["fog"][0] for s in SEEDS], [H[s]["night_on_fog"] - H[s]["fog"][0] for s in SEEDS])))
    right = 0
    for name, a in (("fog_videos/results/fog_score.json", "fog"), ("night/results/night_score.json", "night")):
        q = load("06_real_conditions/" + name)
        right += sum(q[s][f"{r}|{r}"] > max(q[s][f"{a}|day"] if r == "day" else q[s][f"day|{a}"], 0) for s in SEEDS for r in (a, "day"))
    q = load("06_real_conditions/haze/results/fog_report.json")["score"]
    right += sum(max(q[s], key=q[s].get) == "fog" for s in SEEDS)
    add("Real conditions: matching checkpoint selected", "15 of 15", f"{right} of 15")
    j = {(r["setting"], r["policy"]): r for r in table(SIM / "kaho_joint_game_v1/results/summary.csv") if r["split"] == "evaluation"}
    sets = sorted({x[0] for x in j})
    add("Game with reserves equals the one-pass greedy rule in all scenarios", "10 of 10", f"{sum(j[x, 'F']['completed_pct_mean'] == j[x, 'G']['completed_pct_mean'] for x in sets)} of {len(sets)}")
    q = load("05_drone_images/main/quality/quality.json")
    add("Labelled test objects; test images", "73,973; 1,610", f"{q['objects']:,}; {q['images']:,}")
    q = load("05_drone_images/main/frozen/images.json")
    add("Drone images: training, development, held-out", "4,101; 548; 1,610", f"{len(q['source']):,}; {len(q['dev_panel'])}; {len(q['confirm_panel']):,}")
    e = load("05_drone_images/main/photo_example/found_per_photo.json")["300014"]
    add("Fig. architecture: objects, found without and with knowledge", "60, 22, 37", ", ".join(map(str, e[:3])))
    add("Fig. architecture: scores of blur, frost and fog knowledge in fog", "0.57, 0.60, 0.91", ", ".join(f"{K['1729'][f'{d}|fog_3']:.2f}" for d in ("motion_blur_3", "frost_3", "fog_3")))
    J = load("10_survey_methods/results_final.json")
    pct = lambda st, a: f"{100 * J[f'{st}|{a}']['diff'][0] / J[f'{st}|{a}']['found']:.0f}%"
    add("HAWK over DARP and CBBA, relative: 60 and 90 minutes", "5%, 7%; 9%, 12%", f"{pct('short', 'DARP')}, {pct('short', 'CBBA')}; {pct('default', 'DARP')}, {pct('default', 'CBBA')}")
    sys.path[:0] = [str(ROOT / "hawk/baselines"), str(ROOT / "experiments/10_survey_methods"), str(ROOT / "experiments/09_objects_found")]
    import base as B
    rows = defaultdict(list)
    for r in B.F.unpack(RES / "10_survey_methods/rows_final.zst"):
        rows[r["setting"], r["arm"], r["seed"]].append(100 * r["found"])
    seeds = sorted({x[2] for x in rows})
    d = {st: np.array([mean(rows[st, "DARP + knowledge handoff", s]) - mean(rows[st, "DARP", s]) for s in seeds]) for st in ("short", "default")}
    boot = d["short"][np.random.default_rng(20261227).integers(0, len(seeds), (10000, len(seeds)))].mean(1)
    add("Handoff added to DARP: 60 minutes; 90 minutes", "1.09 [+1.07,+1.12]; 1.81", f"{d['short'].mean():.2f} [{np.quantile(boot, .025):+.2f},{np.quantile(boot, .975):+.2f}]; {d['default'].mean():.2f}")
    add("False alarms per cell: HAWK, DARP, CBBA, static", "3.2, 2.9, 2.9, 2.9", ", ".join(f"{J['short|' + a]['fa']:.1f}" for a in ("HAWK", "DARP", "CBBA", "Static")))
    C = {(r["setting"], r["case"], r["arm"]): r for r in load("09_objects_found/confirm_final.json")}["short", "weather", "Field-only help, start from zero"]
    add("HAWK over no knowledge, relative", "8%", f"{100 * C['diff'][0] / C['found']:.0f}%")
    x = (RES / "09_objects_found/real_size_check/RESULTS.txt").read_text(encoding="utf8")
    conf, short = x[x.index("## f_conf"):x.index("## f_short")], x[x.index("## f_short"):x.index("## f_long")]
    iv = lambda text, key: re.search(re.escape(key) + r" \S+ \[\+?([\d.]+), \+?([\d.]+)\]", text).groups()
    add("Real checkpoint size: intervals for DARP, CBBA, no knowledge, DARP with handoff", "1.09-1.24, 1.50-1.65, 1.81-1.90, 0.82-0.89", ", ".join("-".join(iv(*z)) for z in ((short, "final HAWK minus DARP"), (short, "final HAWK minus CBBA"), (conf, "final HAWK minus COLD"), (short, "DARP+handoff(real) minus DARP"))))
    return out


PARTS = dict(knowledge_value=knowledge_value, heldout_value=heldout_value, drone_gain=drone_gain, real=real, parameters=parameters, fleet_requirement=fleet_requirement, mission=mission, survey=survey, text_numbers=text_numbers, more_text_numbers=more_text_numbers)
# Differences that are known and explained in RESULTS_MAP.md
KNOWN = {"Motion blur 1: Source"}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("parts", nargs="*", metavar="part", help="any of: " + ", ".join(PARTS))
    a.add_argument("--save", action="store_true")
    a = a.parse_args()
    if set(a.parts) - set(PARTS):
        sys.exit("unknown part; choose from " + ", ".join(PARTS))
    lines, good, known, bad = ["# Tables rebuilt from the stored results", "", "Made by `python experiments/rebuild_tables.py --save`. *Paper* is the printed value, *rebuilt* is computed from the files in this repository."], 0, 0, 0
    for name in a.parts or PARTS:
        rows = PARTS[name]()
        lines += ["", f"## {PARTS[name].__doc__}", "", "| Value | Paper | Rebuilt | |", "|---|---|---|---|"]
        for label, paper, got in rows:
            ok = paper == got
            note = "ok" if ok else "known difference, see RESULTS_MAP.md" if label in KNOWN else "DIFFERENT"
            good, known, bad = good + ok, known + (note[:5] == "known"), bad + (note == "DIFFERENT")
            lines.append(f"| {label} | {paper} | {got} | {note} |")
    lines += ["", f"**{good} values equal, {known} known differences, {bad} other differences.**"]
    text = "\n".join(lines) + "\n"
    sys.stdout.reconfigure(encoding="utf8")
    print(text)
    if a.save:
        (RES / "CHECK_AGAINST_PAPER.md").write_text(text, encoding="utf8", newline="\n")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
