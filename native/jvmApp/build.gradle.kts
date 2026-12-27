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
plugins {
    id("com.android.application")
    kotlin("plugin.compose")
}

android {
    namespace = "com.google.samples.apps.nowinandroid.jvmcontrol"
    defaultConfig {
        versionName = "0.1.2-control"
        manifestPlaceholders["appLabel"] = "Now in Android JVM"
        manifestPlaceholders["hostActivity"] = ".MainActivity"
    }
}

dependencies {
    implementation(project(":shared"))
    implementation("org.jetbrains.compose.ui:ui:1.13.0")
    implementation("com.caverock:androidsvg-aar:1.4")
    implementation("androidx.activity:activity-compose:1.13.0")
}
