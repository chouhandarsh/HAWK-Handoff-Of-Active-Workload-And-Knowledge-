"""Every table and every main number must be equal to the paper, except the differences listed in RESULTS_MAP.md."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Tables(unittest.TestCase):
    def test_paper_values(self):
        out = subprocess.run([sys.executable, "-B", str(ROOT / "experiments/rebuild_tables.py")], capture_output=True, text=True, encoding="utf8")
        self.assertEqual(out.returncode, 0, "\n".join(x for x in out.stdout.split("\n") if "DIFFERENT" in x) + out.stderr[-1500:])
        self.assertIn(" 0 other differences", out.stdout)
        saved = (ROOT / "results/CHECK_AGAINST_PAPER.md").read_text(encoding="utf8")
        self.assertEqual(out.stdout.strip(), saved.strip(), "results/CHECK_AGAINST_PAPER.md is old; run rebuild_tables.py --save")


if __name__ == "__main__":
    unittest.main()
