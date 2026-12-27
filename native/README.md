# Now in Android on Compose Android Native

The native APK runs the fork's demo in `android.app.NativeActivity`. Kotlin/Native
links the UI, navigation, state and catalog into `libnia.so`. The optional Compose
services adapter supplies Android callbacks for accessibility, text editing,
predictive back, autofill and drag. The application has no JVM activity subclass.

[Latest Pixel 9 comparison](benchmarks/COMPACT.md) · [Earlier GL update](benchmarks/PIXEL_9_OPTIMIZED.md) · [Original Pixel 9 results](benchmarks/PIXEL_9.md) · [Emulator results](benchmarks/RESULTS.md) · [Run the comparison](benchmarks/README.md)

For a two-app comparison, use the matched JVM control and the default ARM64
GL build. Both call the same `NiaApp` with the same demo fixtures. The
[Pixel 9 report](benchmarks/COMPACT.md) also measures the previous GL
release and two optional configurations of the native app.

## Build and run

Run these commands from the Now in Android checkout. The build first looks for
`../compose-android-native/compact/maven`, followed by the earlier
`../compose-android-native/optimized/maven` and `../compose-android-native/maven`.
These repositories use the same local version
`0.0.0-android-native`. Select a particular build with
`-Pcompose.repo=/absolute/path/to/maven`. Keep the license files with the repository.

The tested toolchain is JDK 25, the fork's Gradle wrapper, Kotlin 2.4.20,
Android SDK platform 37.2, Android build tools 36.0.0 and 37.0.0, and NDK
29.0.14206865. Set `ANDROID_HOME` to the SDK. The linker uses the NDK under
that SDK unless `ANDROID_NDK_HOME` points to a different installation.

```sh
./gradlew -p native :androidApp:assembleRelease :data:jvmTest --max-workers=1
python3 native/verify_apk.py native/androidApp/build/outputs/apk/release/androidApp-release.apk
android-bridge status
android-bridge run adb install -r native/androidApp/build/outputs/apk/release/androidApp-release.apk
android-bridge run adb shell am start -n com.google.samples.apps.nowinandroid.nativedemo/android.app.NativeActivity
```

The commands above target the physical Mac's ARM64 emulator from the UTM guest.
On a standalone development machine with one selected Android device, run the
`adb` commands directly. The minimum Android version is 7.0 (API 24). The
optimized APKs use the local debug signing key for testing. For a development
build use `:androidApp:assembleDebug`.

| Gradle option | Effect |
|---|---|
| `-Pabi=arm64-v8a` | Default. Build only ARM64. |
| `-Pabi=armeabi-v7a`, `-Pabi=x86_64` or `-Pabi=x86` | Build another single ABI. |
| `-Pabi=all` | Include all four ABIs. Use `--max-workers=1` to limit peak linker memory. |
| `-PandroidServices=false` | Produce a DEX-free package with `android:hasCode="false"`. It lacks the optional Android callbacks used by the device tests. |
| `-Psoftware=true` | Select Skia's direct CPU rasterizer in the manifest. The default requests OpenGL ES. Raster uses a separate `.nativedemo.raster` package for comparisons. |
| `-Pvulkan=true` | Opt into the experimental Vulkan worker with OpenGL and raster fallbacks. Requires the compact repository. Mutually exclusive with `-Psoftware=true`. |
| `-Pcompact=true` | Also enable Kotlin/Native `smallBinary` and `latin1Strings` for the release library. This is an optional size experiment. ICU trimming is part of the compact repository regardless of this flag. |

These options replace the same APK output. Pass the matching `--abi`,
`--software`, `--vulkan` or `--no-services` to `verify_apk.py`. The verifier checks signing,
ZIP and ELF alignment, the selected activity entry points, imports against the API 24 NDK stubs,
the DEX payload and byte-for-byte copies of both demo fixtures.

## What is shared

