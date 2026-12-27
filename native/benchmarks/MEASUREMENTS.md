## Measurements

Tables with more than two rounds show medians. Short checks show each trial.
Lower is better for all metrics except presented frames per second.
Differences are medians of within-round differences with a 95% bootstrap
interval in brackets. These can differ from subtraction of group medians.

| Installed base APK | Size (MiB) |
|---|---:|
| Fork | 4.42 |
| JVM control | 1.83 |
| Native GL | 32.80 |
| Native raster | 32.80 |

### Cold (24 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Initial display (ms) | 343.0 | 211.5 | 336.5 | 372.0 |
| Fully drawn (ms) | 439.0 | 300.0 | 376.5 | 424.0 |
| PSS (MiB) | 55.7 | 36.0 | 62.3 | 60.5 |
| RSS (MiB) | 208.5 | 170.3 | 192.8 | 190.9 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | +34.0 [-25.0, +130.0] | +142.0 [+120.0, +263.0] | -5.0 [-41.0, +234.0] | +143.0 [+116.0, +227.0] | -11.0 [-41.5, +30.0] |
| Fully drawn (ms) | +24.0 [-36.0, +107.5] | +87.5 [+60.0, +228.0] | -1.0 [-70.0, +195.0] | +65.0 [+43.0, +121.0] | -20.5 [-58.0, +22.0] |
| PSS (MiB) | +6.5 [+6.5, +6.6] | +26.3 [+26.3, +26.4] | +4.7 [+4.7, +4.8] | +24.6 [+24.5, +24.6] | -1.8 [-1.9, -1.7] |
| RSS (MiB) | -15.7 [-15.8, -15.6] | +22.4 [+22.3, +22.6] | -17.5 [-17.6, -17.4] | +20.6 [+20.5, +20.7] | -1.9 [-1.9, -1.7] |

### Onboarding (24 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Initial display (ms) | 319.5 | 192.0 | 265.5 | 254.5 |
| Fully drawn (ms) | 395.5 | 286.5 | 330.0 | 293.5 |
| PSS (MiB) | 55.8 | 36.0 | 62.8 | 60.8 |
| RSS (MiB) | 208.5 | 170.3 | 193.2 | 191.2 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | -32.5 [-85.0, -5.0] | +55.5 [+38.0, +176.0] | -71.0 [-110.0, -50.0] | +30.5 [+21.0, +141.0] | -34.5 [-60.5, -15.0] |
| Fully drawn (ms) | -45.5 [-129.0, -7.0] | +27.0 [-14.5, +119.0] | -98.0 [-156.0, -66.0] | -2.5 [-36.0, +94.0] | -45.5 [-83.0, -11.0] |
| PSS (MiB) | +6.9 [+6.9, +7.0] | +26.7 [+26.7, +26.9] | +5.0 [+5.0, +5.1] | +24.8 [+24.8, +25.0] | -1.9 [-2.1, -1.7] |
| RSS (MiB) | -15.3 [-15.3, -15.2] | +22.8 [+22.7, +23.0] | -17.3 [-17.3, -17.1] | +20.9 [+20.8, +21.1] | -1.9 [-2.1, -1.7] |

### Returning (24 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Initial display (ms) | 359.5 | 225.5 | 265.0 | 233.0 |
| Fully drawn (ms) | 403.0 | 345.0 | 320.0 | 275.5 |
| PSS (MiB) | 61.1 | 38.7 | 70.1 | 67.9 |
| RSS (MiB) | 214.6 | 174.4 | 200.8 | 198.6 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | -35.5 [-81.5, -14.0] | +72.5 [-6.0, +148.0] | -77.5 [-130.5, -58.0] | +22.0 [-1.0, +39.0] | -45.5 [-81.5, +18.0] |
| Fully drawn (ms) | -50.0 [-105.0, -23.0] | +15.0 [-71.0, +60.0] | -78.0 [-179.0, -62.0] | -41.5 [-114.0, -19.0] | -36.0 [-87.0, +6.0] |
| PSS (MiB) | +8.9 [+8.8, +9.0] | +31.3 [+31.2, +31.4] | +6.7 [+6.6, +6.8] | +29.1 [+29.0, +29.2] | -2.2 [-2.3, -2.0] |
| RSS (MiB) | -13.8 [-14.0, -13.8] | +26.4 [+26.3, +26.5] | -16.0 [-16.1, -16.0] | +24.2 [+24.1, +24.3] | -2.2 [-2.4, -2.0] |

### Feed (2 rounds)

Cells show individual trials in order. This short check is descriptive.

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Presented frames/s | 11.82 / 12.37 | 11.79 / 12.19 | 15.24 / 16.05 | 22.40 / 23.22 |
| First presentation after touch (ms) | 131.39 / 152.65 | 152.03 / 130.74 | 103.42 / 110.08 | 100.45 / 108.65 |
| Median frame gap (ms) | 71.20 / 70.51 | 56.52 / 74.07 | 54.29 / 54.10 | 37.34 / 33.92 |
| 95th percentile frame gap (ms) | 159.98 / 129.63 | 194.05 / 142.41 | 73.01 / 73.32 | 55.73 / 55.42 |
| App CPU (ms/s) | 676.04 / 531.55 | 659.25 / 707.85 | 801.16 / 751.04 | 779.67 / 744.83 |
| App CPU per presentation (ms) | 57.19 / 42.98 | 55.94 / 58.06 | 52.56 / 46.80 | 34.80 / 32.08 |

### Interests (2 rounds)

Cells show individual trials in order. This short check is descriptive.

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Presented frames/s | 15.25 / 14.62 | 22.17 / 28.84 | 21.94 / 16.07 | 25.47 / 20.83 |
| First presentation after touch (ms) | 103.44 / 95.01 | 105.13 / 94.12 | 95.34 / 115.55 | 77.88 / 103.91 |
| Median frame gap (ms) | 54.05 / 62.10 | 37.88 / 28.58 | 38.57 / 52.48 | 34.85 / 45.15 |
| 95th percentile frame gap (ms) | 116.23 / 141.23 | 84.88 / 63.30 | 60.68 / 72.14 | 53.29 / 59.68 |
| App CPU (ms/s) | 900.97 / 877.98 | 727.46 / 664.20 | 761.07 / 793.21 | 752.19 / 777.37 |
| App CPU per presentation (ms) | 59.09 / 60.04 | 32.81 / 23.03 | 34.68 / 49.35 | 29.53 / 37.33 |
