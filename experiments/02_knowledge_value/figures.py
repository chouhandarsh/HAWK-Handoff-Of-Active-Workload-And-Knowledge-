"""Produce publication figures from measured rows, with corresponding CSV exports."""
import csv
import json
import os
from pathlib import Path
from statistics import mean

from legacy_rescore import HERE

os.environ["MPLCONFIGDIR"] = str(HERE/".mpl")
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
import numpy as np


ANALYSIS = HERE/"analysis"
OUTPUT = HERE/"figures"
BLUE = "#23598c"
GREEN = "#2a755a"
RED = "#aa4639"


def rows(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def make(width=3.5, height=2.4):
    fig, ax = plt.subplots(figsize=(width, height), layout="constrained")
    ax.grid(axis="y", color="#dddddd", linewidth=.5)
    ax.set_axisbelow(True)
    return fig, ax


def save(fig, name, data):
    for fmt in ("pdf", "png"):
        fig.savefig(OUTPUT/f"{name}.{fmt}", dpi=600)
    with (OUTPUT/f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    plt.close(fig)


def line(ax, rows, x, y, label, color, marker="o", linestyle="-"):
    ax.plot([float(r[x]) for r in rows], [float(r[y]) for r in rows], label=label, color=color,
            marker=marker, markersize=3, linestyle=linestyle, linewidth=1)


def family(row):
    key = row["condition"]
    return key if key in ("archive_fog", "clean") else key.rsplit("_", 1)[0]


def describe(key):
    return "Archived fog" if key == "archive_fog" else key.replace("_", " ").capitalize()


def stage_curves(points):
    if len(points) < 2:
        return
    for x, xlabel, name in (("n", "Adaptation images", "fig01_ap_by_images"),
                           ("device_s", "Cumulative device-stream time (s)", "fig02_ap_by_compute")):
        fig, ax = make()
        if x == "n":
            positions = [int(r["n"]) for r in points]
            line(ax, points, x, "AP", "Continual TTA", BLUE)
            ax.set_xscale("symlog", linthresh=16, base=2)
            ax.set_xticks(positions, [r["n"] for r in points], rotation=25)
        else:
            line(ax, points, x, "AP", "Continual TTA", BLUE)
        ax.axhline(float(points[0]["AP"]), color="#555555", linestyle="--", linewidth=.7, label="Frozen source")
        ax.set(xlabel=xlabel, ylabel="Held-out AP50:95 (%)")
        ax.legend(loc="best")
        save(fig, name, points)


def environmental(summary):
    finals = [r for r in summary if r["phase"] == "dev" and r["panel"] == "target" and r["n"] == "1000"
              and r["variant"] == ("published" if r["condition"] == "archive_fog" else "screen")]
    if len(finals) < 2:
        return
    fig, ax = make(6.8, 2.7)
    keys = [r["condition"] for r in finals]
    values = np.array([float(r["AP_pp"]) for r in finals])
    ax.bar(np.arange(len(keys)), values, color=[GREEN if v >= 0 else RED for v in values], width=.66)
    ax.set_xticks(np.arange(len(keys)), [describe(k) for k in keys], rotation=32, ha="right")
    ax.axhline(0, color="#555555", linewidth=.7)
    ax.set(ylabel="Gain at 1,000 images (AP points)")
    save(fig, "fig03_environment_gains", finals)
    severity = [dict(**r, family=family(r), severity=int(r["condition"].rsplit("_", 1)[1])) for r in finals
                if family(r) not in ("archive_fog", "clean")]
    if not severity:
        return
    fig, ax = make(3.5, 2.8)
    styles = ["o", "s", "^", "D", "x"]
    for i, key in enumerate(sorted({r["family"] for r in severity})):
        series = sorted([r for r in severity if r["family"] == key], key=lambda r: r["severity"])
        line(ax, series, "severity", "AP_pp", describe(key), f"C{i}", styles[i])
    ax.axhline(0, color="#555555", linewidth=.65)
    ax.set(xlabel="Corruption severity", ylabel="Gain at 1,000 images (AP points)", xticks=[1,5])
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.), ncol=3, columnspacing=.8)
    save(fig, "fig04_severity", severity)


def costs(primary, audit):
    if primary:
        n = primary[-1]["n"]
        end = primary[-1]
        data = [dict(metric="Acquisition wall time", seconds=float(end["wall_s"]), images=n, evidence="held_out_maturity"),
                dict(metric="Serialize adapter", seconds=float(end["serialize_ms"])/1000, images=n, evidence="held_out_maturity"),
                dict(metric="Decode and restore", seconds=float(end["load_verify_ms"])/1000, images=n, evidence="held_out_maturity")]
    else:
        timings = audit["timings"]
        data = [dict(metric="Online processing", seconds=timings["archived_adaptation_compute_s"], images=5000,
                     evidence="archived_fog_log"),
                dict(metric="Decode and restore", seconds=timings["archived_receiver_load_s"], images=5000,
                     evidence="archived_fog_log")]
    data = [r for r in data if r["seconds"] > 0]
    if not data:
        return
    fig, ax = make()
    ax.barh(np.arange(len(data)), [r["seconds"] for r in data], color=[BLUE, GREEN, GREEN][:len(data)], height=.48)
    ax.set(yticks=np.arange(len(data)), yticklabels=[r["metric"] for r in data], xlabel="Measured time (s, log scale)", xscale="log")
    ax.invert_yaxis()
    save(fig, "fig05_acquisition_transfer_cost", data)


