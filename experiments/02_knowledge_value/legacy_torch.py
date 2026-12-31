"""Allow only the NumPy tensor containers used by the recovered CTAOD checkpoints."""
import runpy
from pathlib import Path
import sys


def allow_numpy_checkpoint_types():
    import numpy as np
    import torch
    from numpy.core.multiarray import _reconstruct, scalar
    dtypes = (np.float32, np.float64, np.float16, np.int8, np.int16, np.int32,
              np.int64, np.uint8, np.uint16, np.uint32, np.uint64, np.bool_)
    torch.serialization.add_safe_globals([
        (_reconstruct, "numpy.core.multiarray._reconstruct"), (scalar, "numpy.core.multiarray.scalar"),
        np.ndarray, np.dtype, *(type(np.dtype(dtype)) for dtype in dtypes),
    ])


if __name__ == "__main__":
    program = Path(sys.argv[1]).resolve()
    sys.argv = sys.argv[1:]
    sys.path[:0] = [str(program.parent), str(program.parent.parent)]
    allow_numpy_checkpoint_types()
    runpy.run_path(str(program), run_name="__main__")
