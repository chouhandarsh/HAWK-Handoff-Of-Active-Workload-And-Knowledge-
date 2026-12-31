"""Held-out gains of the confirm runs (3 orders)."""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path
root = Path(sys.argv[1]).resolve(); study = root; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from score import coco_score
ann = json.loads((root/"ContinualTTA_ObjectDetection/datasets/coco/annotations/instances_val2017.json").read_text()); R = defaultdict(list)
for f in sorted((study/"raw/maturity/confirm").glob("*/screen/*/complete.json")):
    run = json.loads(f.read_text()); d = f.parent; ap = lambda n: coco_score(ann, run["panel"], d/n)["AP"]
    a = ap("0000_target.json"); R[run["condition"]].append(dict(order=int(d.name), source=a, G512=ap("0512_target.json")-a, G1000=ap("1000_target.json")-a, clean=ap("1000_clean.json")-ap("0000_clean.json")))
print("Held-out images, confirmation panel\ncondition               source   G(512)  G(1000)  clean   orders G(1000)")
for c, v in R.items():
    m = lambda k: st.mean(x[k] for x in v); print(f"{c:22s} {m('source'):7.2f} {m('G512'):+8.2f} {m('G1000'):+8.2f} {m('clean'):+6.2f}   " + " ".join(f"{x['order']}:{x['G1000']:+.2f}" for x in v))
(root/"results/predictor_test/heldout.json").write_text(json.dumps(R, indent=1))
