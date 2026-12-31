"""Links between files work, no file is too big, and no private path, address or key is left."""
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LOCKED = "docs/protocols/locked_mission_tests/mission_quality/mission.py", "hawk/simulator/kaho_final_external_validation_v1/design_lock.json", "docs/protocols/07_fleet_and_retirement/cbba_comparison/design_lock.json"      # fixed before the tests, so their paths stay
TEXT = {".py", ".md", ".json", ".csv", ".yaml", ".yml", ".txt", ".cff", ".sh", ".patch", ".html", ".toml", ".cfg", ".sha256", ""}
PRIVATE = {"Windows user folder": r"[A-Za-z]:[\\/]+Users[\\/]+(?!<user>)\w", "home folder": r"/home/(?!<user>)\w+/", "fixed drive path": r"(?<![\w%])[C-H]:[\\/]{1,2}(?:IITP|Pytorch|knowledge)", "email": r"[\w.+-]+@(?:gmail|outlook|yahoo|hotmail|iitp)\.", "key": r"(?:ghp_|github_pat_|hf_|sk-)[A-Za-z0-9]{20}|-----BEGIN [A-Z ]*PRIVATE KEY"}


def files():
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf8").split("\0")
        return [ROOT / f for f in out if f and (ROOT / f).exists()]
    except (OSError, subprocess.CalledProcessError):      # downloaded as a zip file
        return [f for f in ROOT.rglob("*") if f.is_file() and not {".git", "__pycache__", ".venv"} & set(f.parts)]


class Repository(unittest.TestCase):
    def test_sizes(self):
        sizes = {f: f.stat().st_size for f in files()}
        self.assertLess(max(sizes.values()), 50e6)
        self.assertLess(sum(sizes.values()), 150e6)

    def test_links(self):
        broken = []
        for f in files():
            if f.suffix != ".md":
                continue
            text = re.sub(r"```.*?```|`[^`\n]*`", "", f.read_text(encoding="utf8"), flags=re.S)
            for link in re.findall(r"\]\(<?([^)>\s]+)>?(?:\s+\"[^\"]*\")?\)", text) + re.findall(r"(?:src|srcset|href)=\"([^\"]+)\"", text):
                if not re.match(r"[a-z]+:|#", link) and not (f.parent / unquote(link.split("#")[0])).exists():
                    broken.append(f"{f.relative_to(ROOT).as_posix()} -> {link}")
        self.assertEqual(broken, [])

    def test_private_data(self):
        found = []
        for f in files():
            name = f.relative_to(ROOT).as_posix()
            if f.suffix not in TEXT or name in LOCKED or name == "tests/test_repository.py" or name.endswith("path_changes.patch"):
                continue
            text = f.read_text(encoding="utf8", errors="replace")
            found += [f"{name}: {kind}" for kind, pattern in PRIVATE.items() if re.search(pattern, text)]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
