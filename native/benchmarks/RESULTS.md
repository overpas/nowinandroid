# Now in Android benchmark results on the ARM64 emulator

[Pixel 9 comparison](PIXEL_9.md) · [Emulator measurements](MEASUREMENTS.md) · [How to reproduce](README.md) · [Build the app](../README.md)

On this ARM64 emulator the native app reached a populated feed sooner than the
original demo. **The default OpenGL build had no clear startup advantage over
the matched AndroidX build.** Both native renderers used more proportional
memory and made the APK substantially larger.

## What ran

The comparison uses the original `overpas/nowinandroid` demo at `2982e63c`, a
JVM control running the port's shared screens and data code, and two
Kotlin/Native builds. Native GL and native raster have identical `libnia.so`
and Android callback DEX hashes. The manifest selects the renderer.

The original has Room, DataStore, WorkManager and Hilt. The three port builds
parse the bundled JSON at process start and use SharedPreferences for user
state. The control uses AndroidX Compose UI 1.13.0, while the fork uses
1.11.0-rc01. The native builds link the local Compose Android Native
`0.0.0-android-native` distribution. The control helps separate app changes
from host differences, which include the runtime, rendering, platform APIs
and library versions.

The dedicated offline Android 16 emulator ran on the physical Mac with four
virtual CPUs, 1080 × 2400 pixels at 420 dpi and a 60 Hz display. OpenGL ES
was translated through ANGLE to **SwiftShader**, a software renderer.
The system used Skia GL for HWUI. All apps showed the offline image
placeholders. These results cannot predict the ranking on a hardware GPU
or with live image loading.

## Startup and memory

Each cell is the median of 24 force-stopped process launches. The table uses
Android's full display report, which includes each app's own readiness check.
The first row also clears the emulator's page cache before each launch.
Installed data was already prepared, so first-install database setup is excluded.

| Metric | Original fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| [Onboarding, cache cleared](results/cold.csv) (ms) | 439.0 | 300.0 | 376.5 | 424.0 |
| [Onboarding, cache retained](results/onboarding.csv) (ms) | 395.5 | 286.5 | 330.0 | 293.5 |
| [Returning feed, cache retained](results/returning.csv) (ms) | 403.0 | 345.0 | 320.0 | 275.5 |
| Returning feed PSS (MiB) | 61.1 | 38.7 | 70.1 | 67.9 |
| Returning feed RSS (MiB) | 214.6 | 174.4 | 200.8 | 198.6 |
| Base APK (MiB) | 4.42 | 1.83 | 32.80 | 32.80 |

Launch times varied substantially. Each round ran all four apps, and all
24 possible orders occurred once per scenario. For comparisons we take the
median of differences **within each round**. This can differ in size or
direction from subtracting the medians above. The ranges below are 95%
bootstrap intervals over rounds from this single emulator run.

* **Returning feed.** GL reported full display 50 ms sooner than the fork
  (23 to 105 ms sooner). Against the control, GL was 15 ms slower in the
  median paired round, with a range from 71 ms faster to 60 ms slower.
  Raster was 41.5 ms faster than the control (19 to 114 ms faster).
* **Onboarding.** With cached files GL was 45.5 ms faster than the fork
  (7 to 129 ms faster). Clearing the page cache removed the clear advantage.
  GL then measured 24 ms slower than the fork (36 ms faster to 107.5 ms
  slower) and 87.5 ms slower than the control (60 to 228 ms slower).
* **Memory.** Three seconds after the returning launch, GL used 8.9 MiB
  more PSS than the fork and 31.3 MiB more than the control. The order
  reverses against the fork for RSS. RSS counts each resident page in full,
  whereas PSS apportions shared pages across processes.
* **Size.** The uncompressed ARM64 native library alone is 32.66 MiB.
  The optional callbacks use 19,248 bytes of DEX before ZIP compression.
  APK size here is the installed base file size. Download size and total
  on-device storage can differ.

## Active scrolling

The short check includes **two trials per app on each screen**. Each trial
includes two drags in For you or six in Interests. Each cell shows the first
and second trial in order. These are SurfaceFlinger presentations per second
during the drags. Pauses and subsequent flings are excluded.

| Screen | Original fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| [For you](results/feed.csv) | 11.82 / 12.37 | 11.79 / 12.19 | 15.24 / 16.05 | 22.40 / 23.22 |
| [Interests](results/interests.csv) | 15.25 / 14.62 | 22.17 / 28.84 | 21.94 / 16.07 | 25.47 / 20.83 |

Direct raster posted the most frames in both For you trials. Its 95th
percentile gap between presentations was about 56 ms in each trial,
compared with 73 ms for native GL. In Interests, the JVM control and
raster each led once. The [per-trial measurements](MEASUREMENTS.md)
include first presentation after touch, frame gaps and process CPU costs.
The small sample and software rendering make this an exploratory comparison.

To shorten the session, the scroll run stopped after two complete For you
rounds and continued with the same prepared apps for two Interests rounds.
All completed traces are included. The first JVM control Interests run
finished with Android Auto at the top and Accessibility just off screen.
The final viewport check now accepts the second row. The original trace was
retained. The starting position and the measured gestures are unchanged.

## Input data

All four APKs contained the same 19 topics and 311 articles. Selecting
Headlines, UI and Compose yielded 131 articles in the port. The harness
checked the Pixel Watch headline on the feed and ensured that the returning
case had dismissed onboarding. Every build ran with full ART compilation
for its DEX code. See the [build inputs](results/builds.json),
[installed APK hashes and device](results/device.json) and
[benchmark protocol](README.md) for the scope and checks.
