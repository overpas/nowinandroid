# Closing the Pixel 9 scrolling gap

The updated Kotlin/Native build delivered **55.4 FPS on For you and 56.1 FPS on Interests**. The matched JVM build reached 56.0 and 56.4 FPS on the same phone. Both recorded 16.7 ms at the 95th percentile. The update cut native CPU time per presentation by **36% on For you and 34% on Interests** compared with the previous GL build. Matched JVM still used less CPU.

[All medians and paired intervals](results/pixel-9-optimized/MEASUREMENTS.md) · [Reproduce the comparison](README.md#comparing-gl-revisions) · [Earlier Pixel 9 results](PIXEL_9.md)

## Scrolling

This run compares two revisions of one native GL renderer with the same JVM control. All numbers below come from the new six-round comparison. Only the native Compose and Skiko libraries changed between the GL builds.

| [For you](results/pixel-9-optimized/feed.csv) | Previous GL | Updated GL | Matched JVM |
|---|---:|---:|---:|
| Frames presented per second | 48.4 | 55.4 | 56.0 |
| First presentation after touch (ms) | 82.8 | 74.4 | 66.4 |
| 95th percentile gap (ms) | 33.2 | 16.7 | 16.7 |
| Gaps over 25 ms | 59/492 (11.99%) | 1/557 (0.18%) | 0/563 (0%) |
| App CPU per presentation (ms) | 13.7 | 8.7 | 7.0 |
| App CPU per second of dragging (ms) | 669.2 | 486.8 | 388.4 |

| [Interests](results/pixel-9-optimized/interests.csv) | Previous GL | Updated GL | Matched JVM |
|---|---:|---:|---:|
| Frames presented per second | 49.1 | 56.1 | 56.4 |
| First presentation after touch (ms) | 55.4 | 58.8 | 59.6 |
| 95th percentile gap (ms) | 33.3 | 16.7 | 16.7 |
| Gaps over 25 ms | 195/1,489 (13.10%) | 11/1,697 (0.65%) | 1/1,696 (0.06%) |
| App CPU per presentation (ms) | 14.1 | 9.3 | 8.0 |
| App CPU per second of dragging (ms) | 686.3 | 523.1 | 449.4 |

**Frame spacing was the largest improvement.** The previous native renderer regularly took two refresh periods between presentations. [Gaps over 25 ms](results/pixel-9-optimized/pacing.csv) fell below 1% on both screens, though the JVM still had fewer. All measured display periods fell between 16.59 and 16.67 ms.

Relative to previous GL, the median within-round gain was 6.8 FPS on For you (95% bootstrap interval +4.7 to +7.5) and 6.7 FPS on Interests (+4.9 to +9.0). Against the JVM, the feed remained 0.8 FPS slower (0.2 to 1.3 slower). The Interests difference was small enough that the interval included zero.

**First presentation remains a separate issue.** Compared with the JVM, updated GL took 11.2 ms longer in the paired feed trials (2.2 to 14.9 ms longer). Compared with previous GL, the paired intervals spanned improvements and regressions on both screens. The data supports an improvement in pacing once movement is visible.

## Where the CPU time went

| [CPU ms per presentation](results/pixel-9-optimized/threads.csv) | Previous GL | Updated GL | Matched JVM |
|---|---:|---:|---:|
| For you, main thread | 11.17 | 3.29 | 2.79 |
| For you, render worker | 0.00 | 3.53 | 2.17 |
| For you, other app threads | 2.53 | 2.12 | 1.91 |
| Interests, main thread | 11.55 | 4.12 | 3.74 |
| Interests, render worker | 0.00 | 3.03 | 2.60 |
| Interests, other app threads | 2.46 | 2.05 | 1.59 |

With the three changes enabled, main-thread CPU per frame fell by about 71% on For you and 64% on Interests. **Total** app CPU per second of dragging also declined by 27% and 24%, even while more frames reached the display. The largest remaining per-thread gap on the feed is on the GL worker. On Interests the gap is spread across the process. The paired total CPU differences against JVM were +2.1 and +1.2 ms per frame.

## Launch time, memory and size

| [Returning feed](results/pixel-9-optimized/returning.csv) | Previous GL | Updated GL | Matched JVM |
|---|---:|---:|---:|
| Initial display (ms) | 182.5 | 184.5 | 116.0 |
| Fully drawn (ms) | 188.5 | 190.0 | 185.5 |
| Process PSS (MiB) | 152.9 | 153.3 | 130.2 |
| Process RSS (MiB) | 252.8 | 253.4 | 235.9 |
| Installed base APK (MiB) | 32.80 | 32.86 | 1.83 |

The three changes left native launch time and idle memory close to their previous values. The paired initial display lag against the JVM was 65.5 ms, while the full-display difference was 2.5 ms (95% interval −7.5 to +23.5). Native still used about 23 MiB more PSS than matched JVM. These are returning-feed launches, each in a new process with cached files. They give no evidence about a cache-cleared launch.

The ARM64 APK grew by 63,296 bytes (0.18%). The [package hashes](results/pixel-9-optimized/device.json) show identical DEX files for both GL versions. The uncompressed `libnia.so` accounts for 34,313,448 bytes, or 99.58% of the updated APK. It includes the Kotlin/Native runtime, Compose, Skiko and Skia along with the app. The library accounts for all 63,296 additional bytes. No size optimization was attempted in this pass.

### Memory after scrolling

A [separate check](results/pixel-9-optimized/memory-check.csv) rotated the three builds through each position once. Each visit started a new process and verified the returning feed. The two values in each cell show median MiB three seconds after content verification and one second after two opposing 850 ms swipes.

| Category | Previous GL | Updated GL | Matched JVM |
|---|---:|---:|---:|
| Total PSS | 153.2 → 182.8 | 154.2 → 190.3 | 126.4 → 139.5 |
| Graphics | 68.3 → 80.7 | 68.3 → 81.6 | 71.0 → 77.3 |
| Native heap | 32.7 → 37.1 | 32.7 → 50.0 | 15.4 → 19.3 |

The post-scroll median was **7.5 MiB higher for updated GL** than previous GL. The largest category difference was in the native heap. Updated GL used more PSS in two visits and less in the third. Three visits give a rough indication of the cost. The categories are independently aggregated, and neither their medians nor their changes need to sum to total PSS.

### Sustained scrolling

To check whether memory kept growing, I repeated the same pair of feed swipes 12 times in one process per build. Each [sequence](results/pixel-9-optimized/memory-sequence.csv) contains a starting sample, one sample after each pair and a final sample ten seconds later. This is a single exploratory run in updated GL, previous GL, JVM order.

| Process PSS (MiB) | Previous GL | Updated GL | Matched JVM |
|---|---:|---:|---:|
| Before swipes | 157.8 | 166.7 | 126.5 |
| After 12 swipes | 230.5 | 207.8 | 134.5 |
| After 24 swipes | 232.3 | 207.5 | 134.5 |
| After the additional idle period | 227.8 | 199.3 | 131.3 |

Updated GL stayed between 199.1 and 207.8 MiB from swipe 12 through swipe 24. It ended below previous GL in this run, reversing the ordering in the short check. The clear result across the checks is that both native builds used more memory than the matched JVM. A longer soak test across several processes would be needed to assess retention over time.

## What changed in the libraries

1. **Frame timing and input.** Skiko exposes Android's monotonic frame time and preferred deadline. Compose prioritizes frame work over speculative list prefetch, checks for batched motion before drawing, and stops polling when movement ends. An input poll alone does not force a redraw.
2. **Recorded drawing.** Stable child pictures remain reusable while a rapidly changing parent defers its next snapshot. Autofill avoids a merged tree walk when there are no candidate fields. Focus and edits are handled on the next frame. Geometry updates can be coalesced for 100 ms.
3. **Threaded GL.** The looper records immutable pictures. A dedicated EGL thread replays and submits them. It accepts one pending picture while drawing and releases a superseded one. A synchronous NativeActivity redraw waits for submission. The EGL owner shuts down before the window is released. Failed GL initialization or submission can fall back to raster.

On a phone with frame timeline and performance hint support, Skiko reports elapsed work for the UI and GL threads with a target of 75% of the frame budget. Two separate [instrumented captures](results/pixel-9-optimized/verification.json) of the measured APK recorded 171 successful reports on For you and 498 on Interests, all targeting 12.45 ms. Those counts include flings outside active drags. The 36 scored traces used system tracing without app instrumentation. Android may select different cores or frequencies in response to hints. CPU time does **not** establish an energy saving.

An experimental cache of GPU textures increased graphics memory in development, so it was removed. The release reuses drawing commands. This comparison measures the combined changes. It cannot isolate the contribution of each one.

## How to read this comparison

* Measured on 25 December 2026 local time on a [Pixel 9](results/pixel-9-optimized/device.json) running Android 17, API 37, with Tensor G4 and Mali-G715. Portrait resolution was 1080 × 2424 at 420 dpi with animation scale 1×. The existing refresh, power and network settings were left in place. [All 54 checks](results/pixel-9-optimized/environment.csv) reported thermal status 0. Battery temperature ranged from 28.8 to 30.3 °C. Battery Saver was off.
* Each scenario covered all six possible orders once. Both GL builds use the same package name, signing key, DEX and app source. Installing with replacement kept the selections intact. The control runs the same screens, local data and state model on AndroidX Compose and HWUI. The [earlier four-app comparison](PIXEL_9.md) includes the original fork and software raster.
* Each visit requested ART speed compilation and primed the app, then started a fresh process for each trial. Seeding selected Headlines, UI and Compose. The runner checked the first story, warmed the list and verified the top item. Scrolling used two 850 ms swipes on For you and six on Interests. Each swipe ran between 74% and 28% of the display height.
* [Perfetto analysis](scroll.py) matches an app layer buffer to a SurfaceFlinger commit and a completed display presentation. It counts only frames from InputDispatcher DOWN until UP, excluding flings and gaps between gestures. The rate includes the wait for the first presentation. That first presentation may contain an earlier update, so the metric gives an approximation of touch response. A separate thread check rejects a missing, mixed or unexpected rendering path.
* The 95th percentile is computed within each trial using consecutive presentations from the same drag. Tables report the median across trials. The share of gaps over 25 ms pools all measured gaps. At 60 Hz this threshold lies between one and two refresh periods. It is independent of the AndroidX jank classification.
* App CPU totals use scheduler time across all process threads during the active drags. They exclude work on the GPU and in other processes. The worker category covers Skiko's EGL worker or the JVM host's HWUI RenderThread. The earlier GL build drew and swapped on its main thread. Other app threads include driver helpers, Binder and GC. Each thread median is calculated separately.
* The returning feed has onboarding dismissed and the first article loaded. Each launch starts a fresh process with the filesystem cache intact. Initial display comes from Android's launch result. Fully drawn uses the [shared app's readiness signal](../shared/src/commonMain/kotlin/NiaApp.kt), followed by a content check. It can precede physical presentation of the loaded frame, especially with asynchronous rendering. PSS and RSS are sampled three seconds after the launch command returns. PSS apportions shared pages. RSS counts resident pages in full.
* This is a single device with six trials per build and scenario. [Paired estimates](results/pixel-9-optimized/MEASUREMENTS.md) resample whole rounds with replacement 10,000 times. Small differences need confirmation on more devices and at other refresh rates. The raw system traces are retained in the local build directory and excluded from the distribution.

