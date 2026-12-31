# Does a helper gain from the knowledge of the UAV it helps? Rules fixed before the run (30 Dec 2026)

Change tested: when a field UAV helps a late grid, the UAV working there sends its current checkpoint through the BS and the helper loads it directly. Before, a helper could only take a checkpoint already stored at the BS, or keep its own.
The mission simulator, the assignments and the quality curves are unchanged; only the helper's starting knowledge changes. Delay = one upload plus one download; until then the helper uses its own knowledge.
Arms: OLD (current HAWK), SHARE (direct, helper keeps adapting), SHARE_FROZEN (direct, helper does not adapt), OLD_FROZEN (old rule, helper does not adapt).
Setting as before: adverse conditions, 60 min, 0.5 Mbps, 4 photos per cell, fleets 4-14 averaged within each map, paired 95% bootstrap over maps.
Maps: 200 never used before, seeds 40400000-199. Practice: 39900000-3.
- PRIMARY 1: SHARE minus OLD. - PRIMARY 2: SHARE_FROZEN minus OLD. - Also: SHARE_FROZEN minus SHARE (cost of stopping adaptation).
All results are reported, also if they are negative.
