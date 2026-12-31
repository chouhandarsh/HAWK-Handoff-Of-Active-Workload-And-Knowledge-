# Phase 3 · Reserve and deferred handoff

Run these commands in the parent experiment directory. Keep the original Phase 0 source tree, default YAML, timing measurements and the new source directory. Use the pinned Python 3.11 environment in requirements.txt. A replay directory is independent from the main study.

    py -3.11 -B -m unittest discover -s tests -p test_reserve.py -v
    py -3.11 -B src/reserve.py development --workers 5 --out replay
    py -3.11 -B src/reserve.py freeze --out replay
    py -3.11 -B src/reserve.py evaluation --workers 5 --out replay
    py -3.11 -B src/reserve.py replay --out replay
    py -3.11 -B src/reserve.py report --out replay
    $env:KAHO_OUTPUT = (Resolve-Path replay).Path
    py -3.11 -B src/deferred_controls.py
    Remove-Item Env:KAHO_OUTPUT

The default output is the parent experiment. Stage inventories, seeds and integrity checks are in development and evaluation. Each jobs/<setting>/<seed>.json.zst contains the map digest and actual event records for every fleet on one seed. The adjacent metrics archive holds independently reconstructed quantities and individual request, waiting, occupancy, service and retirement times. Read either using terrain.unpack. The confirmed job writer writes and reopens its log before scoring. replay.json counts exact re-executions. The estimated counts used in verification are from development/estimates.json. No detector payload is executed here.

See raw_results.csv for per-mission counts, summary.csv for moments and uncertainty, sizing.csv for observed and confirmed counts, errors.csv for conditional calibration, monotonicity.csv for adjacent reversals, distribution.csv for count and temporal diagnostics, sensitivity.csv for G6–G8 variations, and controls for deterministic outcomes. The G8 and alternative peak predictions above 12 are supplemental measurements. They should not be interpolated into an untested sequence of reserve counts.


After the primary stages, run the independent aggregate checks and separate precision supplement from the same parent directory with KAHO_OUTPUT pointing to the replay root.

    py -3.11 -B src/reserve_checks.py
    py -3.11 -B src/precision.py

The supplemental design and independent seed range are recorded in SUPPLEMENT_PROTOCOL.md. The supplement neither replaces nor pools the original evaluation.
