# HAWK against published survey methods: rules fixed before the final run

Methods, all in the same simulator with the same maps, cells, follow-up stops, batteries, two swap bays, deadline, 4 photos per cell and measured detection quality:
- HAWK: unchanged (field-only help, knowledge handoff, original scorer).
- DARP + STC (Kapoutsis et al. 2017): area division by the authors' published class; closed spanning-tree route per drone; we add the simulator's battery swaps, and a replacement continues the route.
- CBBA (Choi et al. 2009): drones bid for survey strips with time-discounted reward, bundles of up to 3 strips, repeated whenever a drone is free or ready. Insertion, diminishing bids, conflict resolution as published; perfect communication.
- Static allocation as in the paper.
In favour of the published methods: DARP and CBBA are tuned per fleet size and deadline on separate practice maps (39910000-23; CBBA 8 of them) by objects found; HAWK is not retuned. In all three published methods a drone keeps everything it learned itself, per condition, even after a battery swap. They have no knowledge handoff.

Maps: 200 never used before, seeds 40300000-199. Fleets 4 to 14. Deadlines 60 and 90 min. Weather over the four regions as before. 0.5 Mbps.
- PRIMARY 1: objects found, HAWK minus DARP, 60 min, mean over fleets, paired 95% bootstrap over maps.
- PRIMARY 2: the same against CBBA.
HAWK is called better only if the interval is above zero, the other method only if it is below zero, otherwise no difference.
- Always reported, whoever wins: area covered, drones needed so that at least 95% of maps are fully surveyed, drones needed for 30% of objects, median time to 95% of the area and to 30% of the objects with 12 drones, false alarms, results per fleet size, 90 min, static.
- Secondary: DARP plus knowledge handoff through the base station (does the handoff also help another planner?). Every method starting untrained on each flight.
Limits: simulation; one adaptation order (1729); our implementation of the battery swaps around DARP and of CBBA for strips.
Known before: earlier HAWK and static results on other maps; three practice missions of DARP and CBBA on map 39900000; tuning results on practice maps.

The first final run (locked 16:25:40) was stopped at 16:38 before any result was computed or seen, because saving would have failed. Only the saving code changed.

Locked 2026-12-27 16:38:21 local time, before the final run. File hashes in lock.json.
