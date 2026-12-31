# VisDrone v2: detector trained on drone images

Written 2026-12-27 02:49:49 from saved files. Weather conditions are synthetic (severity 3). Natural = unmodified drone images.

## 1. Development (548 VisDrone val images, one order): gain after 1,000 images

| Setting | Average of 6 | natural | fog | snow | frost | motion blur | contrast | brightness |
|---|---|---|---|---|---|---|---|---|
| published (chosen) | +3.65 | -0.12 | +7.20 | +0.26 | +1.48 | +1.86 | +10.84 | +0.29 |
| gentle | +3.06 | +0.06 | +6.85 | -0.53 | +0.61 | +0.99 | +10.43 | +0.01 |
| gentle_image_only | +0.68 | -0.02 | +3.25 | -5.27 | -0.07 | -0.73 | +6.76 | +0.15 |

## 2. Held-out test (1610 VisDrone test-dev images, 3 orders)

| Condition | Before (AP) | Gain at 512 | Gain at 1,000 | 95% interval | Each order | CONFIRMED |
|---|---|---|---|---|---|---|
| natural | 23.76 | +0.02 | +0.00 | [-0.11, +0.09] | -0.06, +0.05, +0.02 | no |
| fog | 11.60 | +8.40 | +8.58 | [+6.93, +9.14] | +8.71, +8.78, +8.25 | yes |
| snow | 10.80 | +0.60 | +1.21 | [+0.45, +1.68] | +1.28, +1.21, +1.14 | yes |
| frost | 11.11 | +1.03 | +1.79 | [+1.07, +2.54] | +1.80, +1.78, +1.79 | yes |
| motion blur | 7.21 | +1.75 | +1.78 | [+1.25, +2.35] | +1.96, +1.80, +1.59 | yes |
| contrast | 8.42 | +10.39 | +10.83 | [+8.49, +13.09] | +10.88, +10.80, +10.82 | yes |
| brightness | 20.33 | +0.27 | +0.53 | [+0.22, +0.89] | +0.59, +0.48, +0.53 | no |

## 3. Identifying the condition (7 choices, chance 14.3%)

| Images seen | Correct |
|---|---|
| 1 | 92.4% |
| 4 | 98.9% |
| 16 | 100.0% |
| 32 | 100.0% |

With 16 images, true condition -> what it was called:

- natural: natural 100%
- fog: fog 100%
- snow: snow 100%
- frost: frost 100%
- motion blur: motion blur 100%
- contrast: contrast 100%
- brightness: brightness 100%

## 4. A/B test of handed-over knowledge: AP gain on arrival (3 of 3 orders)

| Condition | No handoff | Right knowledge | Wrong knowledge (average) | Wrong (worst) | Natural adapter | Chosen automatically |
|---|---|---|---|---|---|---|
| natural | 0.00 | +0.00 | -2.29 | -4.00 | +0.00 | +0.00 |
| fog | 0.00 | +8.58 | +0.89 | -3.91 | +0.23 | +8.58 |
| snow | 0.00 | +1.21 | -0.95 | -2.50 | +0.08 | +1.21 |
| frost | 0.00 | +1.79 | -0.88 | -2.90 | +0.19 | +1.79 |
| motion blur | 0.00 | +1.78 | -0.39 | -1.59 | +0.22 | +1.78 |
| contrast | 0.00 | +10.83 | +1.92 | -2.77 | +0.07 | +10.83 |
| brightness | 0.00 | +0.53 | -1.06 | -3.72 | +0.08 | +0.53 |

Full table (rows: where the knowledge was learned; columns: where it is used):

| Learned in | natural | fog | snow | frost | motion blur | contrast | brightness |
|---|---|---|---|---|---|---|---|
| natural | +0.00 | +0.23 | +0.08 | +0.19 | +0.22 | +0.07 | +0.08 |
| fog | -3.17 | +8.58 | -1.53 | +0.01 | -0.08 | +10.11 | -0.49 |
| snow | -1.49 | -2.70 | +1.21 | -2.90 | -1.59 | -1.78 | -2.31 |
| frost | -0.80 | +1.27 | +0.45 | +1.79 | -0.71 | +3.10 | +0.90 |
| motion blur | -4.00 | -3.91 | -2.50 | -2.56 | +1.78 | -2.77 | -3.72 |
| contrast | -3.56 | +8.38 | -2.16 | -0.23 | -0.24 | +10.83 | -0.80 |
| brightness | -0.69 | +2.10 | -0.05 | +0.23 | +0.05 | +2.79 | +0.53 |

