"""Apply the frozen imagecorruptions version with original-identity randomness."""
from importlib.metadata import version
from functools import cache

import numpy as np


@cache
def require_version(expected):
    if version("imagecorruptions") != expected:
        raise ValueError(f"Image corruption implementation differs from the frozen version {expected}")


def transform_rgb(rgb, corruption, severity, identity, protocol):
    from imagecorruptions import corrupt

    require_version(protocol["clean_coco"]["imagecorruptions_version"])
    state = np.random.get_state()
    np.random.seed(np.random.SeedSequence([protocol["identity_seed"], identity]).generate_state(1)[0])
    try:
        height, width = rgb.shape[:2]
        if height < 32 or width < 32:
            padding = ((0, max(0, 32-height)), (0, max(0, 32-width)), (0, 0))
            rgb = np.pad(rgb, padding, mode="edge")
        return corrupt(rgb, corruption_name=corruption, severity=severity)[:height, :width]
    finally:
        np.random.set_state(state)
