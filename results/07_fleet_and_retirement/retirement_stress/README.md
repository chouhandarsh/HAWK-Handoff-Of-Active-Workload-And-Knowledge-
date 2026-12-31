# Independent battery-aware retirement validation

Run from this directory in PowerShell. Python 3.11.9 with numpy 2.3.5, PyYAML 6.0.2, scipy 1.17.1, pandas 3.0.6, matplotlib 3.11.2, orjson 3.12.0 and zstandard 0.25.0 was used. Preserve all sibling archived sources and the parent results/knowledge_transfer records. Use a fresh output name.

    py -3.11 -B -m unittest discover -s tests -v
    py -3.11 -B run.py development --out replay
    py -3.11 -B run.py freeze --out replay
    py -3.11 -B run.py evaluation --workers 5 --out replay
    py -3.11 -B run.py verify --out replay
    py -3.11 -B report.py replay

The original study used the directory itself as output. Atomic jobs permit resuming an interrupted evaluation. The evaluation writes and independently reopens every compressed event log. The verify stage regenerates the first and last seed for every case and compares the complete decompressed event arrays. See analytical.json, analytical_states.csv, analytical_failures.csv, thresholds.csv, raw_results.csv, sortie_outcomes.csv, paired_comparisons.csv and verification.json. For each figure the PDF, PNG and source table share a basename. Horizontal displacement in the stress figure only separates overlapping intervals. The right-hand panel of the distance figure isolates the small preservation increment that is hard to see on the full scale.

Earlier test_01.log and test_02.log preserve local module-name collisions. test_03.log preserves an event-ordering discrepancy at depletion. The local reference runner was renamed and energy depletion logged before its failure notification. test_04.log is the corrected, pre-freeze suite. No held-out outcomes preceded the corrections.
