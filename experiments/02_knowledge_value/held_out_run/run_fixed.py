"""Run the unchanged maturity.py with two repairs to imagecorruptions 1.1.2, made in memory only.
1. scikit-image >= 0.21 dropped gaussian(multichannel=True); its replacement is channel_axis=-1 (same result).
2. glass_blur's per-pixel Python loop is replaced by an equivalent fast one (same random draws, same pixels).
Usage: python run_fixed.py <study folder> <maturity.py arguments>   |   python run_fixed.py --test"""
import runpy, sys, warnings
warnings.filterwarnings("ignore", message="pkg_resources")
import numpy as np
import imagecorruptions
from imagecorruptions import corruptions as C

_g = C.gaussian
def gaussian(*a, multichannel=None, **k):
    if multichannel: k["channel_axis"] = -1
    return _g(*a, **k)
C.gaussian = gaussian
slow_glass = C.glass_blur

def glass_blur(x, severity=1):
    sigma, d, rounds = [(0.7, 1, 2), (0.9, 2, 1), (1, 2, 3), (1.1, 3, 2), (1.5, 4, 2)][severity - 1]
    x = np.uint8(gaussian(np.array(x) / 255., sigma=sigma, multichannel=True) * 255)
    H, W = x.shape[:2]; flat = x.reshape(H * W, 3); src = list(range(H * W))
    hs, ws = range(H - d, d, -1), range(W - d, d, -1)
    for _ in range(rounds):
        draws = np.random.randint(-d, d, size=(len(hs) * len(ws), 2))
        jump = (draws[:, 1] * W + draws[:, 0]).tolist(); i = 0
        for h in hs:
            row = h * W
            for w in ws:
                p = row + w; src[p] = src[p + jump[i]]; i += 1   # the original's view "swap" is a one-way copy
    x = flat[np.array(src)].reshape(H, W, 3)
    return np.clip(gaussian(x / 255., sigma=sigma, multichannel=True), 0, 1) * 255

for table in vars(imagecorruptions).values():
    if isinstance(table, dict) and table.get("glass_blur") is slow_glass: table["glass_blur"] = glass_blur
C.glass_blur = glass_blur

def test():
    from PIL import Image
    rng = np.random.default_rng(0)
    for shape in ((60, 83, 3), (97, 64, 3)):
        im = Image.fromarray(rng.integers(0, 256, shape, dtype=np.uint8))
        for s in range(1, 6):
            np.random.seed(s); a = slow_glass(im, s); after = np.random.random()
            np.random.seed(s); b = glass_blur(im, s); assert np.array_equal(a, b) and np.random.random() == after, (shape, s)
        for name in ("glass_blur", "gaussian_blur"):
            for s in (1, 5): assert imagecorruptions.corrupt(np.array(im), corruption_name=name, severity=s).shape == shape
    print("corruption test passed: fast glass_blur is identical to the original")

if __name__ == "__main__":
    if sys.argv[1] == "--test": test()
    else:
        study = sys.argv[1]; sys.argv = [study + "/maturity.py"] + sys.argv[2:]; sys.path.insert(0, study)
        runpy.run_path(sys.argv[0], run_name="__main__")
