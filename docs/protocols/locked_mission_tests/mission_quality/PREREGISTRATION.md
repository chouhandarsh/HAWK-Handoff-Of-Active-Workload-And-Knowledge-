# Mission test: rules fixed before the final run

Follows PLAN.md. Practice maps (4, seeds 39900000-3) were run first to test the code, so the direction of the practice result was known. The 200 final maps (seeds 40100000-199) had not been run.

- PRIMARY: share of all labelled objects found by the deadline, HAWK minus method 2 (work handoff, every sortie starts from zero), averaged over fleets 4-14 within each map. Weather case, 4 photos per cell, 60 min, 0.5 Mbps. Confirmed if the paired 95% bootstrap interval over maps is above zero.
- Also reported whatever the outcome: 2b (each drone keeps its own knowledge; added because drones are reused after a battery swap, so 'from zero' alone would be too easy a rival), full model, random stored knowledge, field-only, static; 1 and 8 photos per cell; 90 min; 10 Mbps; all regions clear (no benefit expected); false alarms; area; smallest fleet reaching 30% of objects in at least 95% of maps (30% chosen after practice, because no method reached 35% reliably).
- Quality: measured, order 1729, score threshold 0.5, IoU 0.5, 1,610 test photos, 73,973 objects. The interval covers map variation only, NOT training-order variation.
- Modelling assumptions: objects spread evenly over each region; one photo per cell counts for finding objects; knowledge passed on continues from the same number of photos; wrong-condition knowledge scales with the learning completed; learning after a wrong start closes the gap at the measured cold-start pace; beyond 1,000 photos no further gain; own knowledge survives a battery swap in 2b and HAWK.
- Fleet splits are the previously selected 60 min / 10 Mbps ones, not re-tuned for full-model transfer or 90 min. The full-model method waits for its transfer; a user who skips it gets method 2b.
- CoLA (method 4) and real night (M2) are added when their measurements exist.
