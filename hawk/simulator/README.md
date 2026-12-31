# Simulator

An event-driven simulator for a fleet of UAVs that surveys an area in grids.

**Why are the folders still called `kaho`?** KAHO is the earlier name of HAWK. Each version was finished and locked with SHA-256 hashes before its test.
The versions find each other by folder name, and the hashes cover these files. So they stay as they were, and the recorded hashes can still be checked
([`tests/test_locked_files.py`](../../tests/test_locked_files.py)).

| Folder | What it adds | Used for |
|---|---|---|
| [`kaho_mission_v1`](kaho_mission_v1) | Grids, routes, energy, battery exchange. The base of all others | Table V |
| [`kaho_active_fleet_v1`](kaho_active_fleet_v1) | How many UAVs fly at the same time | Fleet sizing |
| [`kaho_retirement_v1`](kaho_retirement_v1) | Retirement by the energy that is really needed, handoff packages, link rate | Fig. 8, Fig. 9 |
| [`kaho_multihelper_v1`](kaho_multihelper_v1) | Several UAVs in one grid | Reallocation |
| [`kaho_game_v1`](kaho_game_v1), [`kaho_joint_game_v1`](kaho_joint_game_v1) | Who helps where | Fig. 10 |
| [`kaho_remaining_validation_v1`](kaho_remaining_validation_v1) | Reserves, fleet estimate, certified fleets | Table VI, Fig. 7 |
| [`kaho_final_external_validation_v1`](kaho_final_external_validation_v1) | CBBA and greedy allocation. `fleet.py` is the entry point of experiments 09 and 10 | Fig. 7, Tables VII and VIII |
| [`kaho_retirement_validation_v2`](kaho_retirement_validation_v2) | Stress test of the retirement rule | Limitations |
| [`hawk_mission_planner_v2`](hawk_mission_planner_v2) | Energy margin | Retirement text |

Policy letters in the result files: see the table of old names in [`RESULTS_MAP.md`](../../RESULTS_MAP.md#old-names).

The notes inside the folders are the working notes of that time. "File not included" marks a link to a raw file that is too large for this repository.
