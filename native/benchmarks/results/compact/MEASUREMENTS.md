## Measurements

Tables with more than two rounds show medians. Short checks show each trial.
Lower is better for all metrics except presented frames per second.
Differences are medians of within-round differences with a 95% bootstrap
interval in brackets. These can differ from subtraction of group medians.

| Installed base APK | Size (MiB) |
|---|---:|
| JVM control | 1.83 |
| Previous threaded GL | 32.86 |
| New GL | 25.84 |
| Native Vulkan | 26.27 |

### Feed (8 rounds)

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Presented frames/s | 56.0 | 55.5 | 55.5 | 55.7 |
| First presentation after touch (ms) | 60.6 | 71.4 | 73.4 | 68.6 |
| Median frame gap (ms) | 16.6 | 16.6 | 16.6 | 16.6 |
| 95th percentile frame gap (ms) | 16.7 | 16.7 | 16.7 | 16.7 |
| App CPU (ms/s) | 397.3 | 510.6 | 476.2 | 422.7 |
| App CPU per presentation (ms) | 7.1 | 9.2 | 8.7 | 7.6 |

| Metric | New GL − JVM control | New GL − Previous threaded GL | Native Vulkan − JVM control | Native Vulkan − Previous threaded GL | Native Vulkan − New GL |
|---|---:|---:|---:|---:|---:|
| Presented frames/s | -0.8 [-1.5, +0.1] | -0.2 [-0.8, +0.3] | -0.1 [-1.0, +0.7] | +0.1 [-1.5, +1.5] | +0.6 [-0.4, +1.9] |
| First presentation after touch (ms) | +15.0 [+0.7, +29.0] | +4.0 [-4.2, +13.2] | +4.6 [-1.5, +22.0] | +0.6 [-20.7, +22.0] | -7.3 [-25.2, +6.0] |
| Median frame gap (ms) | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [+0.0, +0.0] |
| 95th percentile frame gap (ms) | -0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | -0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | -0.0 [-0.0, +0.0] |
| App CPU (ms/s) | +92.5 [+64.8, +121.8] | -17.4 [-50.6, +8.7] | +32.1 [+11.4, +45.4] | -92.1 [-104.3, -59.8] | -53.6 [-86.0, -44.9] |
| App CPU per presentation (ms) | +1.7 [+1.3, +2.4] | -0.3 [-0.8, +0.3] | +0.6 [+0.1, +0.9] | -1.5 [-1.8, -1.4] | -1.1 [-1.7, -0.8] |

Thread medians are independent.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Main CPU per presentation (ms) | 2.80 | 4.47 | 4.04 | 3.10 |
| Render worker CPU per presentation (ms) | 2.22 | 2.62 | 2.48 | 2.59 |
| Other CPU per presentation (ms) | 2.07 | 1.95 | 1.97 | 1.93 |
| Pooled gaps over 25 ms | 4/750 (0.53%) | 0/747 (0.00%) | 0/741 (0.00%) | 0/749 (0.00%) |

First events after touch down, median of per-trial medians in ms.
Events can reflect a press or an independent update. Each row is measured separately.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| First MOVE sent to activity | 6.1 | 7.4 | 7.6 | 6.8 |
| First activity buffer available | 41.1 | 48.8 | 53.1 | 50.4 |
| First display presentation | 60.6 | 71.4 | 73.4 | 68.6 |
| Main thread CPU until first buffer | 8.8 | 21.7 | 21.0 | 21.1 |

Main thread CPU after each drag's first buffer, per second of remaining drag time.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Remaining CPU (ms/s) | 153.8 | 237.2 | 212.5 | 157.8 |

| Metric | Previous threaded GL − JVM control | New GL − JVM control | Native Vulkan − JVM control |
|---|---:|---:|---:|
| Until first buffer (ms) | +12.4 [+7.5, +16.4] | +12.4 [+7.7, +19.4] | +12.3 [+7.8, +17.7] |
| Remaining CPU (ms/s) | +85.6 [+5.2, +96.4] | +54.6 [+19.7, +72.0] | +9.3 [-6.4, +48.9] |

### Interests (8 rounds)

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Presented frames/s | 56.2 | 56.5 | 56.3 | 56.0 |
| First presentation after touch (ms) | 62.8 | 55.3 | 54.9 | 57.5 |
| Median frame gap (ms) | 16.6 | 16.6 | 16.6 | 16.6 |
| 95th percentile frame gap (ms) | 16.7 | 16.7 | 16.7 | 16.7 |
| App CPU (ms/s) | 435.8 | 528.9 | 529.9 | 487.6 |
| App CPU per presentation (ms) | 7.7 | 9.4 | 9.4 | 8.7 |

