"""Convert frozen xBD annotations with the repository's Stage 4 procedure."""
from collections import Counter
import importlib
import json
from pathlib import Path

from common import HERE, sha_file, write_json
from freeze import label_path


def main():
    convert = importlib.import_module("04_transfer_splits").convert
    frozen = HERE / "frozen"
    rows = json.loads((frozen / "images.json").read_text())
    hashes = json.loads((frozen / "label_hashes.json").read_text())
    truth = {}
    for row in rows:
        path = label_path(row["image"])
        if sha_file(path) != hashes[row["parent"]]:
            raise ValueError(f"Frozen annotation changed: {path}")
        document = json.loads(path.read_bytes())
        if document["metadata"]["img_name"] != Path(row["image"]).name:
            raise ValueError(f"Wrong xBD annotation association: {path}")
        labels = convert(document["features"]["xy"], Counter())
        if any(boxes for boxes, signature in zip(labels, row["tiles"]) if signature == "blank"):
            raise ValueError(f"Annotated blank: {path}")
        truth[row["parent"]] = [boxes for boxes, signature in zip(labels, row["tiles"]) if signature != "blank"]
    out = HERE / "offline_truth.json"
    value = dict(labels=truth, label_hashes=sha_file(frozen / "label_hashes.json"), image_manifest=sha_file(frozen / "images.json"))
    if out.exists() and json.loads(out.read_text()) != value:
        raise ValueError("Reconstructed offline labels differ from the existing preparation")
    write_json(out, value)
    print(f"Prepared and checked offline annotations for {len(truth)} parents", flush=True)


if __name__ == "__main__":
    main()
