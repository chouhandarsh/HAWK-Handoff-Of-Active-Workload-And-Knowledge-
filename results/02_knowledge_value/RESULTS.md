# HAWK valuable knowledge and adaptation maturity

The historical fog result was **+0.7949 AP50:95 points** (+2.08% relative). Independent COCOeval scored all 5,000 original validation IDs. The aggregate online predictions were made by an evolving model along the same stream; the fixed-panel maturity runs use disjoint identities.

| Historical arm | AP50:95 | AP50 | AP75 | AP small | AP medium | AP large |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Frozen source | 38.2284 | 57.1159 | 41.7097 | 22.1012 | 41.0290 | 51.6934 |
| Prequential online adaptation | 39.0233 | 58.2259 | 42.6969 | 22.1412 | 42.0832 | 53.1862 |
| Restored final detector | 39.3614 | 58.6548 | 43.0320 | 22.4124 | 42.3485 | 53.4893 |

The archived receiver loaded 869,023 bytes. All 64 adapter tensors matched the saved donor and all 295 shared frozen tensors matched the original source. The recorded load took 73.28 ms. The online log recorded 1027.1 s of synchronized computation and 2.59 GiB peak CUDA allocation. The final receiver was scored on the same fog identities used in the earlier stream. The archived tensor check and within-stream AP address different endpoints.

Fresh CUDA replay measured 38.2221 and 39.0069 AP50:95, a +0.7847-point gain. At least one arm exceeded the prespecified 0.01-point archived AP tolerance. See fresh comparison (file not included).

The archived and fresh runs used the same resolved detector settings apart from their output paths. All 64 initial adapter tensors and 295 final frozen tensors matched exactly. The final adapters differed by 0.03857 in L2 norm. The logs reported different cuDNN runtimes. The comparison does not isolate the source of the numerical drift. See fresh checkpoint comparison (file not included).

## Held-out maturity

The measured batch contains 2 images.

| Adaptation images | Orders | AP50:95 | AP50 | AP75 | Gain (pp) | Relative gain (%) | Updates | Wall time (s) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 3 | 40.333 | 58.677 | 44.163 | 0.000 | 0.000 | 0.000 | 0.000 |
| 16 | 3 | 40.340 | 58.652 | 44.155 | 0.007 | 0.017 | 8.000 | 6.823 |
| 32 | 3 | 40.420 | 58.713 | 44.291 | 0.087 | 0.216 | 16.000 | 13.829 |
| 64 | 3 | 40.451 | 58.859 | 44.313 | 0.118 | 0.292 | 32.000 | 30.379 |
| 128 | 3 | 40.390 | 58.843 | 44.079 | 0.057 | 0.141 | 64.000 | 48.036 |
| 256 | 3 | 40.700 | 59.045 | 44.381 | 0.367 | 0.910 | 128.000 | 99.725 |
| 512 | 3 | 40.758 | 59.139 | 44.107 | 0.425 | 1.054 | 256.000 | 208.387 |
| 1000 | 3 | 41.076 | 59.652 | 44.106 | 0.743 | 1.842 | 500.000 | 464.420 |

The dev archive_fog end-of-stream paired gain was +0.743 pp (95% grouped jackknife interval -0.027 to +1.513 pp).

The dev motion_blur_1 end-of-stream paired gain was +5.375 pp (95% grouped jackknife interval +3.197 to +7.553 pp).

The confirm motion_blur_1 end-of-stream paired gain was +5.434 pp (95% grouped jackknife interval +3.953 to +6.915 pp).

Size-specific AP, recalls, operating counts, device time, peak allocation, payload measurements and parameter displacement are in [checkpoint metrics](analysis/checkpoints.csv). [Effect targets](analysis/effect_targets.csv) gives first observed crossings and unreached cases.

## Corruption and severity

| Condition | Run type | Orders | Target AP gain (pp) | Clean AP change (pp) |
| --- | --- | ---: | ---: | ---: |
| archive_fog | published | 3 | +0.743 | -0.263 |
| brightness_1 | screen | 1 | +0.716 | -0.023 |
| brightness_5 | published | 3 | +1.256 | -0.034 |
| brightness_5 | screen | 1 | +1.370 | +0.024 |
| clean | screen | 1 | -0.020 | — |
| fog_1 | screen | 1 | +0.341 | -0.369 |
| fog_5 | screen | 1 | +0.678 | -0.320 |
| frost_1 | screen | 1 | +1.365 | -0.603 |
| frost_5 | published | 3 | +3.084 | -0.177 |
| frost_5 | screen | 1 | +2.870 | -0.137 |
| motion_blur_1 | published | 3 | +5.375 | -0.121 |
| motion_blur_1 | screen | 1 | +5.627 | -0.088 |
| motion_blur_5 | published | 3 | +2.965 | -0.111 |
| motion_blur_5 | screen | 1 | +3.137 | +0.018 |
| snow_1 | published | 3 | +1.683 | -1.122 |
| snow_1 | screen | 1 | +1.711 | -1.126 |
| snow_5 | screen | 1 | +1.350 | -1.241 |

## Transfer and practical gain

motion_blur_1 passed the development gate.

There were 8 independent exact transfer checks. At 0.10 points, cold start met the donor criterion in 2 of 4 runs by the measured horizon. All cases and tolerances are recorded in [recovery outcomes](analysis/recovery.csv).

## Development diagnostics

| Variant | Held-out AP (%) | Gain over its source (pp) |
| --- | ---: | ---: |
| audit_late_stages | 40.687 | +0.354 |
| audit_lr_higher | 41.785 | +1.452 |
| audit_lr_lower | 40.385 | +0.052 |
| audit_no_foreground_gradient | 39.770 | -0.563 |

The audit uses one development order. The Swin arm pairs its backbone with the matching source-statistics artifact.

## Scope

COCO corruptions are controlled appearance shifts on natural images. Energy and aerial performance remain unmeasured. See the [frozen protocol](../../docs/protocols/02_knowledge_value/PROTOCOL.md), status (file not included), and [verification](VERIFICATION.md).
