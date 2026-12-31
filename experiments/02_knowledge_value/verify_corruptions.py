"""Verify image identity, dimensions and deterministic corruption on a small input panel."""
import hashlib
import io
import json
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps

from controlled_corruption import transform_rgb
from legacy_rescore import DATA, HERE, write_json


def main():
    frozen = HERE/"frozen"
    protocol = json.loads((frozen/"protocol.json").read_text())
    positions = json.loads((frozen/"images.json").read_text())["dev_adapt"][:3]
    verified = []
    with ZipFile(DATA / "val2017.zip") as archive:
        for item in positions:
            with Image.open(io.BytesIO(archive.read("val2017/"+item["file_name"]))) as image:
                rgb = np.array(ImageOps.exif_transpose(image).convert("RGB"))
            if rgb.shape[:2] != (item["height"], item["width"]):
                raise ValueError("Unexpected original dimensions")
            for condition in protocol["environment_conditions"]:
                if condition["corruption"] is None:
                    continue
                args = (rgb, condition["corruption"], condition["severity"], item["id"], protocol)
                first, second = transform_rgb(*args), transform_rgb(*args)
                if first.shape != rgb.shape or first.dtype != np.uint8 or not np.array_equal(first, second):
                    raise ValueError(f"Invalid controlled corruption for {item['id']} and {condition['name']}")
                verified.append(dict(condition=condition["name"], image_id=item["id"], shape=list(first.shape),
                                     sha256=hashlib.sha256(first.tobytes()).hexdigest()))
    write_json(frozen/"corruption_preflight.json", dict(passed=True, images=verified))
    print(f"Verified {len(verified)} deterministic image-condition pairs", flush=True)


if __name__ == "__main__":
    main()
