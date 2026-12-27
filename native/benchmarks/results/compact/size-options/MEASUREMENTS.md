## Measurements

Tables with more than two rounds show medians. Short checks show each trial.
Lower is better for all metrics except presented frames per second.
Differences are medians of within-round differences with a 95% bootstrap
interval in brackets. These can differ from subtraction of group medians.

| Installed base APK | Size (MiB) |
|---|---:|
| JVM control | 1.83 |
| New GL | 25.84 |
| Size-optimized GL | 23.00 |

### Feed (6 rounds)

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Presented frames/s | 56.4 | 55.2 | 54.9 |
| First presentation after touch (ms) | 57.1 | 66.1 | 75.7 |
| Median frame gap (ms) | 16.7 | 16.7 | 16.7 |
| 95th percentile frame gap (ms) | 16.8 | 16.8 | 16.8 |
| App CPU (ms/s) | 389.3 | 484.3 | 486.2 |
| App CPU per presentation (ms) | 6.9 | 8.7 | 8.9 |

| Metric | New GL − JVM control | Size-optimized GL − JVM control | Size-optimized GL − New GL |
|---|---:|---:|---:|
| Presented frames/s | -1.1 [-1.6, -0.9] | -1.7 [-2.0, -1.1] | -0.5 [-0.8, -0.0] |
| First presentation after touch (ms) | +11.2 [+5.2, +20.9] | +22.8 [+9.7, +25.2] | +7.3 [-2.3, +15.3] |
| Median frame gap (ms) | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | -0.0 [-0.0, +0.0] |
| 95th percentile frame gap (ms) | -0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] |
| App CPU (ms/s) | +98.4 [+63.8, +109.2] | +100.3 [+68.9, +156.7] | +1.9 [-40.3, +92.9] |
| App CPU per presentation (ms) | +1.9 [+1.3, +2.1] | +2.0 [+1.4, +3.1] | +0.2 [-0.7, +1.8] |

Thread medians are independent.

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Main CPU per presentation (ms) | 2.80 | 3.85 | 4.25 |
| Render worker CPU per presentation (ms) | 2.21 | 2.59 | 2.59 |
| Other CPU per presentation (ms) | 1.90 | 1.94 | 1.97 |
| Pooled gaps over 25 ms | 0/566 (0.00%) | 2/555 (0.36%) | 2/552 (0.36%) |

First events after touch down, median of per-trial medians in ms.
Events can reflect a press or an independent update. Each row is measured separately.

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| First MOVE sent to activity | 6.7 | 7.2 | 7.1 |
| First activity buffer available | 35.1 | 48.2 | 57.6 |
| First display presentation | 57.1 | 66.1 | 75.7 |
| Main thread CPU until first buffer | 8.2 | 21.2 | 22.3 |

Main thread CPU after each drag's first buffer, per second of remaining drag time.

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Remaining CPU (ms/s) | 154.8 | 199.2 | 218.0 |

| Metric | New GL − JVM control | Size-optimized GL − JVM control |
|---|---:|---:|
| Until first buffer (ms) | +12.6 [+10.9, +13.5] | +13.5 [+8.3, +23.0] |
| Remaining CPU (ms/s) | +46.7 [+18.7, +77.6] | +65.7 [+22.9, +100.5] |

### Interests (6 rounds)

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Presented frames/s | 56.1 | 56.0 | 56.0 |
| First presentation after touch (ms) | 61.8 | 61.7 | 59.7 |
| Median frame gap (ms) | 16.7 | 16.7 | 16.7 |
| 95th percentile frame gap (ms) | 16.8 | 16.8 | 16.8 |
| App CPU (ms/s) | 439.6 | 505.9 | 548.6 |
| App CPU per presentation (ms) | 7.8 | 9.0 | 9.8 |

| Metric | New GL − JVM control | Size-optimized GL − JVM control | Size-optimized GL − New GL |
|---|---:|---:|---:|
| Presented frames/s | -0.1 [-0.3, +0.2] | -0.1 [-0.3, +0.3] | -0.0 [-0.3, +0.5] |
| First presentation after touch (ms) | +2.6 [-5.3, +4.4] | +0.6 [-14.8, +8.2] | -2.0 [-13.0, +7.3] |
| Median frame gap (ms) | +0.0 [-0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| 95th percentile frame gap (ms) | -0.0 [-0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| App CPU (ms/s) | +69.2 [+36.8, +102.2] | +120.8 [+99.1, +138.4] | +56.9 [+18.6, +74.6] |
| App CPU per presentation (ms) | +1.2 [+0.7, +1.9] | +2.2 [+1.8, +2.4] | +1.0 [+0.3, +1.3] |

Thread medians are independent.

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Main CPU per presentation (ms) | 3.67 | 4.04 | 4.49 |
| Render worker CPU per presentation (ms) | 2.56 | 3.01 | 3.22 |
| Other CPU per presentation (ms) | 1.59 | 1.97 | 2.03 |
| Pooled gaps over 25 ms | 0/1692 (0.00%) | 6/1688 (0.36%) | 9/1689 (0.53%) |

First events after touch down, median of per-trial medians in ms.
Events can reflect a press or an independent update. Each row is measured separately.

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| First MOVE sent to activity | 6.1 | 7.4 | 7.4 |
| First activity buffer available | 40.0 | 41.4 | 36.3 |
| First display presentation | 61.8 | 61.7 | 59.7 |
| Main thread CPU until first buffer | 9.0 | 20.0 | 18.7 |

Main thread CPU after each drag's first buffer, per second of remaining drag time.

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Remaining CPU (ms/s) | 204.6 | 213.2 | 240.3 |

| Metric | New GL − JVM control | Size-optimized GL − JVM control |
|---|---:|---:|
| Until first buffer (ms) | +11.8 [+8.6, +14.4] | +9.7 [+6.3, +18.0] |
| Remaining CPU (ms/s) | +10.1 [-8.7, +25.0] | +39.3 [+30.6, +56.1] |

### Returning (6 rounds)

| Metric | JVM control | New GL | Size-optimized GL |
|---|---:|---:|---:|
| Initial display (ms) | 111.5 | 170.0 | 181.0 |
| Fully drawn (ms) | 184.0 | 175.0 | 186.5 |
| PSS (MiB) | 123.2 | 151.5 | 149.0 |
| RSS (MiB) | 230.7 | 254.5 | 252.0 |

| Metric | New GL − JVM control | Size-optimized GL − JVM control | Size-optimized GL − New GL |
|---|---:|---:|---:|
| Initial display (ms) | +59.5 [+50.5, +76.0] | +68.5 [+54.5, +96.0] | +13.0 [-16.5, +36.5] |
| Fully drawn (ms) | -7.0 [-19.0, +14.0] | +1.5 [-15.0, +35.0] | +13.5 [-16.5, +36.5] |
| PSS (MiB) | +31.4 [+25.8, +43.9] | +30.4 [+23.8, +33.7] | -2.5 [-13.5, +2.9] |
| RSS (MiB) | +25.8 [+20.0, +39.3] | +24.8 [+18.3, +28.1] | -2.5 [-14.4, +3.0] |
