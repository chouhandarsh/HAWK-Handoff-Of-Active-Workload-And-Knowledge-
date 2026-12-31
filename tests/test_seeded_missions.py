"""Simulate a few of the stored maps again and compare every stored value. Each part runs in its own process,
because several simulator versions use the same module names (for example mission.py)."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = 4 if (ROOT / "hawk/baselines/external/darp.py").exists() else 3      # DARP needs one download: hawk/baselines/get_darp.py
HEAD = f"""
import sys, json, math
sys.path[:0] = [{str(ROOT / 'hawk/baselines')!r}, {str(ROOT / 'experiments/10_survey_methods')!r}, {str(ROOT / 'experiments/09_objects_found')!r}]
from pathlib import Path
ROOT = Path({str(ROOT)!r})
def same(a, b, path=""):
    if isinstance(a, dict): assert a.keys() == b.keys(), path; [same(a[k], b[k], path + "/" + str(k)) for k in a]
    elif isinstance(a, (list, tuple)): assert len(a) == len(b), path; [same(x, y, path) for x, y in zip(a, b)]
    elif isinstance(a, float) or isinstance(b, float): assert a is not None and b is not None and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9), (path, a, b)
    else: assert a == b, (path, a, b)
"""
MISSION = """
import confirm as C
M = C.M; assert Path(M.F.__file__).is_relative_to(ROOT), M.F.__file__
stored = {(r["setting"], r["seed"], r["case"], r["fleet"], r["arm"]): r for r in M.F.unpack(ROOT / "results/09_objects_found/confirm_final.zst")}
n = 0
for r in M.job((SEED, SETTING, .5, FLEETS, (("weather", 4),))):
    same(json.loads(json.dumps(r, default=float)), stored[r["setting"], r["seed"], r["case"], r["fleet"], r["arm"]]); n += 1
print("equal", n)
"""
SURVEY = """
import base as B, final as X
M, F = B.M, B.F; assert Path(F.__file__).is_relative_to(ROOT), F.__file__
rows = F.unpack(ROOT / "results/10_survey_methods/rows_final.zst"); st, sd, n = SETTING, SEED, FLEET
stored = {r["arm"]: r for r in rows if (r["setting"], r["seed"], r["fleet"]) == (st, sd, n)}
w = F.Map(st, sd); c = M.conditions(w, sd, "weather"); T = json.load(open(B.H / "tuned.json")); L = json.load(open(B.LAY)); done = 0
def check(arm, log, m, r):
    global done
    got = dict(setting=st, seed=sd, fleet=n, arm=arm, **{k: r[k] for k in ("found", "area", "fa", "t30")}, **B.coverage(log, m))
    same(json.loads(json.dumps(got, default=float)), stored[arm]); done += 1
x, link = M.simulate(w, "field_light", n, .5); check("HAWK", x.log, w, M.score(x.log, w, c, "hawk", 4, link, sd))
x, link = M.simulate(w, "static", n, .5); check("Static", x.log, w, B.score(x.log, w, c, "memory", 4))
_, a, v = T[f"CBBA|{st}|{n}"]; x, _, d = B.cbba(w, a, n, v); check("CBBA", x.log, d, B.score(x.log, d, c, "memory", 4))
if not (B.HERE / "external/darp.py").exists(): print("equal", done); sys.exit()
_, a, v = T[f"DARP|{st}|{n}"]
x, _, d = B.darp(w, a, n, L[f"{a}|{v}"]); check("DARP", x.log, d, B.score(x.log, d, c, "memory", 4))
print("equal", done)
"""


def run(code, **names):
    out = subprocess.run([sys.executable, "-B", "-c", HEAD + "\n".join(f"{k} = {v!r}" for k, v in names.items()) + code], capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0, out.stderr[-2000:]
    return int(out.stdout.split()[-1])


class SeededMissions(unittest.TestCase):
    def test_objects_found_60_min(self):
        self.assertEqual(run(MISSION, SEED=40200000, SETTING="short", FLEETS=(6, 12)), 14)

    def test_objects_found_90_min(self):
        self.assertEqual(run(MISSION, SEED=40200017, SETTING="default", FLEETS=(9,)), 7)

    def test_survey_methods_60_min(self):
        self.assertEqual(run(SURVEY, SEED=40300000, SETTING="short", FLEET=8), METHODS)

    def test_survey_methods_90_min(self):
        self.assertEqual(run(SURVEY, SEED=40300123, SETTING="default", FLEET=12), METHODS)


if __name__ == "__main__":
    unittest.main()
