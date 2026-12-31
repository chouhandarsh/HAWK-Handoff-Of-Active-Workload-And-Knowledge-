# VisDrone knowledge-handoff results

Written 2026-12-26 15:44:42 from saved files. Natural = unmodified drone images. All other conditions are synthetic corruptions.

## Source detector on the 548 validation images (corrected scoring)

| AP | AP50 | APs | APm | APl |
|---|---|---|---|---|
| 16.04 | 28.36 | 8.27 | 24.55 | 58.51 |

## Development gains (256 images)

| Condition | Source AP | G(512) | G(1000) | Orders G(1000) | Qualifies |
|---|---|---|---|---|---|
| natural | 7.61 | -1.53 | -3.73 | -3.81, -3.90, -3.48 | no |
| motion_blur_1 | 4.39 | +0.90 | -0.82 | -0.82 | no |
| motion_blur_5 | 0.23 | +0.03 | +0.23 | +0.23 | no |
| frost_5 | 2.64 | -0.91 | -1.40 | -1.40 | no |
| snow_1 | 4.75 | -1.15 | -2.36 | -2.36 | no |
| brightness_5 | 6.67 | -0.88 | -2.82 | -2.82 | no |
| pixelate_5 | 2.17 | +0.09 | -0.32 | -0.32 | no |
| jpeg_compression_5 | 2.31 | -0.03 | -0.68 | -0.68 | no |

## Held-out gains (548 images, 3 orders)

| Condition | Source AP | G(512) | G(1000) | 95% interval | Orders G(1000) | APs | APm | APl | Natural-image change | Natural adapter only |
|---|---|---|---|---|---|---|---|---|---|---|
| natural | 16.04 | -1.61 | -3.29 | [-3.94, -2.59] | -3.39, -3.25, -3.24 | -1.65 | -5.09 | -10.31 | - | - |
| motion_blur_5 | 1.04 | +0.42 | +0.40 | [+0.08, +0.74] | +0.46, +0.35, +0.38 | -0.01 | +0.47 | +8.17 | -2.22 | - |

No condition qualified in development, so the handoff stage was not run (rule fixed in advance).
