# Overnight server run: results

## A. Held-out knowledge value (confirmation images, 3 orders, checkpoints 0/512/1000)

| Environment | AP(0) | G(512) | G(1000) | orders G(1000) | clean change |
|---|---|---|---|---|---|
| motion_blur_5 | 10.39 | +1.94 | +3.56 | +3.52 +3.64 +3.50 | -0.12 |
| frost_5 | 27.24 | +1.84 | +2.98 | +2.96 +2.96 +3.02 | -0.16 |
| snow_1 | 37.48 | +1.49 | +2.09 | +1.80 +2.04 +2.41 | -0.18 |
| brightness_5 | 42.35 | +0.98 | +1.50 | +1.49 +1.52 +1.50 | +0.09 |

## B. Held-out cross-environment transfer (512-image confirmation panel)

Mean gain over 3 orders (rows = receiver, columns = donor); complete: True

| receiver | source AP | brightness_5 | frost_5 | motion_blur_1 | motion_blur_5 | snow_1 |
|---|---|---|---|---|---|---|
| clean | 48.10 | +0.09 | -0.16 | +0.08 | -0.12 | -0.18 |
| brightness_5 | 42.35 | +1.50 | +0.37 | -0.79 | -0.48 | -0.78 |
| frost_5 | 27.24 | -0.09 | +2.98 | -0.70 | -1.33 | +0.08 |
| motion_blur_1 | 35.53 | +1.14 | +1.41 | +5.41 | +4.89 | +0.67 |
| motion_blur_5 | 10.39 | +0.18 | -0.16 | +0.87 | +3.56 | -0.24 |
| snow_1 | 37.48 | +0.03 | +0.31 | -1.16 | -1.13 | +2.09 |

- Mismatched pairs harmful: 13 of 25; below -1 AP: 3; worst -1.33
- Highest-K donor is the best donor for 6 of 6 receivers; mean gain highest-K +2.60, oracle +2.60, random +0.61
- Own environment withheld: highest-K best for 2 of 6; mean highest-K +0.21, oracle +1.10, random +0.12
- Same-panel checks vs the donors' own stored predictions: max |AP diff| 0.095 over 30 checks

## C. Cold-start recovery vs learning rate (motion_blur_1, confirmation images, 3 orders)

Reference: standard-rate (0.001) AP after 1,000 images = 40.96 (what a transferred checkpoint gives at once).

| lr | n=0 | n=16 | n=32 | n=64 | n=128 | n=256 | n=512 | n=1000 | clean change at 1000 |
|---|---|---|---|---|---|---|---|---|---|
| 0.001 | -5.43 | -5.21 | -5.03 | -4.46 | -3.49 | -2.49 | -1.08 | +0.00 | +0.09 |
|  | first n within 0.25 / 0.5 / 1.0 AP of the donor: 1000 / 1000 / 1000 | |
| 0.003 | -5.43 | -5.09 | -4.44 | -3.32 | -1.96 | -0.60 | +0.37 | +0.21 | -1.16 |
|  | first n within 0.25 / 0.5 / 1.0 AP of the donor: 512 / 512 / 256 | |
