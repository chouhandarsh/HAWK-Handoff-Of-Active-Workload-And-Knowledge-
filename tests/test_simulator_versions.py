"""Run the tests that belong to each simulator version. Every version gets its own process and folder,
because the versions use the same module names."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

SIM = Path(__file__).resolve().parents[1] / "hawk/simulator"


class Versions(unittest.TestCase):
    def run_tests(self, folder, tests="tests", path=()):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(SIM / folder / p) for p in path), PYTHONDONTWRITEBYTECODE="1")
        out = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", tests], cwd=SIM / folder, capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 0, out.stdout[-3000:] + out.stderr[-1000:])


CASES = {"mission_engine": ("kaho_mission_v1",), "active_fleet": ("kaho_active_fleet_v1",), "retirement": ("kaho_retirement_v1",), "several_helpers": ("kaho_multihelper_v1",), "game": ("kaho_game_v1",), "joint_game": ("kaho_joint_game_v1",),
         "fleet_studies": ("kaho_remaining_validation_v1", "tests", ("src",)), "auction": ("kaho_final_external_validation_v1/recovered/kaho_final_benchmark", "test_auction.py", (".",)), "cbba_comparison": ("kaho_final_external_validation_v1", "test_fleet.py", (".",)), "retirement_stress": ("kaho_retirement_validation_v2", "tests", (".",))}
for name, args in CASES.items():
    setattr(Versions, "test_" + name, lambda self, a=args: self.run_tests(*a))

if __name__ == "__main__":
    unittest.main()
