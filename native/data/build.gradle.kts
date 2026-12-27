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
import org.jetbrains.kotlin.gradle.plugin.mpp.KotlinNativeTarget

plugins {
    kotlin("multiplatform")
    kotlin("plugin.serialization")
}

val fork = rootProject.projectDir.parentFile
val models = tasks.register<Sync>("models") {
    into(layout.buildDirectory.dir("nia/kotlin"))
    from(fork.resolve("core/model/src/main/kotlin"))
    from(fork.resolve("core/network/src/main/kotlin")) {
        include("**/NetworkTopic.kt", "**/NetworkNewsResource.kt")
    }
}

kotlin {
    compilerOptions.freeCompilerArgs.add("-Xconsistent-data-class-copy-visibility")
    jvm()
    sourceSets.commonMain {
        kotlin.srcDir(models)
        dependencies {
            api("org.jetbrains.kotlinx:kotlinx-datetime:0.7.1")
            implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
            implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.10.2")
        }
    }
    sourceSets.commonTest.dependencies { implementation(kotlin("test")) }
    sourceSets.jvmTest { resources.srcDir(fork.resolve("core/network/src/main/assets")) }
    val androidNativeTest = sourceSets.create("androidNativeTest") {
        dependsOn(sourceSets.getByName("commonTest"))
    }
    targets.withType<KotlinNativeTarget>().configureEach {
        val tests = compilations.getByName("test").defaultSourceSet
        tests.dependsOn(androidNativeTest)
        if (konanTarget.name == "android_arm32") {
            // The port's Skiko archive supplies the old __sync helpers used by
            // Kotlin/Native's ARMv4T bitcode. NDK 29 alone no longer ships them.
            tests.dependencies {
                implementation("org.jetbrains.skiko:skiko:${providers.gradleProperty("compose.version").get()}")
            }
        }
    }
}
