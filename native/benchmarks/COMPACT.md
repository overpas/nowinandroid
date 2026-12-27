# Now in Android on Pixel 9

**Keep GL as the default native renderer.** It cut the ARM64 APK from
34.46 to 27.09 MB and reduced median time to fully drawn from 190.5 to
174.5 ms. GL beat matched JVM on that signal in all eight primary rounds
and four of six repeat rounds. JVM still showed the first window sooner,
used less CPU and memory, and shipped a much smaller APK. Both apps
delivered about 55–56 frames per second during 60 Hz drags.

Vulkan saved CPU time per frame at the cost of higher memory use.
The optional compiler settings cut another 2.97 MB from GL and increased
CPU time on Interests. Both options remain available separately.

Use `NowInAndroid-native-arm64-compact.apk` for the native app and
`NowInAndroid-jvm-control.apk` for the comparison. Both run the same ported
screens, state model and demo data. The previous GL, Vulkan and size-focused
GL builds are variations of the native host.

[All measured values](results/compact/MEASUREMENTS.md) · [Build and rerun](README.md#comparing-the-new-native-builds) · [Package hashes](results/compact/packages.json)

## Launch and idle memory

Each [launch](results/compact/returning.csv) began in a fresh process,
returning to the subscribed feed with the filesystem cache intact.

| Median | Matched JVM | Previous GL | New GL | Vulkan |
|---|---:|---:|---:|---:|
| Initial display (ms) | **113.5** | 186.0 | 169.0 | 195.5 |
| Fully drawn (ms) | 184.0 | 190.5 | **174.5** | 200.0 |
| PSS at three seconds (MiB) | **132.4** | 164.5 | 164.5 | 187.9 |
| RSS at three seconds (MiB) | **237.9** | 264.4 | 264.3 | 287.6 |

Initial display is when Android reports the window displayed. Fully drawn
is the shared app's signal after the populated feed joins the composition.
The median gap between the two signals was 68 ms on JVM and 5 ms on new GL.
The signal does not tell us the exact time the populated frame reached the
screen.

The new GL build improved fully drawn time over the previous GL build in
seven of eight rounds. The paired median reduction was 23.0 ms (95% bootstrap
interval 8.0 to 25.0 ms). Against JVM the paired reduction was 10.0 ms
(6.0 to 15.0 ms). Its initial display still trailed JVM by a paired
51.5 ms (46.0 to 61.0 ms). The comparison measures the combined effect of
the changes, so it cannot attribute that gain to a single optimization.

The previous and new GL builds had the same median idle PSS.
The paired PSS excess over JVM was
32.4 MiB (32.0 to 41.0 MiB). Vulkan used an additional 22.4 MiB over new GL
(17.3 to 23.8 MiB). Its fully drawn times ranged from 164 to 257 ms. The
paired interval against GL included zero.

### What ran in parallel

Six [separate Perfetto launches](results/compact/launch-diagnostics.json)
enabled app tracing, three for each new renderer. On GL, EGL initialization
and system font discovery both ran off the UI thread. They overlapped for
19.9, 15.0 and 16.9 ms. Attaching the window overlapped the first UI
recording by about 2 ms in each case. Vulkan initialization overlapped
recording by 13.4 to 24.8 ms. The first Vulkan presentation call then
took 46.1 to 50.6 ms on the worker.

The file records the first occurrence of each section relative to the
first complete main thread slice in that process. These diagnostic traces
are excluded from the timed comparison. Overlap shows concurrency without
measuring how much time an individual change saved.

## Scrolling on Pixel 9

[Eight-round measurements and paired intervals](results/compact/MEASUREMENTS.md) · [Feed trials](results/compact/feed.csv) · [Interests trials](results/compact/interests.csv)

| Metric | Matched JVM | Previous GL | New GL | Vulkan |
|---|---:|---:|---:|---:|
| For you, frames/s | 56.0 | 55.5 | 55.5 | 55.7 |
| Interests, frames/s | 56.2 | 56.5 | 56.3 | 56.0 |
| For you, first presentation (ms) | 60.6 | 71.4 | 73.4 | 68.6 |
| Interests, first presentation (ms) | 62.8 | 55.3 | 54.9 | 57.5 |
| For you, app CPU per frame (ms) | 7.1 | 9.2 | 8.7 | 7.6 |
| Interests, app CPU per frame (ms) | 7.7 | 9.4 | 9.4 | 8.7 |
| For you, app CPU per second (ms) | 397.3 | 510.6 | 476.2 | 422.7 |
| Interests, app CPU per second (ms) | 435.8 | 528.9 | 529.9 | 487.6 |

**All four builds had a 16.7 ms median 95th-percentile frame gap on both
screens.** Delivered frames per second include the wait after touch down.
The gap metric starts with the first presentation, so a 60 Hz display can
have regular frame spacing and still deliver about 56 FPS during these short
drags. The intervals for each new renderer's FPS difference against the JVM
included zero on both screens.

**Vulkan reduced app CPU time** by 12% on the feed and 7% on Interests
relative to new GL, comparing unrounded group medians. The median paired
savings were 1.1 ms per feed frame (95% bootstrap interval 0.8 to 1.7 ms)
and 0.5 ms per Interests frame (0.1 to 0.9 ms). Vulkan still used 0.6 and
0.9 ms more app CPU per frame than JVM in the paired comparisons. The CPU
differences between the two GL versions were inconclusive. App CPU excludes
GPU work and system services. These measurements cannot establish a change
in energy use.

**Touch response depends on the screen.** The first feed presentation for
new GL lagged JVM by a paired median of 15.0 ms (0.7 to 29.0 ms). On
Interests, the point estimate favored GL by 7.0 ms, but the interval ran
from 9.0 ms earlier to 2.9 ms later. Both Vulkan intervals against JVM included
zero. This metric counts the first presentation of the app layer after DOWN.
A press effect or a frame already in flight can contribute to it.

### First response and frame spacing

The [individual drag timings](results/compact/response.csv) show that the GL
feed delay was already visible when the app produced its first buffer.
The following are medians of per-trial medians. Each event column has its
own timestamp relative to DOWN. The CPU figures count scheduled time on the
main thread between DOWN and the first buffer callback.

| For you (ms) | Matched JVM | Previous GL | New GL | Vulkan |
|---|---:|---:|---:|---:|
| First MOVE dispatched | 6.1 | 7.4 | 7.6 | 6.8 |
| First activity buffer available | 41.1 | 48.8 | 53.1 | 50.4 |
| Main thread CPU until that buffer | 8.8 | 21.7 | 21.0 | 21.1 |

For Interests, the JVM, previous GL, new GL and Vulkan builds reached their
first buffer at 41.0, 36.5, 38.7 and 38.6 ms respectively. Five of the 256
drags had a buffer before the first MOVE, including two of the 64 feed drags.
We kept all of them. The callbacks and presentations are separate observations.
They cannot identify the exact display frame produced by a given input event.

| [Gaps over 25 ms](results/compact/pacing.csv) | Matched JVM | Previous GL | New GL | Vulkan |
|---|---:|---:|---:|---:|
| For you | 4/750 (0.53%) | 0/747 (0%) | 0/741 (0%) | 0/749 (0%) |
| Interests | 1/2,259 (0.04%) | 13/2,262 (0.57%) | 11/2,264 (0.49%) | 18/2,255 (0.80%) |

The threshold sits between one and two refresh periods. The observed
display periods ranged from 16.58 to 16.67 ms. We pooled consecutive gaps
inside each drag, excluding pauses and flings. Even with equal 95th-percentile
values, the longer gaps were more frequent for native rendering on Interests.

[Thread measurements](results/compact/threads.csv) show different patterns
by screen. On the feed, the largest CPU difference between GL and Vulkan
was on the main thread (4.04 vs 3.10 ms per presentation). On Interests, it
was on the render worker (3.07 vs 2.36 ms). Each median is computed
independently. Scheduling and CPU frequency can affect these numbers.

### Where the feed still costs CPU

The main thread used more CPU before the first feed buffer on new GL
than on JVM in every round of both experiments. The median paired excess
was **12.4 ms per drag** in the first run and **12.6 ms** in the
[repeat](results/compact/size-options/MEASUREMENTS.md). Vulkan had a
similar 12.3 ms excess in the first run. A renderer change alone did
little for this part of the gesture.

After the first buffer of each feed drag, new GL still spent an extra
54.6 ms of main thread CPU per second of dragging in the first run
(95% interval 19.7 to 72.0) and 46.7 ms in the repeat (18.7 to 77.6).
Vulkan came closer to JVM in the first run, with a paired excess of
9.3 ms/s (−6.4 to 48.9). A useful next profile would separate input
handling, composition, layout and drawing on that thread. The scheduling
data here cannot distinguish those operations.

## Memory while scrolling

In a [separate rotation](results/compact/memory-check.csv), each build had
four visits, one in each position. The two values in each cell are medians
before and one second after two opposing drags of the returning feed.

| MiB | Matched JVM | Previous GL | New GL | Vulkan |
|---|---:|---:|---:|---:|
| Process PSS | 131.6 → 153.2 | 165.0 → 190.2 | 163.8 → 194.2 | 186.7 → 217.0 |
| Graphics | 75.1 → 86.6 | 68.2 → 80.9 | 68.2 → 81.2 | 97.7 → 108.2 |
| Native heap | 15.3 → 21.0 | 35.6 → 39.6 | 34.6 → 44.6 | 28.3 → 40.9 |

Vulkan's median graphics allocation was 29.5 MiB above GL before the drags
and 27.0 MiB above it afterwards. The Vulkan native heap was smaller. Overall,
the extra PSS puts a cost on Vulkan's lower CPU time. GL's largest difference
from JVM among these categories was the native heap.

### Repeated drags in a single process

This [longer sequence](results/compact/memory-sequence.csv) used one process
per build, in Vulkan, new GL, previous GL, JVM order. We sampled PSS after
each pair of drags and after an additional ten seconds at rest.

| Process PSS (MiB) | Matched JVM | Previous GL | New GL | Vulkan |
|---|---:|---:|---:|---:|
| Before | 126.7 | 165.3 | 164.8 | 186.7 |
| After 2 drags | 148.3 | 187.5 | 187.1 | 216.9 |
| After 12 drags | 138.2 | 202.7 | 210.8 | 220.6 |
| After 24 drags | 138.4 | 195.7 | 220.4 | 221.2 |
| After resting | 135.2 | 194.9 | 220.3 | 221.2 |

The gap between GL and Vulkan narrowed as the GL process grew. In the
last sample, GL used 89.6 MiB for graphics and 57.3 MiB for its native
heap, compared with 108.2 and 42.8 MiB for Vulkan. A single sequence
cannot establish whether allocations are retained across longer sessions.

### Did the 25 MiB difference between GL builds repeat?

**No.** We [repeated both orders](results/compact/gl-memory/MEASUREMENTS.md)
with the same APKs. Each visit started a fresh process, ran 24 drags and
rested for ten seconds. The table includes the first run so that the
unusually high reading remains visible.

| PSS after rest (MiB) | First run | Previous GL first | New GL first | Median |
|---|---:|---:|---:|---:|
| Previous GL | 194.9 | 197.2 | 197.7 | 197.2 |
| New GL | 220.3 | 192.9 | 192.8 | 192.9 |

Both builds began near 155 MiB in the repeats, about 10 MiB below their
original starting levels. The gap changed direction in both repeats. Three
observations per build are too few to claim a reliable difference in
longer-term memory use. The gap to JVM at launch was consistent in both
timed experiments.

## How much does the smaller build cost?

The [second run](results/compact/size-options/MEASUREMENTS.md) rotated the
matched JVM app, the same default GL build and GL with `-Pcompact=true`
through all six possible orders. The two native builds use the same renderer
and reduced ICU data. The compiler options alone reduce the APK from
27.09 to 24.12 MB.

| Median | Matched JVM | Default GL | GL with size options |
|---|---:|---:|---:|
| Initial display (ms) | 111.5 | 170.0 | 181.0 |
| Fully drawn (ms) | 184.0 | 175.0 | 186.5 |
| PSS at three seconds (MiB) | 123.2 | 151.5 | 149.0 |
| For you, frames/s | 56.4 | 55.2 | 54.9 |
| Interests, frames/s | 56.1 | 56.0 | 56.0 |
| For you, app CPU per frame (ms) | 6.9 | 8.7 | 8.9 |
| Interests, app CPU per frame (ms) | 7.8 | 9.0 | 9.8 |

**The smaller build costs CPU on Interests.** Its paired median increase
over default GL was 1.0 ms per frame (95% interval 0.3 to 1.3 ms).
The feed difference was 0.2 ms (−0.7 to 1.8 ms). Each native build had
two gaps over 25 ms on the feed. All three builds had a median 95th-percentile
frame gap of 16.8 ms on both screens. The paired intervals for changes in
startup time and PSS between GL variants included zero.

**The second run also checks repeatability.** Default GL reached fully
drawn before JVM in four of six rounds. Its paired advantage was 7 ms
(−14 to 19 ms). The group medians were close to those in the first run,
but a launch advantage was less consistent. Default GL delivered 1.1
fewer frames per second on the feed than JVM in the paired comparison
(0.9 to 1.6 fewer). Its first feed presentation lagged by 11.2 ms
(5.2 to 20.9 ms). Memory readings fell across all builds between runs,
so each comparison uses its own control.

All [54 timed visits](results/compact/size-options/environment.csv)
reported thermal status 0. Battery temperature ranged from 30.5 to 31.2 °C.

## Signed ARM64 APKs

These are build measurements. One MB is 1,000,000 bytes. The reference is the
previous threaded GL release from the [Pixel 9 renderer study](PIXEL_9_OPTIMIZED.md).

| Build | APK bytes | APK MB | Change from previous GL | Native library bytes |
|---|---:|---:|---:|---:|
| Matched JVM | 1,922,691 | 1.92 | | |
| Previous threaded GL | 34,459,101 | 34.46 | | 34,313,448 |
| **New GL, default** | **27,090,077** | **27.09** | **−21.4%** | **26,944,424** |
| New GL with size options | 24,122,205 | 24.12 | −30.0% | 23,976,552 |
| New Vulkan | 27,548,389 | 27.55 | −20.1% | 27,402,736 |

[Package identities, SHA-256 hashes and ELF section sizes](results/compact/packages.json)
include the separate raster check and the two universal builds. Both universal
APKs contain the exact ARM64 library from their corresponding single-ABI APK.

## Where the bytes went

The pinned Skia distribution bundles 9,334,160 bytes of ICU data. Skiko now
retains 1,955,904 bytes for text layout and Unicode operations. It preserves
all break rules and dictionaries in the original package, including locale
overrides. It drops resources such as currency, time zones, collations and legacy
encodings. This accounts for 7,378,256 bytes of savings. Other code and alignment
changes leave a net reduction of 7,369,024 bytes in the default APK.

The native library still accounts for 99.5% of the new GL package. Its executable
code alone is 17.38 MB. The optional `-Pcompact=true` compiler settings
(`smallBinary` and `latin1Strings`) save another 2,967,872 bytes, predominantly in
the code and relocated read-only data sections. Enabling these options is a
separate choice from using the new ICU package.

### What fills the executable code

The default GL APK ships a complete native UI and rendering stack. The JVM
control uses the Android framework's renderer. Just the native functions
named under Compose account for about eleven times the code named under
Now in Android. The difference is much larger than the demo content.

| ARM64 `.text` in MB | New GL | GL with size options | Vulkan |
|---|---:|---:|---:|
| Kotlin functions under `androidx.compose` | 7.73 | 5.88 | 7.73 |
| Kotlin functions under the app package | 0.70 | 0.56 | 0.70 |
| Other Kotlin functions | 1.95 | 1.52 | 1.95 |
| Other named code, including C and C++ | 6.87 | 6.84 | 7.23 |
| Unattributed bytes and padding | 0.13 | 0.14 | 0.13 |
| **Executable code** | **17.38** | **14.95** | **17.74** |

[Exact counts](results/compact/code-size.json) come from matching each APK's
`.text` section byte for byte against its unstripped library. The
[analyzer](code_size.py) counts identical address ranges once. Inlined
instructions belong to the enclosing symbol. These figures describe where
the code landed and cannot predict how many bytes removing a library would
save. The remainder of the APK includes data, relocations, unwind tables,
Android resources, the services adapter and the demo fixtures.

Removing the Android services adapter saves **57 bytes** in either native
renderer with this packaging. Its DEX compresses to 8,857 bytes. Both with
and without it, the native library starts at offset 16,384. Padding takes up
the newly available space. These checks use the optional DEX-free release
builds. All phone measurements retain the adapter.

## Startup and drawing

* The renderer prepares EGL on the worker while Compose constructs the activity
  and scene. It waits for the native window before connecting the surface.
  The first synchronous redraw still waits for presentation submission.
* System font discovery starts on a background dispatcher. Window size, focus
  and content changes share one inset query before drawing. The content check
  and fully drawn signal in the demo are unchanged.
* `-Pvulkan=true` links the optional Ganesh Vulkan renderer. It adds 458,312 bytes
  over the current GL APK. A failed Vulkan frame can be replayed on EGL and a
  failed EGL frame on raster. The GL-only binary contains no Vulkan loader path.
  The benchmark rejects fallback as a Vulkan result.

## How to read the results

The [phone](results/compact/device.json) was a Pixel 9 running Android 17
(API 37), with Tensor G4, Mali-G715, 1080 × 2424 pixels at 420 dpi, 60 Hz
and 1× animation scale. The measurements were made on 26 December 2026.
[All 96 timed checks](results/compact/environment.csv) reported thermal
status 0 with Battery Saver off. Battery temperature ranged from 30.3 to
31.3 °C. The test left refresh, power, rotation and network settings unchanged.
[Reproduction commands](README.md#comparing-the-new-native-builds) and the
[measurement definitions](README.md#active-scrolling) are included.

* **Two app hosts.** The control runs the same ported UI and data on
  AndroidX Compose and HWUI. GL and Vulkan run that UI on Kotlin/Native
  with Skiko in NativeActivity. The earlier GL renderer is included to
  isolate this update. Its APK and the JVM APK match the
  [previous Pixel 9 run](results/pixel-9-optimized/device.json) by SHA-256.
  The stock fork and the CPU rasterizer appear in the
  [original comparison](PIXEL_9.md). All new timings use the bundled demo
  catalog with the same three topics and first article. Both apps can
  load remote images on the phone's existing network. The test did not
  control those requests or measure production sync.
* **Order and state.** Each of the eight rounds included all four builds.
  Within each block of four, every build occupied each position once and
  followed every other build once. Native revisions replaced the same
  package after hash checks. Each visit compiled ART code in speed mode and
  verified the expected content before measurement. The second experiment
  tested all six permutations of three builds. It has a separate control.
* **Scrolling.** Each trial warmed the list, returned to the top and
  measured two 850 ms drags on For you or six on Interests. We counted
  distinct SurfaceFlinger presentations of the activity layer while the
  finger was down. The main run covered 64 traces, 256 drags and 12,283
  presentations. The Vulkan process had to log a successful presentation
  and no fallback. Its traces also had to show native worker buffer
  submissions outside EGL. All timed traces used system tracing without
  app instrumentation.
* **Launch.** Each trial force-stopped the app and launched the returning
  feed in a new process with cached files. Initial display uses Android's
  `TotalTime`. Fully drawn uses the [shared app signal](../shared/src/commonMain/kotlin/NiaApp.kt)
  after composition of the populated feed and a frame callback. The harness
  then checked content. The signal can precede presentation on screen.
  The tests exclude first-install costs and cache-cleared starts.
* **Memory.** Android's `dumpsys meminfo` supplied process PSS and RSS three
  seconds after the launch command returned. PSS apportions shared pages and
  RSS counts them in full. Separate scroll visits sampled total PSS,
  graphics and native heap. Each category has its own median.
* **Uncertainty.** Tables report medians across trials unless otherwise
  specified. The paired estimates use the median of within-round differences,
  which can differ from the difference between two group medians. The
  intervals resample whole rounds 10,000 times with replacement and take
  the 2.5th and 97.5th percentiles. They describe variation on this phone.
  Small effects need confirmation on other devices and refresh rates.

## Verification

* All four ABI variants of GL and Vulkan passed signing, ZIP alignment,
  16 KiB ELF alignment, API 24 import and fixture checks. The direct raster
  build shares the GL library. A clean checkout reproduced all 39 archive
  entries in each native renderer and all 121 in the JVM control. Re-signing
  changed bytes inside the APK signing blocks.
* All eight JVM data tests and 32 offline benchmark tests passed. Replay of
  all 100 new scrolling traces reproduced the trial metrics and thread and
  frame gap tables. The two comparisons covered 150 timed visits and 400
  drags. The 36 traces from the previous renderer study and the original
  32 Pixel traces also reproduced their saved values.
* We compared two settled screenshots per screen and build, excluding the
  system bars. Both new GL builds matched the previous GL build pixel for
  pixel on the feed and Interests. Vulkan matched Interests exactly. On the
  feed, 113 of 2,332,800 pixels differed, by at most one channel level out
  of 255. This checks static content on a 1080 × 2160 crop.
* Independent host checks verified the reduced ICU package against the original
  for 600 locale configurations, 4,200 locale operations and character properties
  across every Unicode scalar value. The accompanying framework bundle contains
  the verification programs.
* Two headless Vulkan drivers passed synchronization validation. Each rendered
  180 stress frames with text, images, clipping and alpha layers. The maximum
  mean absolute channel difference from CPU raster was 0.143 or less on a 0–255
  scale. Each driver also recovered from six injected out-of-date events and
  returned the fallback signal on three simulated surface losses.
* The default GL, smaller GL and Vulkan APKs passed onboarding, bookmark
  undo, topic follow and back navigation, restoration after background
  eviction, theme preferences, licenses, keyboard search, recent queries
  and saved state after a fresh process launch. These used the Android
  services adapter and stayed in portrait.
* A separate two-drag feed check verified the direct raster path on
  the phone. It produced 38 frames. This single diagnostic has no weight
  in the timing tables.
* The [device test results and verification record](results/compact/verification.json)
  cover **686 passing ARM64 tests** on the Pixel 9. These include 254 Compose
  UI tests, 414 Skiko core tests, 10 Skiko platform tests and 8 app data
  tests. The same five Skiko cases were skipped as in the previous release.
  Both new text tests passed, covering emoji and combining characters,
  Chinese and Thai word boundaries, locale overrides and fallback rules.
