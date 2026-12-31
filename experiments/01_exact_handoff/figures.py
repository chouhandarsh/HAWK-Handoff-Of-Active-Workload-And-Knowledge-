"""Render the seven IEEE figures and their plotted data."""
import json

from common import HERE, read_csv, write_csv
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt, font_manager
import numpy as np


ANALYSIS = HERE / "analysis"
OUTPUT = HERE / "figures"
ARMS = {
    "P0": ("P0 Frozen", "#656565", ":", "s"),
    "P1": ("P1 Cold start", "#af3829", "-", "o"),
    "P2": ("P2 Transfer, frozen", "#2580ac", "--", "D"),
    "P3": ("P3 Transfer + TTA", "#147453", "-", "^"),
    "P4": ("P4 Uninterrupted", "#5a467c", "-.", "x"),
}


def configuration():
    fonts = {font.name for font in font_manager.fontManager.ttflist}
    face = next(name for name in ("Times New Roman", "Nimbus Roman", "Liberation Serif", "STIXGeneral") if name in fonts)
    plt.rcParams.update({"font.family": face, "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7,
                         "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "pdf.fonttype": 42,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.65,
                         "grid.linewidth": 0.4, "figure.dpi": 150, "savefig.dpi": 600})


def axes(height=2.4):
    fig, ax = plt.subplots(figsize=(3.5, height), layout="constrained")
    ax.grid(axis="y", color="#d8d8d8", zorder=0)
    ax.set_axisbelow(True)
    return fig, ax


def save(fig, name, rows):
    fig.savefig(OUTPUT / f"{name}.pdf")
    fig.savefig(OUTPUT / f"{name}.png", dpi=600)
    write_csv(OUTPUT / f"{name}.csv", rows)
    plt.close(fig)


def numbers(rows, field, scale=1.):
    return np.array([float(row[field]) * scale for row in rows])


def series(ax, policy, parts, x, metric, factor=1., label=None, shift=0.):
    title, color, line, point = ARMS[policy]
    positions = numbers(parts, x) + shift
    mean = numbers(parts, metric, factor)
    ax.plot(positions, mean, color=color, linestyle=line, marker=point,
            markersize=2.5, linewidth=1., label=label or title)
    return positions, mean, color


def curve(interval, n, metric, name, label):
    fig, ax = axes(2.45)
    rows = read_csv(ANALYSIS / "checkpoint_curve.csv")
    rows.sort(key=lambda r: (r["policy"], int(r["segment"]), int(r["offset"])))
    for x in range(interval, interval*n, interval):
        ax.axvline(x, color="#929292", linewidth=0.65, linestyle=(0, (3, 3)), zorder=1)
    for policy in ARMS:
        series(ax, policy, [r for r in rows if r["policy"] == policy], "images", metric, 100)
    ax.set(xlabel="Cumulative detector tiles", ylabel=label, xticks=np.arange(0, interval*n+1, interval))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False, columnspacing=0.8)
    save(fig, name, rows)


def shifts():
    fig, ax = axes(2.2)
    rows = [r for r in read_csv(ANALYSIS / "immediate_changes.csv") if r["policy"] in ("P1", "P2", "P3")]
    metric = "ap5095_change_pp"
    ax.axhline(0, color="#555555", linewidth=0.6)
    for policy, shift in (("P1", -0.19), ("P2", 0.), ("P3", 0.19)):
        parts = [r for r in rows if r["policy"] == policy]
        title, color, _, point = ARMS[policy]
        center = numbers(parts, metric)
        errors = [center-numbers(parts, metric+"_lo"), numbers(parts, metric+"_hi")-center]
        ax.errorbar(numbers(parts, "boundary")+shift, center, yerr=np.maximum(errors, 0),
                    fmt=point, markersize=4, capsize=2.3, linewidth=0.85, color=color, label=title)
    ax.set(xlabel="Handoff", ylabel="Immediate AP50:95 change (pp)", xticks=sorted({int(r["boundary"]) for r in rows}))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=3, frameon=False, columnspacing=0.9)
    save(fig, "fig03_immediate_handoff_change", rows)


def gains():
    fig, ax = axes(2.3)
    rows = [r for r in read_csv(ANALYSIS / "replacement_gains.csv") if r["scenario"] == "main" and r["comparator"] == "P1"]
    ax.axhline(0, color="#555555", linewidth=0.6)
    metric = "map50_95_pp"
    for policy in ("P2", "P3"):
        parts = [r for r in rows if r["policy"] == policy]
        x, _, color = series(ax, policy, parts, "offset", metric)
        ax.fill_between(x, numbers(parts, metric+"_lo"), numbers(parts, metric+"_hi"), color=color, alpha=0.13, linewidth=0)
    ax.set(xlabel="Tiles processed after replacement", ylabel="AP50:95 gain over P1 (pp)",
           xticks=sorted({int(r["offset"]) for r in rows}))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=False)
    save(fig, "fig04_gain_by_recovery_offset", rows)


