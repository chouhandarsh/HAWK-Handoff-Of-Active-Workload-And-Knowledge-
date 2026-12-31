# Real night test: rules fixed before the day detector was trained

Question: does the same method help on REAL night photos, with no synthetic change to any image?

- Detector: COCO weights, trained 12 epochs on real daytime VisDrone training photos only (dusk and unclear photos left out). Adaptation setting: the published one, unchanged. Nothing is tuned here, so there is no development stage.
- Knowledge: 1,000 unlabeled night photos (training set) or 800 unlabeled day photos (challenge set). Test: all night photos and all clearly daytime photos of the labelled test-dev set. Replacement: 400 other night photos (challenge set). Three orders: 1729, 2718, 31415.
- Day and night were labelled by looking at contact sheets, before any accuracy was computed.
- CONFIRMED only if the night gain after 1,000 photos averages at least +1.0 AP, is positive in every order, and its 95% bootstrap interval over blocks of up to 20 neighbouring photos of one group is above zero.
- Also reported whatever the result: gain on day photos, night knowledge used by day and the reverse, handoff against starting from zero after 0, 64, 256 and 400 photos, and whether the paper's score picks the matching knowledge.
- Known limits: night scenes also differ from day scenes in place and content; few groups; one detector.

Fixed 2026-12-27 04:41:31 UTC. frozen/protocol.json sha256 1d7d953ba394e63a975533885a270e2c1b29ab6ce90891fe7cc2e557169b333e