def recovery(points, flags):
    if not points:
        return
    matching = [r for r in points if (r["phase"], r["condition"], r["seed"]) == (points[0]["phase"], points[0]["condition"], points[0]["seed"])]
    fig, ax = make(3.5, 2.65)
    names = {"P0": "Frozen source", "P1": "Cold-start TTA", "P2": "Transfer, frozen", "P3": "Transfer + TTA", "P4": "Uninterrupted"}
    for i, key in enumerate(names):
        series = sorted([r for r in matching if r["policy"] == key], key=lambda r: int(r["n"]))
        line(ax, series, "n", "ap_minus_donor_pp", names[key], f"C{i}", ("s", "o", "D", "^", "x")[i])
    ax.axhline(-.1, color="#555555", linewidth=.7, linestyle="--")
    ax.set(xlabel="Images since replacement", ylabel="AP50:95 minus donor (pp)")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.), ncol=2)
    cold = next((r for r in flags if r["policy"] == "P1" and r["tolerance_pp"] == "0.1"
                 and all(r[k] == matching[0][k] for k in ("phase", "condition", "seed"))), None)
    if cold and cold["reached"] == "False":
        ax.text(.98, .06, "Cold start censored", ha="right", va="bottom", transform=ax.transAxes)
    save(fig, "fig06_recovery", matching)


def forgetting(summary):
    data = [r for r in summary if r["phase"] == "dev" and r["panel"] == "clean" and r["n"] == "1000"
            and r["variant"] == ("published" if r["condition"] == "archive_fog" else "screen")]
    if not data:
        return
    fig, ax = make(6.8 if len(data)>6 else 3.5, 2.6)
    values = [float(r["AP_pp"]) for r in data]
    ax.bar(np.arange(len(data)), values, color=[GREEN if v >= 0 else RED for v in values], width=.65)
    ax.set_xticks(np.arange(len(data)), [describe(r["condition"]) for r in data], rotation=31, ha="right")
    ax.set(ylabel="Clean-panel AP change (pp)")
    ax.axhline(0, color="#555555", linewidth=.65)
    save(fig, "fig07_clean_forgetting", data)


def late_change(summary):
    pairs = {}
    for r in summary:
        if r["phase"] == "dev" and r["panel"] == "target" and r["n"] in ("512", "1000") and r["variant"] in ("published", "screen"):
            pairs.setdefault((r["condition"], r["variant"]), {})[r["n"]] = r
    data = [dict(condition=key, orders=r["512"]["orders"], first_images=512, last_images=1000,
                 first_gain_pp=r["512"]["AP_pp"], last_gain_pp=r["1000"]["AP_pp"],
                 late_gain_pp=float(r["1000"]["AP_pp"])-float(r["512"]["AP_pp"]))
            for (key, variant), r in pairs.items() if len(r)==2 and variant == ("published" if key == "archive_fog" else "screen")]
    if not data:
        return
    fig, ax = make(6.8 if len(data)>6 else 3.5, 2.75)
    for i, row in enumerate(data):
        values = [float(row[k]) for k in ("first_gain_pp", "last_gain_pp")]
        ax.plot([i,i], values, color=GREEN if row["late_gain_pp"] >= 0 else RED, linewidth=1.)
        ax.scatter(i, values[0], marker="o", facecolors="white", edgecolors="#555555", s=15, zorder=3,
                   label="512 images" if i == 0 else None)
        ax.scatter(i, values[1], marker="D", color=BLUE, s=13, zorder=3, label="1,000 images" if i == 0 else None)
    ax.axhline(0, color="#555555", linewidth=.6)
    ax.set_xticks(np.arange(len(data)), [describe(r["condition"]) for r in data], rotation=31, ha="right")
    ax.set(ylabel="Held-out gain over source (pp)")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.), ncol=2)
    save(fig, "fig08_late_gain", data)


def main():
    OUTPUT.mkdir(exist_ok=True)
    installed = {f.name for f in font_manager.fontManager.ttflist}
    face = next(name for name in ("Times New Roman", "Liberation Serif", "STIXGeneral") if name in installed)
    plt.rcParams.update({"font.family": face, "font.size": 8, "legend.fontsize": 7, "legend.frameon": False,
                         "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    summary = rows(ANALYSIS/"trajectory_means.csv")
    main = sorted([r for r in summary if r["phase"] == "dev" and r["condition"] == "archive_fog" and r["variant"] == "published"
                   and r["panel"] == "target"], key=lambda r: int(r["n"]))
    stage_curves(main)
    environmental(summary)
    audit = json.loads((HERE/"raw/legacy_rescore/adapter_audit.json").read_text())
    costs(main if len(main) > 1 else [], audit)
    recovery(rows(ANALYSIS/"transfer_checkpoints.csv"), rows(ANALYSIS/"recovery.csv"))
    forgetting(summary)
    late_change(summary)


if __name__ == "__main__":
    main()
