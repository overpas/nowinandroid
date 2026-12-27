# Comparing Now in Android renderers

[Smaller native builds and Vulkan](COMPACT.md) · [Earlier GL update](PIXEL_9_OPTIMIZED.md) · [Earlier Pixel 9 results](PIXEL_9.md) · [Emulator results](RESULTS.md) · [Build the native app](../README.md)

Run these commands from the fork root with an idle, unlocked English-language
Android device in portrait. The harness uses version-specific SurfaceFlinger
trace names. Check the Perfetto queries when moving to a new Android release.
The examples use the Mac emulator bridge inside the UTM guest. For a requested
USB phone run see [Physical phone](#physical-phone). On a standalone workstation,
omit the bridge prefix with one connected test device.

## APKs

For the latest builds, start with [Comparing the new native builds](#comparing-the-new-native-builds).

For the three-build renderer update, skip the four-app steps and go to
[Comparing GL revisions](#comparing-gl-revisions). To rebuild the earlier
four-app experiment, pass `-Pcompose.repo="$PWD/../compose-android-native/maven"`
to each native assembly command below. Otherwise the new local repository
takes precedence when present.

The comparison uses the fork's original demo benchmark build, the port's matched
JVM control, and two native ARM64 packages with the Android services adapter.
The default package requests OpenGL ES. The other package selects direct
Skia rasterization. Both use the same native library and DEX. The harness
checks the hashes of these installed files before clearing any data.
To reproduce the baseline independently of changes in the working tree, build an
archive of the original commit.

```sh
baseline=$(mktemp -d)
git archive 2982e63cb691ad49cd009aab43dc206fee6699c2 | tar -xf - -C "$baseline"
(
  cd "$baseline"
  ./gradlew --max-workers=4 :app:assembleDemoBenchmarkRelease :benchmarks:assembleDemoBenchmarkRelease
)
./gradlew -p native :androidApp:assembleRelease :jvmApp:assembleRelease --max-workers=1

android-bridge status
android-bridge run adb install -r "$baseline/app/build/outputs/apk/demo/benchmarkRelease/app-demo-benchmarkRelease.apk"
android-bridge run adb install -r native/jvmApp/build/outputs/apk/release/jvmApp-release.apk
android-bridge run adb install -r native/androidApp/build/outputs/apk/release/androidApp-release.apk
./gradlew -p native -Psoftware=true :androidApp:assembleRelease --max-workers=1
android-bridge run adb install -r native/androidApp/build/outputs/apk/release/androidApp-release.apk
```

All four package names start with `com.google.samples.apps.nowinandroid`.

| Target | Package suffix | UI and data |
|---|---|---|
| `stock` | `.demo` | Original benchmark release, including Hilt, Room, WorkManager and DataStore |
| `control` | `.jvmcontrol` | Ported screens and repository on AndroidX Compose, using HWUI |
| `native` | `.nativedemo` | Same screens and repository on Kotlin/Native and Skiko OpenGL ES |
| `raster` | `.nativedemo.raster` | Same Kotlin/Native binary, drawing directly into an Android window buffer |

**The comparison clears application data for all selected packages.**
Use a dedicated test device. Keep it idle during measurement and run
device jobs one at a time.

## Run

Use Python 3.12 and install the pinned Perfetto client in the guest. The first
analysis may download the corresponding trace processor binary on the workstation.
With `uv`, the following setup also installs Python if needed.

```sh
uv venv --python 3.12 native/benchmarks/.venv
py=native/benchmarks/.venv/bin/python
uv pip install --python "$py" -r native/benchmarks/requirements.txt
"$py" -m unittest discover -s native/benchmarks
```

For current APKs, continue with [the new native builds](#comparing-the-new-native-builds).
The next command runs the original four-app study on the dedicated emulator.

```sh
out=native/build/benchmarks/$(date +%Y%m%d-%H%M%S)
android-bridge status
android-bridge run "$py" native/benchmarks/compare.py --reset-test-data \
  --apps stock control native raster \
  --scenarios cold onboarding returning feed interests \
  --startups 24 --scrolls 2 --output "$out"
"$py" native/benchmarks/summarize.py "$out"
```

To independently reprocess the local Perfetto traces and check every scroll
metric against its CSV, run `"$py" native/benchmarks/scroll.py "$out"`.
Raw traces can contain unrelated device activity. Keep them local.

`cold` explicitly opts into a system-wide page-cache drop for each launch,
using the same transient Android `perf.drop_caches` property as AndroidX
Macrobenchmark. Omitting `--scenarios` runs the other four scenarios. Omitting
`--apps` leaves out the optional raster package. For a quick check use
`--startups 1 --scrolls 1` and a new output directory. Repeat
analysis of the checked-in data with
`python3 native/benchmarks/summarize.py native/benchmarks/results`.

## Physical phone

For a requested phone benchmark in the UTM guest, check `android-bridge status`
first and confirm the shared USB model. Prefix each device command, including
the APK installs above, with `android-bridge run --usb`. Keep Gradle and the
Python environment in the guest. Use fresh benchmark packages. If any test
package already contains data that must be preserved, do not reset it.

The Pixel 9 comparison used the same four APKs as the emulator. The following
command reproduces its measurement schedule after installing those APKs.
The `cold` workload temporarily drops the phone's system page cache.

```sh
out=native/build/benchmarks/pixel9-$(date +%Y%m%d-%H%M%S)
android-bridge run --usb "$py" native/benchmarks/compare.py --reset-test-data \
  --apps stock control native raster \
  --scenarios cold onboarding returning feed interests \
  --startups 8 --scrolls 4 --output "$out"
"$py" native/benchmarks/summarize.py "$out"
"$py" native/benchmarks/scroll.py "$out" --pacing-csv "$out/pacing.csv"
```

To inspect the saved phone results without a device, run
`python3 native/benchmarks/summarize.py native/benchmarks/results/pixel-9`.

## Comparing the new native builds

The main comparison uses the matched JVM app, the previous threaded GL release,
the current GL release and the optional Vulkan backend. These run the same demo
catalog. The JVM and native packages are distinct. All three native revisions
share an application ID and replace one another under a signing key and SHA-256
check. Use the Python environment from [Run](#run) and an unlocked Pixel 9 in
portrait. The harness declines to overwrite pre-existing apps or modify power
settings. Select only a requested physical device with the USB bridge.

The packaged APKs are ready to run. To rebuild from the checkout root in
the VM, use the commands below. For just JVM and GL, skip the previous
renderer and Vulkan commands. Only the previous renderer requires the
earlier Maven repository.

```sh
dist=native/build/distributions
apk=native/androidApp/build/outputs/apk/release/androidApp-release.apk
mkdir -p "$dist"
# Previous GL for the four-build study
./gradlew -p native --max-workers=1 -Pabi=arm64-v8a \
  -Pcompose.repo="$PWD/../compose-android-native/optimized/maven" \
  :androidApp:assembleRelease
cp "$apk" "$dist/NowInAndroid-native-arm64-optimized.apk"

# Direct JVM and GL comparison
./gradlew -p native --max-workers=1 -Pabi=arm64-v8a \
  -Pcompose.repo="$PWD/../compose-android-native/compact/maven" \
  :androidApp:assembleRelease :jvmApp:assembleRelease
cp native/jvmApp/build/outputs/apk/release/jvmApp-release.apk "$dist/NowInAndroid-jvm-control.apk"
python3 native/verify_apk.py "$apk"
cp "$apk" "$dist/NowInAndroid-native-arm64-compact.apk"

# Vulkan for the four-build study
./gradlew -p native --max-workers=1 -Pabi=arm64-v8a -Pvulkan=true \
  -Pcompose.repo="$PWD/../compose-android-native/compact/maven" :androidApp:assembleRelease
python3 native/verify_apk.py "$apk" --vulkan
cp "$apk" "$dist/NowInAndroid-native-arm64-vulkan.apk"
```

For the phone run, check that the bridge reports USB and the intended model.
The runner removes only the matched test packages it installed. It leaves the
filesystem cache intact and starts a fresh process for every measured launch.

**For just the two apps**, use the JVM control and current GL APKs. The
following short run measures four rounds, two in each order. It excludes
the optional renderer experiments and sustained memory checks.

```sh
py=native/benchmarks/.venv/bin/python
out=native/build/benchmarks/jvm-gl-$(date +%Y%m%d-%H%M%S)
android-bridge status
android-bridge run --usb "$py" -u native/benchmarks/compare_renderers.py \
  --install-test-apks --expect-model "Pixel 9" --builds control compact \
  --rounds 4 --output "$out"
"$py" native/benchmarks/summarize.py "$out"
```

For the **complete primary comparison**, run the following instead.

```sh
py=native/benchmarks/.venv/bin/python
out=native/build/benchmarks/compact-$(date +%Y%m%d-%H%M%S)
android-bridge status
android-bridge run --usb "$py" -u native/benchmarks/compare_renderers.py \
  --install-test-apks --expect-model "Pixel 9" --builds control worker compact vulkan \
  --rounds 8 --memory-check --sustained-memory --output "$out"
"$py" native/benchmarks/summarize.py "$out"
```

Two four-round blocks balance visit position and immediate predecessor. Every
Vulkan trial requires a first-present log from that process and no fallback.
Scroll traces must also contain non-HWUI worker submissions to the NativeActivity
buffer queue outside EGL swaps. Mixed paths invalidate the trial. The memory
check rotates through four visits per build. The sustained sequence uses 24 drags
and a final ten-second rest.

To inspect the initial delay for each drag, replay the retained traces in the VM.
The runner already wrote `threads.csv` and `pacing.csv`. The extra replay checks
all scored metrics and creates a new `response.csv` on the first invocation.

```sh
"$py" native/benchmarks/scroll.py "$out" --response-csv "$out/response.csv"
"$py" native/benchmarks/summarize.py "$out"
```

This diagnostic uses the Pixel 9's Android 17 trace names. The time origin is
InputDispatcher's DOWN sent to the activity. The three timestamps are the
first MOVE, the first activity `onFrameAvailable` inside `queueBuffer`, and
the first SurfaceFlinger presentation of that layer. Main thread CPU is summed
from DOWN to the buffer callback. Each event must occur within the same drag.
A frame can come from a press or another pending update, so these events can
occur in a different order and need not refer to the same rendered content.
The report aggregates each column independently, first across the drags of a
trial and then across trials.

With both `threads.csv` and `response.csv`, the report also estimates main
thread CPU after the first buffer. For each trial, multiply main CPU per
presentation by the frame count, then subtract the sum of main CPU up to
the first buffer of every drag. Divide by the remaining drag time in seconds,
excluding each DOWN-to-buffer interval. This weights the remaining intervals
by duration and uses rounded CSV inputs. The paired intervals resample whole
rounds, keeping all drags in a visit together.

For the smaller GL experiment, change only the compiler options. Run this
separately once the main comparison has finished. Skip the build and copy
when using the packaged ARM64 APKs.

```sh
./gradlew -p native --max-workers=1 -Pabi=arm64-v8a -Pcompact=true \
  -Pcompose.repo="$PWD/../compose-android-native/compact/maven" :androidApp:assembleRelease
python3 native/verify_apk.py "$apk"
cp "$apk" "$dist/NowInAndroid-native-arm64-small.apk"

out=native/build/benchmarks/size-options-$(date +%Y%m%d-%H%M%S)
android-bridge status
android-bridge run --usb "$py" -u native/benchmarks/compare_renderers.py \
  --install-test-apks --expect-model "Pixel 9" --builds control compact small \
  --rounds 6 --output "$out"
"$py" native/benchmarks/scroll.py "$out" --response-csv "$out/response.csv"
"$py" native/benchmarks/summarize.py "$out"
```

To attribute executable bytes to Kotlin functions, run this after each
ARM64 release build, before the next build replaces the link output.
The NDK tools check that both copies contain the same executable code.

```sh
python3 native/benchmarks/code_size.py "$apk" \
  native/build/bin/androidNativeArm64/releaseShared/libnia.so
```

For a separate memory check, use two native builds with the same application
ID. This runs the 24-drag sequence in the requested order and then in reverse.
Each of the four visits starts a new process. Only the native test app is
installed. The JVM control is left untouched.

```sh
out=native/build/benchmarks/gl-memory-$(date +%Y%m%d-%H%M%S)
android-bridge status
android-bridge run --usb "$py" -u native/benchmarks/compare_renderers.py \
  --install-test-apks --expect-model "Pixel 9" --builds worker compact \
  --memory-pair --output "$out"
"$py" native/benchmarks/summarize.py "$out"
```

Running the comparison without `--builds` preserves the three-build comparison below.

## Comparing GL revisions

Use the Python environment from [Run](#run). The three ARM64 APKs in the
comparison archive can go directly into `native/build/distributions/`.
To build fresh copies from the same app sources, run the following in the
guest. The two repositories have identical version coordinates, so use
distinct directories. Both native APKs need the same signing key.

```sh
dist=native/build/distributions
mkdir -p "$dist"
old="$PWD/../compose-android-native/maven"
new="$PWD/../compose-android-native/optimized/maven"
./gradlew -p native --max-workers=1 -Pcompose.repo="$old" -Pabi=arm64-v8a -Psoftware=false \
  :androidApp:assembleRelease :jvmApp:assembleRelease
cp native/androidApp/build/outputs/apk/release/androidApp-release.apk "$dist/NowInAndroid-native-arm64.apk"
cp native/jvmApp/build/outputs/apk/release/jvmApp-release.apk "$dist/NowInAndroid-jvm-control.apk"
./gradlew -p native --max-workers=1 -Pcompose.repo="$new" -Pabi=arm64-v8a -Psoftware=false \
  :androidApp:assembleRelease
cp native/androidApp/build/outputs/apk/release/androidApp-release.apk "$dist/NowInAndroid-native-arm64-optimized.apk"
```

For a requested physical run in the guest, check the USB device in
`android-bridge status` first. Keep the phone unlocked, in portrait, with
Battery Saver off. Both `.jvmcontrol` and `.nativedemo` must be absent.
The runner verifies the package names and APK hashes, installs and seeds the
test apps, and removes its own installs on exit. It uses `adb install -r`
to switch native revisions without losing selections. It never installs the
original demo or raster app and leaves the page cache alone.

```sh
py=native/benchmarks/.venv/bin/python
out=native/build/benchmarks/gl-$(date +%Y%m%d-%H%M%S)
android-bridge status
android-bridge run --usb "$py" native/benchmarks/compare_renderers.py \
  --install-test-apks --rounds 6 --memory-check --sustained-memory --output "$out"
"$py" native/benchmarks/summarize.py "$out"
```

Each block of six rounds covers all orders. Before each app visit the runner
requests ART speed compilation, primes the process and verifies the content.
It measures both scroll screens, then repeats the schedule with onboarding
dismissed for the returning-feed launch and memory check. A fresh replay
verifies every scroll CSV value and the GL thread, and writes `pacing.csv`
and `threads.csv`. To repeat this offline with the original traces, use
`"$py" native/benchmarks/scroll.py "$out" --pacing-csv "$out/pacing-2.csv" --threads-csv "$out/threads-2.csv"`.
Thread CPU splits count scheduler time on the process main thread, the GL
worker or HWUI RenderThread, and all other app threads. In the old GL build,
the main thread handles rendering, so its separate render column is zero.

The optional `--memory-check` adds three visits per revision in rotating
order using the returning feed. It samples PSS, graphics and native heap
three seconds after checking the first article and one second after two
850 ms swipes. These nine visits stay separate from the timed launches.
The optional `--sustained-memory` records a separate process for each
build. It repeats the two swipes 12 times, checking focus between pairs
and sampling after each. The last row for each build is a second sample
after ten additional idle seconds, identified by `rested=1`. The thermal
and battery columns in both memory checks describe the start of the visit.

The [saved measurements](results/pixel-9-optimized/MEASUREMENTS.md) can be
regenerated without a device or Perfetto using
`python3 native/benchmarks/summarize.py native/benchmarks/results/pixel-9-optimized`.
Raw traces stay in the local build directory because they include system activity.

## Trial order and compilation

The runner records installed APK sizes, SHA-256 hashes, device details, per-trial
CSVs and raw scroll traces. Four-app runs of four or eight rounds use a
Williams design. Within each group of four rounds every app occupies each
position once and immediately follows each other app once. Other schedules
use every possible app order once per full block (24 rounds for four apps or
six rounds for three), shuffled with seed 42.
The emulator's two-round scroll check uses the first two shuffled orders.
Use `--scrolls 24` for a complete block in a longer session.

The runner requests full ART compilation
(`cmd package compile -f -m speed`) for each APK. This compiles only the DEX
portion of the native packages. The native app logic is already ahead-of-time
compiled. All builds use the original demo data.

## Startup and memory

* The **cold** and **onboarding** cases start with no selected topics. For the
  **returning** case the first three topics are selected, Done is pressed, and the
  app must reopen directly onto the feed with the Pixel Watch article visible.
  The scroll workload starts from a separate reset with onboarding still
  visible, as in the fork's own test.
* After data reset the harness launches each app, prepares the data and verifies
  a second launch. On the offline emulator the stock demo's existing WorkManager
  job waits for network validation. If its picker is empty, the runner asks
  Android JobScheduler to run only the stock demo's pending DelegatingWorker
  outside measurement. This loads the assets into Room. It leaves networking
  unchanged. Measured launches therefore exclude first-install database setup.
* Every measured launch goes through Home, force-stop and `am start -W` with the
  MAIN/LAUNCHER intent. The runner requires `LaunchState: COLD`. Only the **cold**
  case additionally drops OS page caches. The runner primes every app again
  after this case before timing onboarding. None of these cases starts a new
  emulator or resets host filesystem caches.
* Initial display uses Android's `TotalTime`. Full display uses the fresh
  ActivityTaskManager `Fully drawn` log for that package. These are Android
  system timings. The fork supplies its own readiness condition. All port
  builds call `reportFullyDrawn()` on a frame following composition with the
  loaded catalog. Reports can precede the last pixel reaching the display.
* The runner samples total PSS and RSS with `dumpsys meminfo` three seconds after
  the launch command returns, then verifies that the expected content is visible.
  PSS apportions shared pages. RSS counts all resident pages mapped by the app.

## Active scrolling

The runner selects Headlines, UI and Compose through the visible onboarding
controls. Each trial opens the app, verifies content, warms the list with a
down/up scroll and checks that it returned to the top. If inertia left the
first item off screen, the runner scrolls back before starting Perfetto.
It performs a down/up pair in For you or three pairs in Interests. After
measurement, it checks that the list is still visible. Fling distances can
vary between hosts. Each drag takes 850 ms along the horizontal center
from 74% to 28% of the screen height or back. At 1080 × 2400 this covers
1104 pixels per drag. The 1080 × 2424 Pixel 9 uses 1115 pixels per drag.
Pauses are 800 ms.

The native renderer submits Skia buffers outside Android HWUI. In AndroidX
Macrobenchmark 1.5.0-alpha01, `MacrobenchmarkScope.startActivityAndWait` checks
`gfxinfo` frame stats. Its `StartupTimingQuery` matches UI frames with
`DrawFrame` on the Android RenderThread. The native window reported zero
HWUI frames even while presenting content. Neither those startup metrics
nor `FrameTimingMetric` can measure both hosts consistently.
[scroll.py](scroll.py) measures all paths with the same Perfetto signals.

1. Find InputDispatcher DOWN and UP events sent to the activity.
2. Match the activity layer's `setBuffer` to its enclosing SurfaceFlinger
   `commit` and corresponding display frame token. Count distinct completed
   presentation timestamps within each gesture. The reader accepts both the
   package-prefixed layer on Android 16 and the `VRI-` prefix on Android 17.
   System overlays and unrelated display frames are excluded.
3. Divide the count by the sum of active gesture durations. Compute frame gaps
   only within each gesture, excluding pauses and subsequent flings. First
   presentation measures time from DOWN to the next matching presentation.
   It is a proxy for responsiveness and can include touch slop or an unrelated
   update to that layer.
4. Clip scheduler slices for all threads of the app process to those gesture
   windows. Divide their sum by active seconds for CPU utilization and by
   presentations for average CPU cost per frame. CPU time can exceed 1000 ms/s
   when multiple cores run the app simultaneously. This excludes GPU work
   and CPU time in system services.

The analysis rejects trace loss, missing gestures or insufficient frames.
The GL path must show EGL swaps on the main looper or the Skiko worker.
If Android changed the worker's name, the trace must show the NativeActivity
buffer queue inside its swap. HWUI's separate RenderThread is excluded.
Raster must show main-thread window unlocks. Mixed paths are rejected so
a mid-run software fallback cannot pass as an all-GL trial.

The optional replay flag `--pacing-csv` writes a new CSV. It counts consecutive
presentation gaps longer than 25 ms within each active drag. At 60 Hz this
threshold is halfway between one and two refresh periods. Check the minimum
and maximum SurfaceFlinger `VSP-period` samples, when available, before using
that threshold on a different display. This is a frame spacing check, distinct
from the AndroidX frame overrun metric.

[The summarizer](summarize.py) lists individual trials for one or two rounds.
For longer runs it takes medians of per-trial measurements and
reports paired median differences. It resamples the within-round differences
10,000 times with replacement, using the 2.5th and 97.5th percentiles. These
intervals describe variation in this run. They do not account for systematic
differences between emulators and phones.

## Optional original AndroidX benchmarks

For a separate check, install the original test APK after the comparison.
Run the app's own tests on the **fork only**. A separate setup run loads the
topics and leaves onboarding visible with no subscriptions. Its single
startup sample is excluded from all tables.

```sh
android-bridge run adb install -r "$baseline/benchmarks/build/outputs/apk/demo/benchmarkRelease/benchmarks-demo-benchmarkRelease.apk"
android-bridge run "$py" native/benchmarks/compare.py --reset-test-data \
  --apps stock --scenarios onboarding --startups 1 --output "$out/androidx-setup"
pkg=com.google.samples.apps.nowinandroid
tests="$pkg.startup.StartupBenchmark#startupFullyPrecompiled"
tests="$tests,$pkg.foryou.ScrollForYouFeedBenchmark#scrollFeedCompilationFull"
tests="$tests,$pkg.interests.ScrollTopicListBenchmark#benchmarkStateChangeCompilationBaselineProfile"
android-bridge run adb shell am instrument -w -r -e androidx.benchmark.suppressErrors EMULATOR \
  -e class "$tests" "$pkg.benchmarks/androidx.test.runner.AndroidJUnitRunner"
android-bridge run adb pull \
  "/sdcard/Android/media/$pkg.benchmarks/$pkg.benchmarks-benchmarkData.json" "$out/androidx.json"
```

The emulator warning is suppressed explicitly to run on the dedicated test
device. The fork uses full compilation for cold startup and the For you
scroll test, and partial compilation for Interests. Both scroll tests start
warm and perform flings. The AndroidX tests have different readiness, gesture
and frame definitions. Keep their results separate from the cross-host data.
