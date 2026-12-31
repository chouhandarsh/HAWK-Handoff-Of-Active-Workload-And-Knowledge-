# Plans that were fixed before the tests

Each study wrote down its question, data, rules and success limit before the final test. This folder holds these plans, unchanged.

## Locked files

Some plans and scripts were also locked with SHA-256 hashes. The hash files are the original ones.

| Lock | Covers |
|---|---|
| [`locked_mission_tests/mission_quality/lock.json`](locked_mission_tests/mission_quality/lock.json), `lock_confirm.json` | Objects found (Table VII) |
| [`locked_mission_tests/helper_share/lock.sha256`](locked_mission_tests/helper_share/lock.sha256) | Final helper rule |
| [`locked_mission_tests/survey_baselines/lock.json`](locked_mission_tests/survey_baselines/lock.json) | Comparison with DARP and CBBA (Table VIII) |
| `design_lock.json`, `selection_lock.json` in [`cbba_comparison`](07_fleet_and_retirement/cbba_comparison) and next to the code | Certified fleets with CBBA |
| `D_lock.json` in [`margin_test`](07_fleet_and_retirement/margin_test) | Energy margin |
| `*_protocol_lock.json` in [`07_fleet_and_retirement`](07_fleet_and_retirement) | Reserves, fleet estimate, certified fleets, stress test |

Check them: `python -m pytest tests/test_locked_files.py`

## What is different in the scripts you run

The locked scripts contain fixed paths of the old project folder, so they do not run here. `experiments/` and `hawk/baselines` hold copies with new paths.
[`path_changes.patch`](locked_mission_tests/path_changes.patch) shows every changed line: only paths, no calculation.
`tests/test_seeded_missions.py` shows that the copies give the stored numbers.

## Three open points

1. **One locked note was changed.** `hawk/simulator/kaho_remaining_validation_v1/MANUSCRIPT_EQUATION_MAPPING.md` contained the name of a Windows user in a path.
   It now says `<user>`, so its hash no longer matches. It is a text note, not code. The test checks this exception.
2. `lock.json` of the survey study also covers DARP, which is not in the repository. The test checks it after you run `hawk/baselines/get_darp.py`.
3. The drone score (`hawk_score.py`) was added after the held-out gains were known. The script says so in its first lines.
