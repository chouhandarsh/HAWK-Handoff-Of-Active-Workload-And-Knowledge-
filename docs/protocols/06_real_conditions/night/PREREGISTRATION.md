# Real night test: rules fixed before the day detector was trained

Question: does the same method help on REAL night photos, with no synthetic change to any image?

- Detector: COCO weights, trained 12 epochs on real daytime VisDrone training photos only (dusk and unclear photos left out). Adaptation setting: the published one, unchanged. Nothing is tuned here, so there is no development stage.
- Knowledge: 1,000 unlabeled night photos (training set) or 600 unlabeled day photos (challenge set). Test: all night photos and all clearly daytime photos of the labelled test-dev set. Replacement: 400 other night photos (challenge set). Three orders: 1729, 2718, 31415.
- Day and night were labelled by looking at contact sheets, before any accuracy was computed. A first version of the labels was corrected a few minutes after training began (floodlit and dusk groups had been called day); training was restarted from the beginning.
- CONFIRMED only if the night gain after 1,000 photos averages at least +1.0 AP, is positive in every order, and its 95% bootstrap interval over blocks of up to 20 neighbouring photos of one group is above zero.
- Also reported whatever the result: gain on day photos, night knowledge used by day and the reverse, handoff against starting from zero after 0, 64, 256 and 400 photos, and whether the paper's score picks the matching knowledge.
- Known limits: night scenes also differ from day scenes in place and content; few groups; one detector.

Fixed 2026-12-27 04:43:31 UTC. frozen/protocol.json sha256 17c54a2fc12446650655441790a2b374ad902d058ac654d88a327a02f80623d4
