"""Assemble held-out donor adapters (after 1,000 confirmation images) into one verified folder for cross_env_v2.py.
Usage: python collect_donors.py <study dir> <laptop donors dir> <output dir> cond[:variant] ...
"""
import hashlib, json, shutil, sys
from pathlib import Path

FILES = ["1000_adapter.pth", "1000_target.json", "1000_clean.json", "1000_measurement.json", "complete.json"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


study, laptop, out = (Path(a) for a in sys.argv[1:4])
manifest = {}
for item in sys.argv[4:]:
    cond, _, variant = item.partition(":")
    for seed in (1729, 2718, 31415):
        src = laptop / cond / str(seed) if variant == "laptop" else study / f"raw/maturity/confirm/{cond}/{variant or 'screen'}/{seed}"
        if not (src / "complete.json").exists():
            raise SystemExit(f"missing finished donor run: {src}")
        m = json.loads((src / "1000_measurement.json").read_text())
        if sha(src / "1000_adapter.pth") != m["payload_sha256"]:
            raise SystemExit(f"adapter differs from its ledger: {src}")
        for n in FILES:
            d = out / cond / str(seed) / n
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / n, d)
            manifest[f"{cond}/{seed}/{n}"] = sha(d)
(out / "manifest.json").write_text(json.dumps(dict(sources=sys.argv[1:], files=manifest), indent=1) + "\n")
print(len(manifest), "donor files collected in", out)
