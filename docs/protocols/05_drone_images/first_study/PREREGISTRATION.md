# VisDrone knowledge-handoff study: rules fixed before any adaptation run
Task and stages: ../VISDRONE_AGENT_PROMPT_LAPTOP.md. Settings, splits and orders: frozen/ (hashes in frozen/protocol.json).

- Gain: G(n) = AP50:95(adapted on n images) - AP50:95(source), same panel and condition.
- A condition qualifies if mean G over 3 orders is at least +1.0 at both 512 and 1,000 images and every order is positive at 1,000.
- Conditions: natural (stored as `clean`), motion_blur_1, motion_blur_5, frost_5, snow_1, brightness_5, pixelate_5, jpeg_compression_5. All eight are reported.
- Development: order 1729 for all; the other two orders where the first gain is at least +1.0 at 512 and 1,000, and always for natural.
- Held-out: natural and every qualifying condition, 3 orders, all 548 validation images.
- Handoff: the qualifying condition with the highest development gain at 1,000 (natural included).
- If nothing qualifies: held-out runs for natural and the best corrupted condition only, then stop and report the negative result.
- Settings equal the COCO study (Faster R-CNN R50, adapters only, SGD, lr 0.001, batch 2, seed 42). No tuning on VisDrone.
- Corruptions are applied at full resolution before resizing, so blur is relatively weaker than on COCO.
- Labels are used only for scoring. Intervals: 95% bootstrap over whole validation sequences.
- At most 100 detections per image, as in the COCO study; this limits recall in crowded frames.

Fixed 2026-12-26 14:21:57 UTC. frozen/protocol.json sha256 0840f5b9abff2bcae76cb282447b83f121de7c2bee445faf576076a48f83ceda
