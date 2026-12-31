# HAWK code

| Folder | Content |
|---|---|
| [`handoff`](handoff) | Adapters, content of a checkpoint, saving, checking and loading (YOLOv8s version) |
| [`compatibility`](compatibility) | Descriptor (mean and variance of features) and compatibility score |
| [`simulator`](simulator) | Energy, routes, battery exchange, retirement, replacement and help between UAVs |
| [`baselines`](baselines) | DARP and CBBA with the same rules as HAWK, static allocation |

The Faster R-CNN version of the handoff is part of [`experiments/02_knowledge_value/maturity.py`](../experiments/02_knowledge_value/maturity.py),
because it runs inside the code of Yoo et al. Their code and our changes are listed in [`THIRD_PARTY.md`](../THIRD_PARTY.md).
