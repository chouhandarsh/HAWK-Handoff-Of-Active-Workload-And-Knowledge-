# Survey methods in the comparison

`base.py` runs all methods in the HAWK simulator with the same maps, batteries, exchange bays, deadline and photos.

| Method | Source |
|---|---|
| DARP with spanning tree coverage (Kapoutsis et al., 2017) | Areas: the authors' own `darp.py`, unchanged. Routes: our implementation |
| CBBA (Choi et al., 2009) | Our implementation: UAVs bid for survey strips |
| Static | Every UAV stays in its grid |
| DARP + handoff | DARP plus the knowledge handoff of HAWK |

DARP is licensed CC BY-NC 4.0, so it is not part of this repository. Get it with:

```bash
python hawk/baselines/get_darp.py
```

The script downloads one fixed version and accepts it only if the SHA-256 is right.
