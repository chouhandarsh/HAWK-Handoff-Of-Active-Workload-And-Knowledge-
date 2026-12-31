# Real fog videos (UAVDT): detector trained on real day VisDrone photos

No image was altered.

- fog photos (546, 24 blocks): before 3.87; gain at (256, 512, 1000): +0.11, +0.55, +1.18; 95% interval [+0.62, +1.96]
- day photos (342, 28 blocks): before 17.16; gain at (256, 512, 1000): -0.14, -0.21, +0.13; 95% interval [-0.98, +0.93]
- fog gain in each order: +1.06, +1.29, +1.19; CONFIRMED: yes
- wrong knowledge: fog on day +0.66, day on fog +0.26
- new drone at fog after 0 photos: from zero 3.87, handoff 5.05
- new drone at fog after 64 photos: from zero 3.75, handoff 4.72
- new drone at fog after 256 photos: from zero 3.13, handoff 3.84
- new drone at fog after 400 photos: from zero 2.79, handoff 3.82
- score picked the matching knowledge in 6 of 6
