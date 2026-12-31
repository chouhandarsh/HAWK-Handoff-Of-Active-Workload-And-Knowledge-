"""Paths and artifact I/O for the isolated detector study."""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys


CODE = Path(__file__).resolve().parent
REPO = CODE.parents[1]
HERE = REPO / "results/01_exact_handoff"   # frozen inputs, raw records and results
ROOT = CODE / "xbd_study"                  # working folder of the xBD detector study
os.chdir(ROOT)
sys.path[:0] = [str(ROOT / "scripts"), str(REPO)]
os.environ["MPLCONFIGDIR"] = str(HERE / ".mpl")


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def sha_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if sys.version_info >= (3, 11) else sha_stream(stream)


def sha_stream(stream):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def load_detector_environment():
    settings = json.loads(Path("configs/03_similarity.yaml").read_text())
    sys.path.append(str(Path(settings["extra_library_dir"]).expanduser()))
    os.environ["YOLO_CONFIG_DIR"] = str(HERE / ".yolo")
    os.environ["YOLO_OFFLINE"] = "true"
    import ultralytics
    return ultralytics.__version__
