"""Download DARP by its authors (A. Kapoutsis et al., https://github.com/alice-st/DARP).

    python hawk/baselines/get_darp.py

The file is licensed CC BY-NC 4.0, so it is not part of this repository. The script takes one fixed version
and accepts it only if its SHA-256 is the one that was recorded before the tests of the paper."""
import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "bf417d6eb784600fd82af9b985ac51e84b77c10b"      # 17 March 2022
URL = f"https://raw.githubusercontent.com/alice-st/DARP/{COMMIT}/darp.py"
SHA256 = "1e15ff712f41a47656b50a7179344c3f9545ebe7a5658896dc96c8274de4830a"
TARGET = Path(__file__).resolve().parent / "external/darp.py"


def main():
    if TARGET.exists() and hashlib.sha256(TARGET.read_bytes()).hexdigest() == SHA256:
        return print("DARP is already here and correct:", TARGET)
    with urllib.request.urlopen(URL, timeout=60) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        sys.exit("The downloaded file is not the version used in the paper. Nothing was saved.")
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_bytes(data)
    print("Saved", TARGET)


if __name__ == "__main__":
    main()
