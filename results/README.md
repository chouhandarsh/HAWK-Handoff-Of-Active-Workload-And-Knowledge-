# Stored results

The numbers are the same as in [`experiments`](../experiments). No number in these files was changed for this repository.

- [`CHECK_AGAINST_PAPER.md`](CHECK_AGAINST_PAPER.md): every table of the paper next to the rebuilt values
- [`LARGE_FILES.md`](LARGE_FILES.md): raw files that are too big for GitHub, with size and SHA-256
- [`knowledge_transfer`](knowledge_transfer): first handoff study with three seeds. It has no number, because the locked simulator reads it at this place.

There is no folder 03 and 08. The files of 03 are in `02_knowledge_value`, the files of 08 are next to the code in [`hawk/simulator`](../hawk/simulator).

`.zst` files are compressed JSON rows, one per mission. `rebuild_tables.py` shows how to read them.
Column names and keys are the original ones. [`RESULTS_MAP.md`](../RESULTS_MAP.md#old-names) explains the old names.