def recovery(tolerance):
    tolerances = (tolerance, 0.05)
    fig, panels = plt.subplots(len(tolerances), 1, sharex=True, figsize=(3.5, 3.25), layout="constrained")
    raw = [r for r in read_csv(ANALYSIS / "recovery_curve.csv")
           if float(r["tolerance_pp"]) in tolerances and r["policy"] in ("P1", "P2", "P3")]
    offsets = sorted({int(r["offset"]) for r in raw})
    rows = []
    for ax, delta in zip(panels, tolerances):
        for index, policy in enumerate(("P1", "P2", "P3")):
            previous, series_rows = 0., []
            for point in [r for r in raw if r["policy"] == policy and float(r["tolerance_pp"]) == delta]:
                current = float(point["cumulative"])
                series_rows.append(dict(policy=policy, tolerance_pp=delta, offset=point["offset"],
                                        category=point["offset"], fraction=max(0., current-previous), cumulative=current))
                previous = current
            series_rows.append(dict(policy=policy, tolerance_pp=delta, offset="", category="Unrecovered",
                                    fraction=1.-previous, cumulative=""))
            rows.extend(series_rows)
            label, color, _, _ = ARMS[policy]
            ax.bar(np.arange(len(offsets)+1)+(index-1)*0.24, numbers(series_rows, "fraction", 100), 0.22,
                   color=color, label=label, zorder=3)
        ax.set(ylim=(0, 105), yticks=(0, 50, 100))
        ax.grid(axis="y", color="#d8d8d8", zorder=0)
        ax.text(0.98, 0.89, f"{delta:.2f} pp tolerance", transform=ax.transAxes, ha="right", va="top")
    fig.supylabel("Handoffs (%)", fontsize=8)
    panels[-1].set(xlabel="Tiles to first observed recovery", xticks=np.arange(len(offsets)+1),
                   xticklabels=[str(x) for x in offsets]+["Unrec."])
    panels[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False, columnspacing=0.8)
    save(fig, "fig05_recovery_and_censoring", rows)


def forest():
    fig, ax = axes(2.9)
    rows = read_csv(ANALYSIS / "event_effects.csv")
    labels = [r["event"].replace("hurricane-", "").replace("-", " ").title() for r in rows[:-1]] + [rows[-1]["event"]]
    y = np.arange(len(rows))[::-1]
    center, low, high = (numbers(rows, key) for key in ("estimate", "lo", "hi"))
    ax.grid(False)
    ax.axvline(0, color="#777777", linewidth=0.65, linestyle="--")
    ax.errorbar(center[:-1], y[:-1], xerr=[center[:-1]-low[:-1], high[:-1]-center[:-1]],
                fmt="o", markersize=3, capsize=2, linewidth=0.75, color=ARMS["P3"][1])
    # A percentile interval need not enclose its point estimate.
    ax.hlines(y[-1], low[-1], high[-1], colors="#262626", linewidth=1.0)
    ax.scatter(center[-1], y[-1], marker="D", s=16, color="#262626")
    ax.axhline(0.5, color="#cccccc", linewidth=0.5)
    ax.set(yticks=y, yticklabels=labels, xlabel="Immediate P3 minus P1 AP50:95 (pp)",
           ylim=(-0.7, max(y)+0.6))
    save(fig, "fig06_eventwise_primary_effect", rows)


def average():
    fig, ax = axes(2.45)
    rows = [dict(**r, replacements=int(r["uavs"])-1) for r in read_csv(ANALYSIS / "mission_averages.csv") if r["scenario"] == "main"]
    for policy in ARMS:
        series(ax, policy, [r for r in rows if r["policy"] == policy], "replacements", "average_map50_95", 100)
    ax.set(xlabel="Scheduled UAV replacements", ylabel="Mission-average AP50:95 (%)",
           xticks=sorted({r["replacements"] for r in rows}))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False, columnspacing=0.8)
    save(fig, "fig07_mission_average", rows)


def main():
    OUTPUT.mkdir(exist_ok=True)
    configuration()
    protocol = json.loads((HERE / "frozen/protocol.json").read_text())
    main = protocol["scenarios"]["main"]
    curve(main["interval"], max(main["configurations"]), "map50", "fig01_ap50_trajectory", "Held-out AP50 (%)")
    curve(main["interval"], max(main["configurations"]), "map50_95", "fig02_ap5095_trajectory", "Held-out AP50:95 (%)")
    shifts()
    gains()
    recovery(protocol["primary_tolerance_pp"])
    forest()
    average()


if __name__ == "__main__":
    main()
