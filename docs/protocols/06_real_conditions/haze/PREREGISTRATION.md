# Real fog, rules fixed before any accuracy on real fog was computed

Why: added weather gave gains, real night did not (-0.29). This is the first of two real-fog tests; the second is UAVDT fog videos. Both are reported whatever they show, next to the night result. No further datasets will be searched for a better answer.
- Data: 600 real hazy photos of HazyDet (RDDTS), official split: 400 to adapt without labels, 200 to test. Unaltered. The set also has dust, light haze and a few photos taken from low height; nothing was removed.
- Detector: the one trained only on real day VisDrone photos for the night test; not retrained or tuned. Published adaptation setting. Classes: car, bus, truck.
- CONFIRMED only if the gain after 400 photos averages at least +1.0 AP over three orders, is positive in every order, and its 95% bootstrap interval over test photos is above zero.
- The detector also meets a new dataset here, so a gain shows adaptation to a real foggy deployment, not to fog alone.
- Also reported: gain after 128 and 256 photos, day and night knowledge used in fog, fog knowledge used on day photos, and whether the paper's score picks fog among fog, day and night knowledge. A replacement that receives the knowledge starts at the adapted accuracy; one without starts at the source accuracy, so the gain is also the handoff benefit on arrival.

Fixed 2026-12-27 07:29:07 UTC. frozen/protocol.json sha256 f01f5c53b8c025bdb12aef2c7ebc93d23deca73ad4b14b5fcfc5726d5ea2900f; fog.py sha256 42830884371f71fec53859289be5175e3ff9cb12dff441570a6daeccefbe2e4b
