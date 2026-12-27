/*
 * Copyright 2026 The Android Open Source Project
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
import com.android.build.api.variant.ApplicationAndroidComponentsExtension
import com.android.build.api.dsl.ApplicationExtension
import org.jetbrains.kotlin.gradle.dsl.KotlinMultiplatformExtension
import org.jetbrains.kotlin.gradle.plugin.mpp.NativeBuildType
import org.jetbrains.kotlin.konan.target.HostManager

plugins {
    kotlin("multiplatform") version "2.4.20"
    kotlin("plugin.compose") version "2.4.20"
    id("org.jetbrains.compose") version "1.13.0"
    kotlin("plugin.serialization") version "2.4.20" apply false
    id("com.android.application") version "9.5.3" apply false
    id("com.android.kotlin.multiplatform.library") version "9.5.3" apply false
}

compose {
    dependencyCompatibility {
        // This local port uses its own version for the Compose libraries.
        listOf("animation", "components", "foundation", "material", "material3", "runtime", "ui")
            .forEach { exclude("org.jetbrains.compose.$it") }
    }
}

apply(from = rootProject.file("gradle/compose-native.gradle.kts"))

val composeVersion = providers.gradleProperty("compose.version").getOrElse("0.0.0-android-native")
val vulkan = providers.gradleProperty("vulkan").map(String::toBooleanStrict).getOrElse(false)
val compact = providers.gradleProperty("compact").map(String::toBooleanStrict).getOrElse(false)
val abiFilter = providers.gradleProperty("abi").orNull?.takeUnless { it == "all" }
val sdk = providers.environmentVariable("ANDROID_HOME").orElse(providers.environmentVariable("ANDROID_SDK_ROOT"))
val ndk = providers.environmentVariable("ANDROID_NDK_HOME").orElse(sdk.map { "$it/ndk/29.0.14206865" })
val toolchain = file(ndk).resolve("toolchains/llvm/prebuilt").listFiles().orEmpty()
    .singleOrNull { it.resolve("sysroot").isDirectory }?.invariantSeparatorsPath
    ?: error("Set ANDROID_NDK_HOME to an Android NDK installation")

// Every KMP project, including the on-device data tests, targets the same ABIs
// with the local NDK. The Kotlin/Native Android runtime is built for API 21.
fun KotlinMultiplatformExtension.createAndroidNativeTargets() = buildMap {
    val targetsByAbi = mapOf(
        "arm64-v8a" to { androidNativeArm64() to "aarch64-linux-android" },
        "armeabi-v7a" to { androidNativeArm32() to "armv7a-linux-androideabi" },
        "x86_64" to { androidNativeX64() to "x86_64-linux-android" },
        "x86" to { androidNativeX86() to "i686-linux-android" },
    )
    require(abiFilter == null || abiFilter in targetsByAbi) { "Unknown ABI: $abiFilter" }
    for ((abi, createTarget) in targetsByAbi) {
        if (abiFilter != null && abi != abiFilter) continue
        val (target, triple) = createTarget()
        val konan = target.konanTarget.name
        target.binaries.configureEach {
            freeCompilerArgs += "-Xoverride-konan-properties=" +
                "targetToolchain.${HostManager.host.name}-$konan=$toolchain;targetSysRoot.$konan=$toolchain/sysroot"
            linkerOpts(
                "--target=${triple}21",
                "--sysroot=$toolchain/sysroot",
                "-Wl,--no-undefined",
                "-Wl,-z,max-page-size=16384",
            )
        }
        put(abi, target)
    }
}

val stageLibraries = NativeBuildType.entries.associateWith { type ->
    val variant = type.name.lowercase()
    tasks.register<Sync>("stage${variant.replaceFirstChar(Char::uppercase)}JniLibs")
}

kotlin {
    val androidNativeMain = sourceSets.create("androidNativeMain") {
        dependsOn(sourceSets.getByName("commonMain"))
        if (vulkan) kotlin.srcDir("src/androidVulkanMain/kotlin")
    }
    val nativeTargets = createAndroidNativeTargets()
    for ((abi, target) in nativeTargets) {
        val main = target.compilations.getByName("main").defaultSourceSet
        main.dependsOn(androidNativeMain)
        if (abi == nativeTargets.keys.first()) {
            // Resources are identical across ABIs. Include the plugin's resolved resources,
            // which also contain assets from other KMP modules in the dependency graph.
            tasks.register<Sync>("stageComposeAssets") { from(main.resources) }
        }
        target.binaries.sharedLib {
            baseName = "nia"
            val link = linkTaskProvider
            if (buildType == NativeBuildType.RELEASE) {
                if (compact) {
                    binaryOption("smallBinary", "true")
                    binaryOption("latin1Strings", "true")
                }
                // NativeActivity resolves the renderer entry point named in the manifest.
                // Services register via JNI. Packed relocations work on all supported APIs.
                val exports = rootProject.file("nia.map")
                link.configure { inputs.file(exports) }
                linkerOpts(
                    "-Wl,--version-script=$exports",
                    "-Wl,--gc-sections,--icf=safe,--pack-dyn-relocs=android",
                )
            }
            stageLibraries.getValue(buildType).configure {
                dependsOn(link)
                from(link.flatMap { it.outputFile }) { into(abi) }
            }
        }
    }
    sourceSets.commonMain.dependencies {
        implementation(project(":shared"))
        implementation("org.jetbrains.compose.ui:ui:$composeVersion")
    }
}

subprojects {
    pluginManager.withPlugin("org.jetbrains.kotlin.multiplatform") {
        extensions.configure<KotlinMultiplatformExtension> { createAndroidNativeTargets() }
    }
    pluginManager.withPlugin("com.android.application") {
        // Both APKs use the same icons, resource theme, sdk levels and signing key as the demo.
        val iconDir = layout.buildDirectory.dir("generated/launcherRes")
        val icons = tasks.register<Sync>("niaLauncherResources") {
            from(rootProject.file("../app/src/main/res")) {
                include("mipmap*/**", "drawable/ic_launcher*.xml", "values*/colors.xml")
            }
            into(iconDir)
        }

        extensions.configure<ApplicationAndroidComponentsExtension> {
            onVariants { variant ->
                variant.sources.res?.addStaticSourceDirectory(rootProject.file("apk/res").path)
                variant.sources.res?.addStaticSourceDirectory(iconDir.get().asFile.path)
                variant.lifecycleTasks.registerPreBuild(icons)
            }
        }
        extensions.configure<ApplicationExtension> {
            compileSdk { version = release(37) { minorApiLevel = 2 } }
            defaultConfig {
                targetSdk = 36
                minSdk = 24
                versionCode = 8
                manifestPlaceholders["androidServices"] = "true"
                manifestPlaceholders["entryPoint"] = "ANativeActivity_onCreate"
            }
            sourceSets.getByName("main") {
                manifest.srcFile(rootProject.file("apk/AndroidManifest.xml"))
            }
            buildTypes.named("release") {
                isMinifyEnabled = true
                isShrinkResources = true
                signingConfig = signingConfigs.getByName("debug")
                proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            }
        }
    }
}
