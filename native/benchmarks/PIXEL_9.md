# Now in Android on Pixel 9

This report covers the first port. See the [updated GL comparison](PIXEL_9_OPTIMIZED.md) for the frame scheduling and rendering changes.

[All measurements](results/pixel-9/MEASUREMENTS.md) · [Run the comparison](README.md#physical-phone) · [Emulator comparison](RESULTS.md)

**Use GL for the native build on this phone.** It presented 47.7 frames/s
on the For you feed, compared with 18.0 for raster. The original app
scrolled more smoothly at 56.4 frames/s. GL reported a loaded feed sooner
than the original, with a similar time to the matched JVM build.

## Startup

The **original fork** and **native GL** are the main comparison. The **JVM
control** runs the port's shared UI and data code on AndroidX Compose. **Native
raster** runs the same binary as native GL using direct CPU rendering.

Every launch started a fresh process. The four builds took turns running first,
second, third and fourth. Each number below is the median of eight launches.
Initial display is Android's first display time. Full display uses the app's
readiness signal. All 96 launches passed the content checks.

| Scenario and metric | Original fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| [Cold onboarding](results/pixel-9/cold.csv), initial (ms) | 243.5 | 161.0 | 365.0 | 331.5 |
| Cold onboarding, full (ms) | 663.0 | 261.5 | 378.5 | 368.5 |
| [Cached onboarding](results/pixel-9/onboarding.csv), initial (ms) | 178.0 | 123.0 | 168.0 | 168.5 |
| Cached onboarding, full (ms) | 584.5 | 187.0 | 175.5 | 199.5 |
| [Returning feed](results/pixel-9/returning.csv), initial (ms) | 169.5 | 115.5 | 181.5 | 190.0 |
| Returning feed, full (ms) | 608.5 | 184.0 | 187.5 | 221.0 |

**The first frame and the loaded screen give different answers.** With the
phone's page cache cleared, the fork displayed its first frame 122 ms before
GL in the median paired round. GL reported full display 290 ms before the
fork. The matched JVM build beat GL to full display by 118 ms in that test.

With files cached and the feed populated, GL reported full display 416 ms
before the fork in the median paired round. Against the JVM control, GL
was 2.5 ms slower, with a 95% bootstrap interval from 7 ms faster to
16 ms slower. This run gives little evidence of a difference between the
two hosts in that scenario.

The fork [schedules sync at startup](../../app/src/main/kotlin/com/google/samples/apps/nowinandroid/NiaApplication.kt)
and [checks sync, onboarding and feed loading](../../feature/foryou/impl/src/main/kotlin/com/google/samples/apps/nowinandroid/feature/foryou/impl/ForYouScreen.kt)
before reporting full display. The three port builds parse the demo JSON
and [report on a frame after composing the loaded catalog](../shared/src/commonMain/kotlin/NiaApp.kt).
The original also uses Room, Hilt and DataStore. The full display gap includes
these differences in app behavior and timing. It cannot be attributed to
the renderer alone.

## Memory

Android sampled the app process three seconds after the launch command
returned. PSS apportions shared pages across processes. RSS counts every
resident page in full.

| Returning feed | Original fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Median PSS (MiB) | 185.9 | 125.9 | 149.0 | 64.7 |
| Median RSS (MiB) | 302.2 | 234.2 | 250.8 | 159.4 |
| Installed base APK (MiB) | 4.42 | 1.83 | 32.80 | 32.80 |

In a [separate memory check](results/pixel-9/memory-check.csv), Android's
`dumpsys meminfo` attributed 70.2 MiB to graphics for GL and 5.1 MiB for
raster. That accounts for 65.2 MiB of the 81.7 MiB total PSS difference
in that check. These category values come from one additional returning
launch per app, sampled after three seconds and excluded from the medians.

## Scrolling

The phone ran close to 60 Hz during the feed test. Rates include the time
from touch down to the first presentation. A rate below 60 can result from
both initial touch latency and longer gaps between subsequent presentations.

| [For you](results/pixel-9/feed.csv) | Original fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Presented frames/s | 56.4 | 56.3 | 47.7 | 18.0 |
| First presentation after touch (ms) | 56.6 | 61.8 | 95.2 | 147.3 |
| 95th percentile frame gap (ms) | 16.7 | 16.7 | 33.2 | 66.5 |
| App CPU per presentation (ms) | 7.8 | 7.3 | 13.9 | 46.1 |
| Gaps over 25 ms | 0.3% | 0.0% | 11.2% | 95.7% |

Across all four feed trials, **36 of 321** intervals between native GL
presentations exceeded 25 ms, compared with **1 of 378** on the original.
GL also consumed about 1.8 times as much process CPU per presentation as
the fork. Process CPU includes app threads and excludes GPU execution.

| [Interests](results/pixel-9/interests.csv) | Original fork | JVM control | Native GL | Native raster |
|---|---:|---:|---:|---:|
| Presented frames/s | 56.5 | 56.2 | 50.5 | 21.0 |
| First presentation after touch (ms) | 60.7 | 62.1 | 54.9 | 129.7 |
| 95th percentile frame gap (ms) | 16.7 | 16.7 | 33.3 | 50.0 |
| App CPU per presentation (ms) | 8.5 | 7.8 | 13.6 | 40.1 |
| Gaps over 25 ms | 0.0% | 0.1% | 11.9% | 99.3% |

Frame rates, latencies and CPU costs are medians of four trials. The last row
pools all [gaps within drags](results/pixel-9/pacing.csv), excluding pauses
and flings after touch up. At 60 Hz, 25 ms falls between one and two refresh
periods. This count describes frame spacing and uses a different definition
from AndroidX frame overruns.

## Test conditions

* Measured on 24 December 2026. The attached [Pixel 9](results/pixel-9/device.json)
  ran Android 17 (API 37)
  on Tensor G4 with a Mali-G715 GPU. The portrait display was 1080 × 2424
  at 420 dpi. Animation scale was 1×. The phone kept its existing network,
  display and power settings.
* The emulator ran GL through SwiftShader and was offline. The phone used
  its hardware GPU and its own network. The reversal in the ranking of the
  native renderers is specific to these two configurations.
* All four installed SHA-256 hashes match the [emulator APKs](results/device.json).
  The [build record](results/builds.json) identifies the fork, native framework
  and toolchains. All targets used full ART compilation for their DEX code.
  The native packages share their ARM64 library and callback DEX.
* The cold workload cleared the system page cache each time. The other cases
  kept it. Initial setup was outside timing. The returning case followed
  Headlines, UI and Compose, dismissed onboarding and verified the same
  Pixel Watch headline on each launch.
* Each block of four rounds balances order and which app ran immediately
  before another. Reported paired differences use the median within-round
  difference. The [bootstrap intervals](results/pixel-9/MEASUREMENTS.md)
  describe variation in this run on one phone.
* Android reported thermal status 0 and battery saver off at all
  [round checks](results/pixel-9/environment.csv). Battery temperature ranged
  from 31.2 to 32.2 °C. Repeated checks reflect measurement resumes.
* All 32 Perfetto traces replayed exactly, covering 128 gestures and
  5,019 app presentations. The original and JVM control used Android HWUI
  with Skia Vulkan. The two native paths were checked for main-thread
  OpenGL swaps or software window unlocks on every trace.
* The reader was updated to recognize Android 17's `VRI-` layer prefix.
  One feed fling ended below the top, so the final screen check verifies
  the visible list. One Interests warm-up had to restart before capture.
  The first item was required before every trace. Both affected feed traces
  were kept and reprocessed. No completed trial was discarded.
