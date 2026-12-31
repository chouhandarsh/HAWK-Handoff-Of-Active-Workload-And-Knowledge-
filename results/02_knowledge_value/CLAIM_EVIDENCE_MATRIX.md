# Claim and evidence matrix

| Claim | Evidence | Scope |
| --- | --- | --- |
| The earlier fog result gained about 0.8 AP50:95 points. | Independent COCOeval reproduced 38.2284 to 39.0233, a 0.7949-point or 2.079% relative gain. Rescore (file not included) | One 5,000-image prequential fog stream. |
| The legacy adapter payload reconstructs the archived donor tensors. | All 64 payload tensors match the saved donor. All 295 shared base tensors match the source. Audit (file not included) | Exact saved inference parameters. Optimizer and moving alignment state are excluded. |
| Continual adaptation may have persistent value on fixed target-domain imagery. | Prespecified fixed-panel gain by image count and separate adaptation pool. [Protocol](../../docs/protocols/02_knowledge_value/PROTOCOL.md) · [Results](RESULTS.md) | Claim depends on the measured paired gain and its uncertainty. |
| Recovery and transfer overhead can be measured separately. | Matched five-arm recovery and strict prediction comparisons are implemented under the frozen protocol. [Reproduce](../../REPRODUCE.md) | Evidence depends on completed recovery trajectories and scope of the selected condition. |
| COCO establishes controlled detector performance under appearance shifts. | Paired fixed-panel conditions and severity settings. [Protocol](../../docs/protocols/02_knowledge_value/PROTOCOL.md) | Operational UAV performance requires an aerial dataset and independent validation. |
