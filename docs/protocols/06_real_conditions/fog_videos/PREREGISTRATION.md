# Real fog videos (UAVDT), rules fixed before any accuracy on them was computed

Second and last real-fog test (the first is HazyDet RDDTS in fog_rddts). Both are reported whatever they show, next to the night result.
- Data: UAVDT videos with the official fog attribute, unaltered. Adapt: 1,000 evenly spaced frames of M0501, M0704, M1006 (official train). Second drone: 400 frames of M1005, M1008. Test: every 4th frame of the three official fog test videos M0701, M1004, M1009. Only three test videos, some recorded near training videos, so this is weaker evidence than many separate places.
- Control: day videos of the same dataset (1,000 frames to adapt; every 28th frame of the 12 day test videos). If day gains as much as fog, the gain comes from the new camera and place, not from fog.
- Detector: trained only on real day VisDrone photos; not retrained or tuned. Published adaptation setting. Classes: car, bus, truck.
- CONFIRMED only if the fog gain after 1,000 frames averages at least +1.0 AP over three orders, is positive in every order, and its 95% bootstrap interval over blocks of 100 neighbouring frames is above zero.
- Also reported: cross use of fog and day knowledge, handoff against starting from zero after 0, 64, 256 and 400 frames, and the paper's score.

Fixed 2026-12-27 07:50:08 UTC. frozen/protocol.json sha256 aec8e934bab77806e13034c5dce668376b02481cbcce76aed8c570350a5082c4; fog.py sha256 6e783f6c8b90943913acc20f3d65d792b35447d3d274328acec9b2feb0c9a303
