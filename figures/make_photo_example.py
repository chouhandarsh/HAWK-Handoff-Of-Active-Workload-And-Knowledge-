"""Draw the before/after picture: one drone photo with synthetic fog and the boxes the detector really gave.

    python figures/make_photo_example.py path/to/fog_photo.jpg

The photo is image 300014 of the frozen VisDrone test list, with fog of severity 3 (made by
experiments/05_drone_images). The boxes are stored in results/05_drone_images/main/photo_example."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/05_drone_images/main/photo_example"
IMAGE = "300014"


def main():
    photo = Image.open(sys.argv[1]).convert("RGB")
    assert photo.size == (1360, 765)
    boxes = json.loads((DATA / "boxes.json").read_text())[IMAGE]
    objects, before, after, n0, n1 = json.loads((DATA / "found_per_photo.json").read_text())[IMAGE]
    assert (len(boxes["before"]), len(boxes["after"])) == (n0, n1)
    for part, colour in (("before", "#f47230"), ("after", "#338ced")):
        im = photo.resize((2720, 1530), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for b in boxes[part]:
            x, y, w, h = (2 * v for v in b["b"])
            d.rectangle([x - 6, y - 6, x + w + 6, y + h + 6], outline="#ffffff", width=3)
            d.rectangle([x - 4, y - 4, x + w + 4, y + h + 4], outline=colour, width=8)
        im.resize((1224, 688), Image.LANCZOS).save(ROOT / f"docs/images/fog-{part}.jpg", quality=88, optimize=True)
    print(f"{objects} labelled objects, {before} found without and {after} with knowledge; {n0} and {n1} boxes with a score of at least 0.5")


if __name__ == "__main__":
    main()
