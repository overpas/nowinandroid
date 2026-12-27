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
val nativeVersion = providers.gradleProperty("compose.version").get()

// Use released JVM libraries for the control APK. Only the native binaries and shared
// KMP metadata are resolved from the local port, which has no JVM variants.
val nativeTarget = Attribute.of("org.jetbrains.kotlin.native.target", String::class.java)
configurations.configureEach {
    val classpath = this
    resolutionStrategy.eachDependency {
        if (requested.group.startsWith("org.jetbrains.compose.") ||
            requested.group.startsWith("org.jetbrains.androidx.") ||
            requested.group == "org.jetbrains.skiko"
        ) {
            val target = classpath.attributes.getAttribute(nativeTarget)
            if (target?.startsWith("android_") == true ||
                (target == null && classpath.name.endsWith("DependenciesMetadata"))
            ) {
                useVersion(nativeVersion)
            }
        }
    }
}
