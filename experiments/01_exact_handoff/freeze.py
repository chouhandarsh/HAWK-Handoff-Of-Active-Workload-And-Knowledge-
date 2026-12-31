"""Choose matched streams and held-out panels from the existing xBD inventory."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np

from common import HERE, ROOT, read_csv, sha_file, write_csv, write_json
from kaho_similarity import check_partition, components


SEEDS = (1729, 2718, 31415)
PANEL_GROUPS = 8
PINS = (
    "audit/xbd/parents.csv", "results/h1_audit/pixels.csv", "results/h1_audit/acquisitions.csv",
    "results/h1/locked_parents.csv", "results/transfer/splits/parents.csv",
    "configs/03_similarity.yaml", "configs/04_transfer.yaml", "configs/05_source.yaml",
    "configs/06_tta.yaml", "scripts/03_similarity.py", "scripts/04_transfer_splits.py",
    "scripts/kaho_similarity.py", "scripts/kaho_source.py", "scripts/kaho_tta.py",
    "scripts/07_transfer.py", "scripts/07_bootstrap.py", "checkpoints/source_building.pt",
    "checkpoints/tta/source_stats.pt",
)


def rank(name):
    return hashlib.sha256(f"HAWK-v1-20261223/{name}".encode()).hexdigest()


def milestones(tiles):
    return sorted({value for value in (4, 8, 12, 20, 40, tiles) if value <= tiles})


def label_path(image):
    image = Path(image)
    return image.parent.parent / "labels" / f"{image.stem}.json"


def inputs():
    pixels = {r["parent_id"]: r for r in read_csv("results/h1_audit/pixels.csv")}
    legacy = {r["parent_id"]: (r["role"], "") for r in read_csv("results/transfer/splits/parents.csv")}
    for row in read_csv("results/h1/locked_parents.csv"):
        parent = row["parent_id"]
        role = row["split"]
        if row["target"] == "validation" and role in {"TEST", "VAL"}:
            role = "TEST" if role == "VAL" else "VAL"
        if parent in legacy:
            raise ValueError(f"Conflicting historical assignments: {parent}")
        legacy[parent] = (role, row["domain"])
    rows = read_csv("audit/xbd/parents.csv")
    if len(rows) != len(pixels) or {r["parent_id"] for r in rows} != pixels.keys():
        raise ValueError("Incomplete xBD pixel inventory")
    for row in rows:
        parent = row["parent_id"]
        for edge in ("west", "south", "east", "north"):
            row[edge] = float(row[edge])
        row["tiles"] = [pixels[parent][f"tile{i}"] for i in range(4)]
        row["legacy"], domain = legacy.get(parent, ("UNASSIGNED", ""))
        row["grid"] = domain or row["event"]
        row["role"] = "unused"
    return rows


def select(rows):
    grids = defaultdict(list)
    for group, members in enumerate(components(rows)[0]):
        for row in members:
            row["group"] = min(r["parent_id"] for r in members)
        keys = {(r["event"], r["post_catalog"], r["grid"]) for r in members}
        if len(keys) == 1:
            grids[next(iter(keys))].append(members)
        else:
            raise ValueError(f"Cross-grid component {group}: {keys}")
    audit, candidates = [], defaultdict(list)
    for (event, catalog, grid), groups in sorted(grids.items()):
        # Prefer the existing held-out role. Among its groups, prefer those that
        # do not consume a complete adaptation singleton, then use a fixed hash.
        panel_groups = [g for g in groups if {r["legacy"] for r in g} == {"TEST"}]
        panel_groups.sort(key=lambda g: (len(g) == 1 and "blank" not in g[0]["tiles"], rank(g[0]["group"])))
        panel = [r for group in panel_groups[:PANEL_GROUPS] for r in group]
        panel_ids = {r["group"] for r in panel}
        pool = [g[0] for g in groups if len(g) == 1 and g[0]["group"] not in panel_ids and "blank" not in g[0]["tiles"]]
        priority = {"ADAPT": 0, "DESC_B": 1, "UNASSIGNED": 2, "STREAM": 3, "VAL": 4, "TEST": 5}
        pool = [r for r in pool if r["legacy"] in priority]
        pool.sort(key=lambda r: (priority[r["legacy"]], rank(r["parent_id"])))
        report = dict(event=event, catalog=catalog, grid=grid, parents=sum(map(len, groups)),
                      groups=len(groups), historical_panel_groups=len(panel_groups),
                      panel_parents=len(panel), available_adapt_parents=len(pool), status="eligible")
        if event == "socal-fire":
            report["status"] = "source"
        elif len(panel_groups) < PANEL_GROUPS:
            report["status"] = "fewer than 8 historical held-out groups"
        elif len(pool) < 10:
            report["status"] = "fewer than 10 disjoint complete adaptation parents"
        else:
            candidates[event].append((report, panel, pool))
        audit.append(report)

    chosen = []
    for options in candidates.values():
        options.sort(key=lambda item: (-len(item[2]), item[0]["catalog"], item[0]["grid"]))
        chosen.append(options[0])
        options[0][0]["status"] = "selected"
        for report, _, _ in options[1:]:
            report["status"] = "another grid from same event has more eligible parents"
    return audit, chosen


def main():
    frozen = HERE / "frozen"
    frozen.mkdir(exist_ok=True)
    if (frozen / "protocol.json").exists():
        raise FileExistsError("Study is already frozen")
    rows = inputs()
    audit, selected = select(rows)
    capacity = min(len(pool) for _, _, pool in selected)
    main_tiles = min(40, 4 * (capacity // 5))
    short = max(8, 4 * (main_tiles // 8))
    longer = min(4 * (capacity // 3), 4 * ((main_tiles * 3 + 7) // 8))
    if not short < main_tiles < longer:
        raise ValueError(f"No common short/main/long intervals: {short}/{main_tiles}/{longer}")
    scenarios = dict(main=dict(interval=main_tiles, configurations=[1, 2, 3, 5]),
                     short=dict(interval=short, configurations=[3]),
                     long=dict(interval=longer, configurations=[3]))
    for setting in scenarios.values():
        setting["milestones"] = milestones(setting["interval"])
    count = max(max(s["configurations"]) * s["interval"] // 4 for s in scenarios.values())
    records, orders = [], []
    for _, panel, pool in selected:
        pool = pool[:count]
        for role, parents in (("panel", panel), ("adapt", pool)):
            for row in parents:
                row["role"] = role
                image = row["post_image"]
                records.append(dict(parent=row["parent_id"], event=row["event"], grid=row["grid"],
                                    catalog=row["post_catalog"], group=row["group"], role=role,
                                    legacy_role=row["legacy"], image=image, rgb=row["post_rgb_sha256"],
                                    tiles=row["tiles"]))
        for seed in SEEDS:
            order = np.random.default_rng(seed).permutation(len(pool))
            for index, i in enumerate(order, 1):
                orders.append(dict(event=pool[i]["event"], seed=seed, step=index, parent=pool[i]["parent_id"]))

    exposed = [r for r in rows if r["role"] != "unused" or r["legacy"] in ("TRAIN", "SOURCE_VAL")]
    for row in exposed:
        if row["role"] == "unused":
            row["role"] = "source"
    check_partition(exposed)
    seen = {}
    for row in exposed:
        for digest in row["tiles"]:
            if digest != "blank" and seen.setdefault(digest, row["role"]) != row["role"]:
                raise ValueError(f"Identical tile across roles: {row['parent_id']}")
    if len({tile for row in records if row["role"] == "adapt" for tile in row["tiles"]}) != 4 * sum(r["role"] == "adapt" for r in records):
        raise ValueError("Repeated adaptation tile")
    labels = {r["parent"]: sha_file(label_path(r["image"])) for r in records}
    write_json(frozen / "images.json", records)
    write_csv(frozen / "orders.csv", orders)
    write_csv(frozen / "eligibility.csv", audit)
    write_json(frozen / "label_hashes.json", labels)
    artifacts = [frozen / name for name in ("images.json", "orders.csv", "eligibility.csv", "label_hashes.json")]
    pins = {path: sha_file(path) for path in PINS}
    pins.update({path.relative_to(ROOT).as_posix(): sha_file(path) for path in artifacts})
    visdrone = json.loads(Path("configs/03_similarity.yaml").read_text())
    if sha_file(Path(visdrone["checkpoint"]).expanduser()) != visdrone["sha256"]:
        raise ValueError("VisDrone source changed")
    write_json(frozen / "protocol.json", dict(events=[report["event"] for report, _, _ in selected],
               policies=["P0", "P1", "P2", "P3", "P4"], seeds=SEEDS, scenarios=scenarios,
               panel_groups=PANEL_GROUPS, recovery_tolerance_pp=[0.05, 0.10, 0.25],
               primary_tolerance_pp=0.10, neutral_tolerance_pp=0.10,
               bootstrap_seed=12017, bootstrap_reps=10000, pins=pins,
               previous_replay_required=True, confirmatory_unit="event"))
    print(f"Frozen {len(selected)} events, intervals in tiles: {short}/{main_tiles}/{longer}")


if __name__ == "__main__":
    main()
