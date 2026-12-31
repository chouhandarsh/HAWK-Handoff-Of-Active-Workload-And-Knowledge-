# Confirmation of the field-only design: rules fixed before the run

Why: in the first study (200 maps, seeds 40100000-199) field-only help with knowledge handoff beat the HAWK scheduler by 0.85 points. The design is changed because of that result, so it is tested on 200 maps never run before (seeds 40200000-199). Practice maps 39900000-3 were seen.

Setting as before: weather, 4 photos per cell, 60 min, 0.5 Mbps, fleets 4-14 averaged within each map, paired 95% bootstrap over maps.
- PRIMARY 1: new HAWK (field-only help + knowledge) minus old HAWK (spares also help + knowledge). Confirmed if the interval is above zero.
- PRIMARY 2: new HAWK minus field-only help from zero (value of the knowledge with the scheduler unchanged). Confirmed if the interval is above zero.
- Explanation check: share of route starts without knowledge matching the region. The explanation "spares sent early start untrained" is supported only if this share is clearly lower for new than for old HAWK.
- Always reported: own knowledge, random knowledge, static, clear weather, 90 min, false alarms, fleet for 30%, time to 30%, per-fleet results including fleets where the new design is worse.
Same limits as the first study (order 1729 only; interval covers maps, not training runs).
