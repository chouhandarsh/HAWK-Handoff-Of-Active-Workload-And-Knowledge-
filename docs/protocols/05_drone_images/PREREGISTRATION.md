# VisDrone v2: rules fixed before training and before any adaptation run
v1 (detector trained on COCO ground photos) was negative. v2 changes the starting detector. Both are reported together, whatever v2 shows.

- Source detector: Faster R-CNN R50, started from the COCO weights, 12 epochs on natural drone images (`source` split). The last weights are used; no checkpoint selection. Its own drone feature statistics are the alignment target.
- Conditions: natural (stored as `clean`), and six synthetic ones at severity 3: fog, snow, frost, motion blur, contrast, brightness. All are reported.
- Splits: source training, dev adaptation, held-out adaptation, recovery, dev panel (VisDrone val) and held-out panel (VisDrone test-dev) share no sequence. The recovery images come from the unlabeled VisDrone test-challenge set.
- Development (order 1729): three settings - `published` (gamma 128), `gentle` (gamma 1024), `gentle_image_only` (gamma 1024, no object-level loss). The setting with the highest G(1000) averaged over the six synthetic conditions is used for everything after. Test-dev is not looked at for this choice.
- Gain G(n) = AP after n images - AP of the source detector, same panel and condition.
- Held-out: all seven conditions, three orders. A condition is CONFIRMED if mean G(1000) >= +1.0, every order is positive and the 95% interval (bootstrap over whole sequences) is above 0.
- Knowledge base: one adapter and one feature signature (256 images, no labels) per condition. A new UAV names the condition from its first 1, 4, 16 or 32 images by the nearest signature. Accuracy is measured on different sequences.
- A/B test: every adapter on every condition (3 orders): none, matched, mismatched, natural, and the automatically chosen one (16 images).
- Handoff: every synthetic condition with development G(1000) >= +1.0 under the chosen setting; cold start against transfer, 3 orders, at 0, 64, 256 and 512 new images. If there is none, the stage is skipped.
- Labels are used for source training and scoring only. At most 100 detections per image.

Fixed 2026-12-26 17:01:21 UTC. frozen/protocol.json sha256 00fd054329591595bfcdd66640f514db437670e56546a096ebe1f81f03ef7f27
