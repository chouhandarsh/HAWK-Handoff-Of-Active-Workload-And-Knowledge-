# Complete mission test: draft plan, 27 Dec (NOT run, not yet fixed)

Story: emergency survey of four regions with different conditions, short deadline, weak network, drones replaced when the battery ends.

Simulator: existing fleet simulator (kaho_final_external_validation_v1/fleet.py), unchanged. Its log gives, for each sortie, the drone, region, cells surveyed and time. A detection-quality layer is added on top. Quality values are measured, never assumed: share of labelled objects found (IoU 0.5, fixed score threshold) and false alarms, from the saved VisDrone predictions, by condition, by knowledge used and by number of images already seen (0, 64, 256, 512, 1000; straight lines between them).

Missions
- M1 weather: fog, low contrast, frost, natural. Real photos with synthetic corruptions, v2 detector.
- M2 real night: two night regions, two day regions. Unaltered photos, day-trained detector. Used whatever the night result is.
- Controls where no benefit is expected: all four regions natural; long deadline with a large fleet.

Methods (same maps, same fleet)
1. Static allocation, replacement starts from zero
2. Work handoff and reallocation, replacement starts from zero
3. As 2, plus full model transfer (time and energy charged)
4. As 2, plus CoLA-style mixing of stored knowledge (when the CoLA run is finished)
5. HAWK: work and knowledge handoff, score picks the knowledge
6. HAWK without the score (random stored knowledge), to show what the score adds
7. Field-only help with knowledge handoff (strongest rival found so far)

Measures: (a) objects correctly found by the deadline [PRIMARY], (b) false alarms, (c) time until a set share of objects is found, (d) smallest fleet that reaches that share, (e) area covered.

Fixed settings: 60 min deadline, 0.5 Mbps uplink, fleets 4 to 14, 200 new maps, paired 95% bootstrap intervals over maps. Images per cell: 4 (one photo every 4 s at 5 m/s over 80 m). Sensitivity, all reported: 1 and 8 images per cell; 90 min deadline; 10 Mbps.

PRIMARY comparison: HAWK minus method 2 in M1 and M2. Better only if the interval is above zero.

Limits: simulation; quality measured offline; accuracy between milestones interpolated; one detector type; first drone in each region always starts with no knowledge unless the repository holds a match.
