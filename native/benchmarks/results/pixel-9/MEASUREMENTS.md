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

### Cold (8 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Initial display (ms) | 243.5 | 161.0 | 365.0 | 331.5 |
| Fully drawn (ms) | 663.0 | 261.5 | 378.5 | 368.5 |
| PSS (MiB) | 148.2 | 112.1 | 139.1 | 64.9 |
| RSS (MiB) | 260.6 | 217.9 | 238.7 | 157.6 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | +122.0 [+112.0, +133.0] | +203.5 [+193.0, +214.0] | +84.0 [+76.0, +106.0] | +175.0 [+161.0, +191.0] | -29.0 [-67.0, -19.0] |
| Fully drawn (ms) | -290.0 [-310.0, -257.0] | +118.0 [+103.0, +128.0] | -293.0 [-332.0, -264.0] | +111.5 [+87.0, +130.0] | -6.5 [-42.0, +6.0] |
| PSS (MiB) | -8.9 [-11.0, -1.8] | +31.2 [+25.0, +38.1] | -83.3 [-84.4, -83.0] | -47.0 [-48.7, -45.7] | -77.7 [-82.0, -72.4] |
| RSS (MiB) | -22.0 [-24.1, -15.0] | +25.0 [+18.8, +31.8] | -103.5 [-104.5, -103.1] | -60.4 [-61.6, -58.8] | -84.6 [-89.2, -79.8] |

### Onboarding (8 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Initial display (ms) | 178.0 | 123.0 | 168.0 | 168.5 |
| Fully drawn (ms) | 584.5 | 187.0 | 175.5 | 199.5 |
| PSS (MiB) | 152.5 | 114.8 | 138.1 | 57.3 |
| RSS (MiB) | 266.5 | 222.0 | 238.9 | 151.0 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | -11.0 [-36.0, +2.0] | +50.5 [+33.0, +59.0] | -8.5 [-28.0, +1.0] | +52.5 [+35.0, +61.0] | +7.0 [-4.0, +9.5] |
| Fully drawn (ms) | -403.5 [-446.0, -328.0] | -10.5 [-25.0, -1.5] | -386.0 [-415.0, -304.0] | +16.0 [+2.0, +25.0] | +30.5 [+19.0, +33.5] |
| PSS (MiB) | -14.1 [-27.7, -12.8] | +22.9 [+11.2, +26.6] | -95.0 [-95.4, -94.2] | -57.2 [-58.2, -54.7] | -78.5 [-82.0, -67.2] |
| RSS (MiB) | -27.0 [-40.7, -25.7] | +16.7 [+5.0, +20.6] | -115.1 [-115.7, -114.2] | -70.4 [-71.5, -68.1] | -85.7 [-89.1, -74.3] |

### Returning (8 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Initial display (ms) | 169.5 | 115.5 | 181.5 | 190.0 |
| Fully drawn (ms) | 608.5 | 184.0 | 187.5 | 221.0 |
| PSS (MiB) | 185.9 | 125.9 | 149.0 | 64.7 |
| RSS (MiB) | 302.2 | 234.2 | 250.8 | 159.4 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Initial display (ms) | +9.5 [+4.0, +21.0] | +64.5 [+58.0, +72.0] | +15.5 [+11.0, +22.0] | +72.5 [+60.5, +89.0] | +8.5 [-1.5, +13.0] |
| Fully drawn (ms) | -416.0 [-462.0, -406.0] | +2.5 [-7.0, +16.0] | -391.0 [-421.0, -377.0] | +39.0 [+20.0, +53.0] | +29.5 [+21.0, +37.0] |
| PSS (MiB) | -37.1 [-53.2, -35.8] | +23.1 [+4.1, +29.6] | -121.2 [-121.3, -120.5] | -61.2 [-64.0, -59.5] | -84.2 [-85.4, -68.1] |
| RSS (MiB) | -51.6 [-67.7, -50.2] | +16.8 [-2.2, +23.2] | -142.8 [-142.9, -142.1] | -74.7 [-77.4, -73.0] | -91.3 [-92.5, -75.2] |

