"""The plans and scripts that were fixed before the tests must still match the hashes recorded at that time."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM, PLAN = ROOT / "hawk/simulator", ROOT / "docs/protocols"
MISSION = PLAN / "locked_mission_tests"
# The only locked note that is not byte-identical: a Windows user name in one path was replaced by <user>.
MASKED = SIM / "kaho_remaining_validation_v1/MANUSCRIPT_EQUATION_MAPPING.md"
DARP = ROOT / "hawk/baselines/external/darp.py"      # not in the repository, see hawk/baselines/get_darp.py


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


class Locked(unittest.TestCase):
    def check(self, files):
        files = dict(files)
        self.assertTrue(files)
        for path, digest in files.items():
            with self.subTest(file=str(path)):
                self.assertEqual(sha(path), digest)

    def test_mission_tests(self):
        for name in ("lock.json", "lock_confirm.json"):
            self.check({MISSION / "mission_quality" / f: h for f, h in read(MISSION / "mission_quality" / name)["sha256"].items()})

    def test_helper_rule(self):
        lines = (MISSION / "helper_share/lock.sha256").read_text().split("\n")
        self.check({MISSION / "helper_share" / f.lstrip("*"): h for h, f in (x.split(maxsplit=1) for x in lines if x.strip())})

    def test_survey_methods(self):
        lock = read(MISSION / "survey_baselines/lock.json")
        darp = lock.pop("../darp_code/darp.py")
        self.check({MISSION / "survey_baselines" / f: h for f, h in lock.items()})
        self.assertEqual(darp, "1e15ff712f41a47656b50a7179344c3f9545ebe7a5658896dc96c8274de4830a")
        if DARP.exists():
            self.assertEqual(sha(DARP), darp)

    def test_locked_data_used_by_the_scripts(self):
        for a, b in (("mission_quality/quality.json", "results/09_objects_found/quality.json"), ("mission_quality/score.json", "results/09_objects_found/score.json"),
                     ("survey_baselines/tuned.json", "results/10_survey_methods/tuned.json"), ("survey_baselines/layouts.json", "results/10_survey_methods/layouts.json")):
            self.assertEqual(sha(MISSION / a), sha(ROOT / b))

    def test_fleet_studies(self):
        for phase in ("phase3_reserve", "phase4_active", "phase7_fleet_reduction"):
            here = SIM / "kaho_remaining_validation_v1"
            p = read(here / phase / "protocol_lock.json")
            p = p.get("parameters", p)
            files = {}
            for name, h in p["input_sha256"].items():
                name = name.replace("\\", "/").replace("mission-planner/experiments/", "hawk/simulator/")
                if ROOT / name != MASKED:
                    files[ROOT / name] = h
            files.update({SIM / "kaho_mission_v1/src" / f: h for f, h in p["phase0"].items()})
            files.update({here / phase / f.replace("\\", "/"): h for f, h in p["pilot_sha256"].items() if (here / phase / f.replace("\\", "/")).exists()})
            self.check(files)

    def test_masked_note(self):
        self.assertEqual(MASKED.read_text(encoding="utf8").count("<user>"), 1)

    def test_comparison_with_cbba(self):
        here = SIM / "kaho_final_external_validation_v1"
        self.check({SIM / f.replace("\\", "/").split("experiments/")[1]: h for f, h in read(here / "design_lock.json").items()})
        lock = read(here / "selection_lock.json")
        self.check({here / "design_lock.json": lock["design"], here / "selection.json": lock["sha256"]})

    def test_margin(self):
        here = SIM / "hawk_mission_planner_v2"
        self.assertEqual({sha(here / f) for f in ("committed.py", "protection.py", "retire.py")}, set(read(here / "D_lock.json")["code"]))

    def test_retirement(self):
        here, p0 = SIM / "kaho_retirement_v1", SIM / "kaho_mission_v1"
        p = read(here / "results/protocol_lock.json")
        self.check({**{here / "src" / f: h for f, h in p["code_sha256"].items()}, **{p0 / "src" / f: h for f, h in p["phase0_engine_sha256"].items()}, here / "configs/protocol.yaml": p["protocol_sha256"], p0 / "configs/default.yaml": p["phase0_config_sha256"],
                    ROOT / "results/knowledge_transfer/timing.csv": p["payload_evidence"]["timing_sha256"], ROOT / "results/knowledge_transfer/summary.json": p["payload_evidence"]["summary_sha256"]})

    def test_reallocation(self):
        game, joint = SIM / "kaho_game_v1", SIM / "kaho_joint_game_v1"
        p, q = read(game / "results/protocol_lock.json"), read(joint / "results/protocol_lock.json")
        self.check({**{SIM / "kaho_multihelper_v1" / f: h for f, h in p["phase2a_source_sha256"].items()}, **{game / f: h for f, h in p["source_sha256"].items()}, game / "configs/protocol.yaml": p["protocol_sha256"]})
        self.check({**{game / f: h for f, h in q["phase2b_source_sha256"].items()}, **{joint / "src" / f: h for f, h in q["sources"].items()}, joint / "configs/protocol.yaml": q["protocol_sha256"]})

    def test_copies_in_docs(self):
        P7 = PLAN / "07_fleet_and_retirement"
        for a, b in ((P7 / "cbba_comparison/design_lock.json", "kaho_final_external_validation_v1/design_lock.json"), (P7 / "cbba_comparison/FROZEN_PROTOCOL.md", "kaho_final_external_validation_v1/FROZEN_PROTOCOL.md"),
                     (P7 / "margin_test/D_lock.json", "hawk_mission_planner_v2/D_lock.json"), (P7 / "retirement_stress/lock.json", "kaho_retirement_validation_v2/configs/lock.json"),
                     (P7 / "fleet_certification_protocol_lock.json", "kaho_remaining_validation_v1/phase7_fleet_reduction/protocol_lock.json")):
            self.assertEqual(sha(a), sha(SIM / b))


if __name__ == "__main__":
    unittest.main()
