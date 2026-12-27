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
import com.android.build.api.artifact.ScopedArtifact
import com.android.build.api.variant.ScopedArtifacts
import java.util.jar.JarOutputStream

plugins {
    id("com.android.application")
}

val withServices = providers.gradleProperty("androidServices").map(String::toBooleanStrict).getOrElse(true)
val software = providers.gradleProperty("software").map(String::toBooleanStrict).getOrElse(false)
val vulkan = providers.gradleProperty("vulkan").map(String::toBooleanStrict).getOrElse(false)
require(!software || !vulkan) { "Choose one renderer with -Psoftware=true or -Pvulkan=true" }
if (withServices) dependencies {
    val version = providers.gradleProperty("compose.version").get()
    implementation("org.jetbrains.compose.ui:ui-android-native-services:$version")
}

android {
    namespace = "com.google.samples.apps.nowinandroid.nativedemo"
    ndkVersion = "29.0.14206865"
    defaultConfig {
        versionName = "0.1.2-native"
        manifestPlaceholders["appLabel"] = "Now in Android Native"
        manifestPlaceholders["androidServices"] = withServices.toString()
        manifestPlaceholders["hostActivity"] = "android.app.NativeActivity"
        if (vulkan) {
            manifestPlaceholders["entryPoint"] = "Nia_onCreateVulkan"
        } else if (software) {
            // Both renderers use identical machine code and resources.
            applicationIdSuffix = ".raster"
            manifestPlaceholders["appLabel"] = "Now in Android Raster"
            manifestPlaceholders["entryPoint"] = "Nia_onCreateSoftware"
        }
    }
}

// Avoid packaging AGP's generated R class in the optional DEX-free APK.
abstract class EmptyClasses : DefaultTask() {
    @get:OutputFile abstract val jar: RegularFileProperty

    @TaskAction
    fun writeEmptyJar() {
        JarOutputStream(jar.get().asFile.outputStream()).close()
    }
}

val stageAssets = rootProject.tasks.named<Sync>("stageComposeAssets")
val assetsDirectory = layout.buildDirectory.dir("generated/composeAssets")
stageAssets.configure { into(assetsDirectory) }

androidComponents.onVariants { variant ->
    variant.sources.assets?.addStaticSourceDirectory(assetsDirectory.get().asFile.path)
    variant.lifecycleTasks.registerPreBuild(stageAssets)
    if (!withServices) {
        val empty = tasks.register<EmptyClasses>(variant.computeTaskName("empty", "Classes"))
        variant.artifacts.forScope(ScopedArtifacts.Scope.PROJECT).use(empty)
            .toReplace(ScopedArtifact.CLASSES, EmptyClasses::jar)
    }

    val stage = rootProject.tasks.named<Sync>(variant.computeTaskName("stage", "JniLibs"))
    val output = objects.directoryProperty()
    stage.configure { into(output) }
    variant.lifecycleTasks.registerPreBuild(stage)
    variant.sources.jniLibs?.addGeneratedSourceDirectory(stage) { output }
}