### Feed (4 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Presented frames/s | 56.4 | 56.3 | 47.7 | 18.0 |
| First presentation after touch (ms) | 56.6 | 61.8 | 95.2 | 147.3 |
| Median frame gap (ms) | 16.6 | 16.6 | 16.6 | 49.9 |
| 95th percentile frame gap (ms) | 16.7 | 16.7 | 33.2 | 66.5 |
| App CPU (ms/s) | 439.5 | 413.1 | 661.1 | 829.3 |
| App CPU per presentation (ms) | 7.8 | 7.3 | 13.9 | 46.1 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Presented frames/s | -9.0 [-9.4, -7.7] | -8.5 [-9.5, -8.0] | -38.8 [-40.1, -36.6] | -38.6 [-40.3, -36.1] | -29.8 [-32.3, -27.2] |
| First presentation after touch (ms) | +39.3 [+29.4, +50.6] | +34.5 [+32.3, +40.9] | +87.5 [+84.5, +94.6] | +87.7 [+73.5, +88.8] | +50.2 [+38.6, +56.5] |
| Median frame gap (ms) | +0.0 [+0.0, +0.0] | +0.0 [-0.0, +0.0] | +33.3 [+33.2, +33.3] | +33.2 [+33.2, +33.3] | +33.2 [+33.2, +33.3] |
| 95th percentile frame gap (ms) | +16.5 [+16.5, +16.6] | +16.5 [+16.5, +16.6] | +49.8 [+49.8, +49.9] | +49.9 [+49.8, +49.9] | +33.3 [+33.3, +33.3] |
| App CPU (ms/s) | +220.1 [+205.7, +235.2] | +247.4 [+217.8, +277.4] | +387.7 [+366.4, +418.0] | +419.1 [+379.5, +450.9] | +167.3 [+135.0, +209.1] |
| App CPU per presentation (ms) | +6.0 [+5.7, +6.5] | +6.7 [+5.9, +6.9] | +38.4 [+36.3, +41.9] | +38.6 [+36.8, +42.7] | +32.3 [+30.2, +35.9] |

### Interests (4 rounds)

| Metric | Fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Presented frames/s | 56.5 | 56.2 | 50.5 | 21.0 |
| First presentation after touch (ms) | 60.7 | 62.1 | 54.9 | 129.7 |
| Median frame gap (ms) | 16.6 | 16.6 | 16.6 | 33.3 |
| 95th percentile frame gap (ms) | 16.7 | 16.7 | 33.3 | 50.0 |
| App CPU (ms/s) | 480.8 | 436.4 | 691.1 | 843.6 |
| App CPU per presentation (ms) | 8.5 | 7.8 | 13.6 | 40.1 |

| Metric | Native GL − Fork | Native GL − JVM control | Native raster − Fork | Native raster − JVM control | Native raster − Native GL |
|---|---:|---:|---:|---:|---:|
| Presented frames/s | -6.1 [-7.6, -5.2] | -5.7 [-7.5, -4.7] | -35.4 [-35.8, -34.9] | -35.2 [-35.6, -34.1] | -28.9 [-30.6, -28.1] |
| First presentation after touch (ms) | -5.8 [-23.8, +5.8] | -7.2 [-26.9, +1.1] | +67.1 [+63.8, +81.0] | +65.7 [+60.7, +76.3] | +79.3 [+62.4, +87.6] |
| Median frame gap (ms) | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +16.7 [+16.6, +33.1] | +16.7 [+16.6, +33.1] | +16.7 [+16.6, +33.1] |
| 95th percentile frame gap (ms) | +16.6 [+16.5, +16.6] | +16.6 [+16.5, +16.6] | +33.3 [+33.2, +49.8] | +33.3 [+33.2, +49.8] | +16.8 [+16.7, +33.2] |
| App CPU (ms/s) | +208.3 [+160.7, +223.9] | +249.9 [+206.2, +257.7] | +366.5 [+341.4, +386.9] | +402.3 [+395.4, +423.7] | +152.4 [+137.7, +217.5] |
| App CPU per presentation (ms) | +5.1 [+4.3, +5.7] | +5.7 [+5.0, +6.5] | +31.6 [+30.8, +31.9] | +32.2 [+31.5, +32.6] | +26.5 [+26.1, +26.6] |