## Verification

* [Build and device checks](results/pixel-9-optimized/verification.json) cover the same updated ARM64 library in the GL, software and four-ABI APKs. The verifier checked signatures, ZIP alignment and fixtures. All four ABIs passed the ELF alignment, required entry point and API 24 import checks. Hardware tests ran on ARM64.
* The final For you and Interests captures matched the previous GL build byte for byte in a 1080 × 2160 region excluding system bars. These are two static checks of the same seeded state. They do not cover every animation.
* The physical phone passed 254 Compose UI tests, 412 Skiko core tests, 7 Skiko platform tests and 8 app data tests. Five pre-existing Skiko cases were skipped. Coverage includes repeated snapshot invalidation, nested content changes, replacement of pending frames, renderer failures, the 32-bit timestamp wrap, prefetch deadlines and autofill detection. The eight JVM data tests and 18 offline comparison tests also passed.
* All 36 new scroll traces reproduced the trial values offline. Every previous GL trial showed main-thread EGL swaps. Every updated GL trial showed the worker path. Replaying all 32 traces from the original four-app run also reproduced its saved values.
* The updated GL app passed onboarding, bookmarks, undo, following topics, navigation, restoration after background process eviction, theme changes, licenses, keyboard search, search history and restart persistence. A separate software feed smoke test presented 34 frames across two drags. Its trace confirmed raster rendering. It is excluded from the three-build comparison.
* A clean copy of the original fork with the source patch applied rebuilt both releases using the local Gradle cache. All 39 native and 121 JVM archive entries and the signing certificates matched the measured APKs. The signing blocks differed, so use the packaged APK hashes when checking the exact benchmark inputs.
