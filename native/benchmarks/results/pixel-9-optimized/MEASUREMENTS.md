## Measurements

Tables with more than two rounds show medians. Short checks show each trial.
Lower is better for all metrics except presented frames per second.
Differences are medians of within-round differences with a 95% bootstrap
interval in brackets. These can differ from subtraction of group medians.

| Installed base APK | Size (MiB) |
|---|---:|
| JVM control | 1.83 |
| Previous GL | 32.80 |
| Updated GL | 32.86 |

### Feed (6 rounds)

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| Presented frames/s | 56.0 | 48.4 | 55.4 |
| First presentation after touch (ms) | 66.4 | 82.8 | 74.4 |
| Median frame gap (ms) | 16.6 | 16.6 | 16.6 |
| 95th percentile frame gap (ms) | 16.7 | 33.2 | 16.7 |
| App CPU (ms/s) | 388.4 | 669.2 | 486.8 |
| App CPU per presentation (ms) | 7.0 | 13.7 | 8.7 |

| Metric | Updated GL − JVM control | Updated GL − Previous GL |
|---|---:|---:|
| Presented frames/s | -0.8 [-1.3, -0.2] | +6.8 [+4.7, +7.5] |
| First presentation after touch (ms) | +11.2 [+2.2, +14.9] | -1.0 [-19.1, +21.0] |
| Median frame gap (ms) | +0.0 [-0.0, +0.0] | -0.0 [-0.0, +0.0] |
| 95th percentile frame gap (ms) | -0.0 [-0.1, +0.0] | -16.6 [-16.6, -16.5] |
| App CPU (ms/s) | +111.0 [+78.1, +129.9] | -175.4 [-219.4, -143.8] |
| App CPU per presentation (ms) | +2.1 [+1.5, +2.5] | -4.9 [-5.3, -4.3] |

Thread medians are independent. Previous GL submits on the main thread.

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| Main CPU per presentation (ms) | 2.79 | 11.17 | 3.29 |
| Render worker CPU per presentation (ms) | 2.17 | 0.00 | 3.53 |
| Other CPU per presentation (ms) | 1.91 | 2.53 | 2.12 |
| Pooled gaps over 25 ms | 0/563 (0.00%) | 59/492 (11.99%) | 1/557 (0.18%) |

### Interests (6 rounds)

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| Presented frames/s | 56.4 | 49.1 | 56.1 |
| First presentation after touch (ms) | 59.6 | 55.4 | 58.8 |
| Median frame gap (ms) | 16.6 | 16.6 | 16.6 |
| 95th percentile frame gap (ms) | 16.7 | 33.3 | 16.7 |
| App CPU (ms/s) | 449.4 | 686.3 | 523.1 |
| App CPU per presentation (ms) | 8.0 | 14.1 | 9.3 |

| Metric | Updated GL − JVM control | Updated GL − Previous GL |
|---|---:|---:|
| Presented frames/s | -0.3 [-0.8, +0.6] | +6.7 [+4.9, +9.0] |
| First presentation after touch (ms) | -0.9 [-8.1, +4.1] | +2.9 [-13.4, +18.9] |
| Median frame gap (ms) | +0.0 [-0.0, +0.0] | -0.0 [-0.0, +0.0] |
| 95th percentile frame gap (ms) | +0.0 [-0.0, +0.0] | -16.6 [-16.6, -16.5] |
| App CPU (ms/s) | +73.3 [+46.9, +91.7] | -165.6 [-202.0, -138.3] |
| App CPU per presentation (ms) | +1.2 [+0.9, +1.7] | -4.7 [-5.6, -3.8] |

Thread medians are independent. Previous GL submits on the main thread.

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| Main CPU per presentation (ms) | 3.74 | 11.55 | 4.12 |
| Render worker CPU per presentation (ms) | 2.60 | 0.00 | 3.03 |
| Other CPU per presentation (ms) | 1.59 | 2.46 | 2.05 |
| Pooled gaps over 25 ms | 1/1696 (0.06%) | 195/1489 (13.10%) | 11/1697 (0.65%) |

### Returning (6 rounds)

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| Initial display (ms) | 116.0 | 182.5 | 184.5 |
| Fully drawn (ms) | 185.5 | 188.5 | 190.0 |
| PSS (MiB) | 130.2 | 152.9 | 153.3 |
| RSS (MiB) | 235.9 | 252.8 | 253.4 |

| Metric | Updated GL − JVM control | Updated GL − Previous GL |
|---|---:|---:|
| Initial display (ms) | +65.5 [+59.5, +81.5] | +3.0 [-5.0, +9.5] |
| Fully drawn (ms) | +2.5 [-7.5, +23.5] | +2.0 [-6.0, +9.5] |
| PSS (MiB) | +23.1 [+19.9, +25.5] | +0.5 [-1.3, +2.0] |
| RSS (MiB) | +17.5 [+14.2, +19.9] | +0.6 [-1.8, +2.1] |

### Separate returning-feed memory check

Three visits per build. Each cell shows median MiB before and after two drags.

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| PSS | 126.4 → 139.5 | 153.2 → 182.8 | 154.2 → 190.3 |
| Graphics | 71.0 → 77.3 | 68.3 → 80.7 | 68.3 → 81.6 |
| Native heap | 15.4 → 19.3 | 32.7 → 37.1 | 32.7 → 50.0 |

### Sustained scrolling, one process per build

PSS in MiB sampled after each pair of drags. The last sample adds 10 idle seconds.

| Metric | JVM control | Previous GL | Updated GL |
|---|---:|---:|---:|
| Before | 126.5 | 157.8 | 166.7 |
| 2 drags | 139.4 | 230.3 | 187.4 |
| 12 drags | 134.5 | 230.5 | 207.8 |
| 24 drags | 134.5 | 232.3 | 207.5 |
| Rested | 131.3 | 227.8 | 199.3 |
