"""Count the objects found in every fog photo without and with the acquired knowledge (Fig. 1, step 6, and the start page).

An object counts as found when a detection of the same class has a score of at least 0.5 and an overlap (IoU) of at least 0.5.
Usage: python photo_example.py <folder with frozen/ and raw/> [stored found_per_photo.json to compare with]
The raw detections are large files, see results/LARGE_FILES.md. Output for each photo: objects, found without, found with, boxes without, boxes with."""
import json
import sys
from pathlib import Path


def iou(p, q):
    w = max(0, min(p[0] + p[2], q[0] + q[2]) - max(p[0], q[0]))
    h = max(0, min(p[1] + p[3], q[1] + q[3]) - max(p[1], q[1]))
    return w * h / (p[2] * p[3] + q[2] * q[3] - w * h + 1e-9)


def found(boxes, objects):
    used = set()
    for x in sorted(boxes, key=lambda x: -x["score"]):
        best = max(((iou(x["bbox"], a["bbox"]), k) for k, a in enumerate(objects) if k not in used and a["category_id"] == x["category_id"]), default=(0, 0))
        if best[0] >= .5:
            used.add(best[1])
    return len(used)


def main(study, stored=None):
    read = lambda p: json.loads((Path(study) / p).read_text(encoding="utf8"))
    truth = read("frozen/annotations.json")
    classes = {c["id"] for c in truth["categories"]}
    photos = [r["id"] for r in read("frozen/images.json")["confirm_panel"]]
    objects, boxes = {i: [] for i in photos}, []
    for a in truth["annotations"]:
        if a["image_id"] in objects and not a.get("iscrowd"):
            objects[a["image_id"]].append(a)
    for n in ("0000", "1000"):                       # after 0 and after 1,000 images
        d = {i: [] for i in photos}
        for x in read(f"raw/maturity/confirm/fog_3/published/1729/{n}_target.json"):
            if x["category_id"] in classes and x["score"] >= .5:
                d[x["image_id"]].append(x)
        boxes.append(d)
    out = {str(i): [len(objects[i])] + [found(d[i], objects[i]) for d in boxes] + [len(d[i]) for d in boxes] for i in photos}
    if not stored:
        return print(json.dumps(out))
    old = json.loads(Path(stored).read_text(encoding="utf8"))
    print(len(out), "photos,", sum(out[k] == old.get(k) for k in out), "equal to the stored counts; photo 300014:", out["300014"])


if __name__ == "__main__":
    main(*sys.argv[1:])