The nested Gradle build lets the fork keep its own Android and Kotlin plugin
versions. It reuses the root wrapper. All variants can be installed alongside the
original demo. The GL, Vulkan, size-optimized GL and DEX-free packages share an
application ID. Raster and the JVM control each have a separate ID.

| Module | Responsibilities |
|---|---|
| [data](data/src/commonMain/kotlin/NiaRepository.kt) | Compile the fork's model and network DTOs. Parse the original 19 topics and 311 resources, build the feed, search and filter bookmarks, and serialize user preferences. |
| [shared](shared/src/commonMain/kotlin/NiaApp.kt) | Compose UI, Navigation 3 stacks, adaptive list and detail panes, theme and screen state. Both hosts call the same `NiaApp`. |
| [Native host](src/androidNativeMain/kotlin/Main.kt) | Start `ComposeNativeActivity`, use the port's JNI helpers for platform services, and decode images with Skia. |
| [androidApp](androidApp/build.gradle.kts) | Package the native library, launcher resources, Compose assets and optional callbacks. |
| [jvmApp](jvmApp/src/main/kotlin/MainActivity.kt) | Matched JVM control using `ComponentActivity`, AndroidX Compose and Android bitmap/SVG APIs. |

[The shared build](shared/build.gradle.kts) takes the theme, design-system
components, scrollbars, icons, navigation keys, navigator, selected UI states,
topics tab, strings, illustrations and JSON files from the fork at build time.
The Material icon vectors come from the AndroidX source JARs. The screens under
`shared/src/commonMain` adapt the fork's composables to Compose Resources and
platform callbacks. Changes to those screens in the original modules need to
be carried across explicitly.

The native host also adapts restored state for this version of the port.
After Android evicts a background process, the framework decodes maps with
`buildMap`. Compose's `SaveableStateHolder` removes entries as destinations
return to the screen. `NativeStateRegistry` copies the restored maps into
mutable ones for that operation. The eviction check below exercises this path.

## Scope

This targets the offline **demo** flavor used by the fork's benchmarks.
Onboarding, For you, Saved with undo, Interests, topic details, search with
recent queries, read status, theme settings, article links and the For you
deep link are implemented. On-device preferences use shared, serialized Kotlin
state persisted with Android SharedPreferences. Search uses case-insensitive
substring matching over title, content and topic text, so Room FTS syntax and
ranking can differ. The immutable demo catalog is read from the APK each
process start.

The native and control builds omit production sync, Firebase, analytics,
notifications, WorkManager, Room, DataStore and Hilt. Article links use the
system URI handler. HTTPS images are fetched off the UI thread with a bounded
memory cache. The offline emulator displays the original placeholders.
Physical phone runs keep the existing network settings, so image downloads
and decoding can contribute to those measurements.
Licenses in Settings show notices packaged with the fork and the local port.

## Checks

```sh
./gradlew -p native :data:jvmTest :androidApp:assembleRelease :jvmApp:assembleRelease --max-workers=1
android-bridge status
android-bridge run adb install -r native/androidApp/build/outputs/apk/release/androidApp-release.apk
android-bridge run adb install -r native/jvmApp/build/outputs/apk/release/jvmApp-release.apk
android-bridge run bash native/test-data.sh
android-bridge run python3 native/benchmarks/smoke.py --reset-test-data --rotate
```

The data script builds the same test suite for the device ABI and runs its
Kotlin/Native executable with the original JSON fixtures in a temporary directory.
The smoke check clears the selected test packages. It defaults to the OpenGL
and JVM control builds. Use `--apps native raster control` to include raster.
It expects an English-language phone in portrait with the services
adapter enabled. The test runs on Android 16 and 17. It exercises bookmark
undo, topic navigation, following,
system back, adaptive layout, theme changes, bundled notices, text input and
search history. It tests Android
task restoration after background process eviction separately from preference
persistence after a force-stop. The rotation flag temporarily locks the
dedicated emulator in landscape and restores its previous rotation mode.