| Metric | New GL − JVM control | New GL − Previous threaded GL | Native Vulkan − JVM control | Native Vulkan − Previous threaded GL | Native Vulkan − New GL |
|---|---:|---:|---:|---:|---:|
| Presented frames/s | +0.1 [-0.2, +0.3] | -0.2 [-0.4, +0.1] | -0.1 [-0.4, +0.1] | -0.4 [-0.6, +0.0] | -0.2 [-0.7, +0.1] |
| First presentation after touch (ms) | -7.0 [-9.0, +2.9] | +0.9 [-1.0, +8.1] | -7.0 [-10.5, +4.1] | +2.0 [-0.7, +13.6] | +0.4 [-3.8, +13.1] |
| Median frame gap (ms) | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] |
| 95th percentile frame gap (ms) | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [-0.0, +0.0] |
| App CPU (ms/s) | +94.7 [+46.0, +110.2] | +7.3 [-35.1, +42.6] | +48.0 [+14.8, +76.2] | -37.3 [-75.4, +7.0] | -28.9 [-49.9, -6.9] |
| App CPU per presentation (ms) | +1.7 [+0.9, +1.9] | +0.2 [-0.6, +0.5] | +0.9 [+0.3, +1.4] | -0.6 [-1.3, +0.2] | -0.5 [-0.9, -0.1] |

Thread medians are independent.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Main CPU per presentation (ms) | 3.60 | 4.21 | 4.24 | 4.39 |
| Render worker CPU per presentation (ms) | 2.50 | 3.07 | 3.07 | 2.36 |
| Other CPU per presentation (ms) | 1.60 | 2.04 | 2.00 | 2.00 |
| Pooled gaps over 25 ms | 1/2259 (0.04%) | 13/2262 (0.57%) | 11/2264 (0.49%) | 18/2255 (0.80%) |

First events after touch down, median of per-trial medians in ms.
Events can reflect a press or an independent update. Each row is measured separately.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| First MOVE sent to activity | 6.2 | 7.1 | 7.0 | 7.1 |
| First activity buffer available | 41.0 | 36.5 | 38.7 | 38.6 |
| First display presentation | 62.8 | 55.3 | 54.9 | 57.5 |
| Main thread CPU until first buffer | 8.8 | 17.8 | 16.8 | 18.5 |

Main thread CPU after each drag's first buffer, per second of remaining drag time.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Remaining CPU (ms/s) | 201.1 | 226.5 | 226.0 | 231.5 |

| Metric | Previous threaded GL − JVM control | New GL − JVM control | Native Vulkan − JVM control |
|---|---:|---:|---:|
| Until first buffer (ms) | +9.2 [+4.1, +11.7] | +7.4 [+6.7, +11.4] | +9.8 [+7.7, +17.4] |
| Remaining CPU (ms/s) | +26.6 [+10.5, +38.1] | +22.0 [+2.6, +48.4] | +31.4 [-5.7, +48.5] |

### Returning (8 rounds)

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Initial display (ms) | 113.5 | 186.0 | 169.0 | 195.5 |
| Fully drawn (ms) | 184.0 | 190.5 | 174.5 | 200.0 |
| PSS (MiB) | 132.4 | 164.5 | 164.5 | 187.9 |
| RSS (MiB) | 237.9 | 264.4 | 264.3 | 287.6 |

| Metric | New GL − JVM control | New GL − Previous threaded GL | Native Vulkan − JVM control | Native Vulkan − Previous threaded GL | Native Vulkan − New GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | +51.5 [+46.0, +61.0] | -23.5 [-25.0, -8.0] | +74.5 [+13.0, +99.0] | +13.0 [-58.0, +28.0] | +21.0 [-34.0, +51.0] |
| Fully drawn (ms) | -10.0 [-15.0, -6.0] | -23.0 [-25.0, -8.0] | +9.0 [-11.0, +41.0] | +11.0 [-28.0, +28.0] | +20.5 [-4.0, +51.0] |
| PSS (MiB) | +32.4 [+32.0, +41.0] | +0.0 [-8.6, +9.8] | +55.4 [+52.8, +55.9] | +22.4 [+15.4, +24.0] | +22.4 [+17.3, +23.8] |
| RSS (MiB) | +26.5 [+26.0, +35.3] | -0.0 [-8.6, +7.4] | +49.6 [+47.0, +49.8] | +22.4 [+15.3, +23.7] | +22.3 [+17.3, +23.7] |

### Separate returning-feed memory check

4 visits per build. Each cell shows median MiB before and after two drags.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| PSS | 131.6 → 153.2 | 165.0 → 190.2 | 163.8 → 194.2 | 186.7 → 217.0 |
| Graphics | 75.1 → 86.6 | 68.2 → 80.9 | 68.2 → 81.2 | 97.7 → 108.2 |
| Native heap | 15.3 → 21.0 | 35.6 → 39.6 | 34.6 → 44.6 | 28.3 → 40.9 |

### Sustained scrolling, one process per build

PSS in MiB sampled after each pair of drags. The last sample adds 10 idle seconds.

| Metric | JVM control | Previous threaded GL | New GL | Native Vulkan |
|---|---:|---:|---:|---:|
| Before | 126.7 | 165.3 | 164.8 | 186.7 |
| 2 drags | 148.3 | 187.5 | 187.1 | 216.9 |
| 12 drags | 138.2 | 202.7 | 210.8 | 220.6 |
| 24 drags | 138.4 | 195.7 | 220.4 | 221.2 |
| Rested | 135.2 | 194.9 | 220.3 | 221.2 |
