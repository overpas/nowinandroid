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

@file:OptIn(
    kotlin.experimental.ExperimentalNativeApi::class,
    kotlinx.cinterop.ExperimentalForeignApi::class,
    kotlinx.cinterop.UnsafeNumber::class,
    org.jetbrains.skiko.ExperimentalSkikoApi::class,
)

package com.google.samples.apps.nowinandroid

import kotlinx.cinterop.COpaquePointer
import kotlinx.cinterop.CPointer
import org.jetbrains.skiko.androidVulkanApi
import platform.android.ANativeActivity
import platform.posix.size_t
import kotlin.native.CName

@CName("Nia_onCreateVulkan")
fun onCreateVulkan(activity: CPointer<ANativeActivity>, saved: COpaquePointer?, size: size_t) {
    startNia(activity, saved, size, androidVulkanApi())
}
