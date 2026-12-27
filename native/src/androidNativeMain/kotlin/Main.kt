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
    androidx.compose.ui.ExperimentalComposeUiApi::class,
    androidx.compose.ui.InternalComposeUiApi::class,
)

package com.google.samples.apps.nowinandroid

import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.LocalSaveableStateRegistry
import androidx.compose.runtime.saveable.SaveableStateRegistry
import androidx.compose.ui.draganddrop.DragAndDropTransferData
import androidx.compose.ui.internal.AndroidJni
import androidx.compose.ui.platform.ClipEntry
import androidx.compose.ui.window.ComposeNativeActivity
import com.google.samples.apps.nowinandroid.platform.NiaHost
import kotlinx.cinterop.COpaquePointer
import kotlinx.cinterop.CPointer
import kotlinx.cinterop.pointed
import org.jetbrains.skiko.GraphicsApi
import platform.android.ANativeActivity
import platform.android.jobject
import platform.posix.size_t
import kotlin.native.CName
import kotlin.time.Instant

@CName("ANativeActivity_onCreate")
fun onCreate(activity: CPointer<ANativeActivity>, saved: COpaquePointer?, size: size_t) {
    startNia(activity, saved, size, GraphicsApi.OPENGL)
}

@CName("Nia_onCreateSoftware")
fun onCreateSoftware(activity: CPointer<ANativeActivity>, saved: COpaquePointer?, size: size_t) {
    startNia(activity, saved, size, GraphicsApi.SOFTWARE_FAST)
}

internal fun startNia(
    activity: CPointer<ANativeActivity>,
    saved: COpaquePointer?,
    size: size_t,
    renderer: GraphicsApi,
) {
    val host = NativeHost(activity)
    ComposeNativeActivity(activity, saved, size.toLong(), renderer) {
        val parent = checkNotNull(LocalSaveableStateRegistry.current)
        val registry = remember(parent) { NativeStateRegistry(parent) }
        CompositionLocalProvider(LocalSaveableStateRegistry provides registry) {
            NiaApp(host)
        }
    }
}

// The 0.0.0-android-native state decoder uses buildMap, which freezes the map.
// SaveableStateHolder removes restored entries as each destination is composed.
// This includes state holders nested inside the navigation stacks and lazy lists.
private class NativeStateRegistry(private val parent: SaveableStateRegistry) : SaveableStateRegistry by parent {
    override fun consumeRestored(key: String): Any? = mutableStateMaps(parent.consumeRestored(key))

    private fun mutableStateMaps(value: Any?): Any? = when (value) {
        is Map<*, *> -> value.mapValuesTo(mutableMapOf()) { mutableStateMaps(it.value) }
        is List<*> -> value.map { mutableStateMaps(it) }
        else -> value
    }
}

// No app-side Activity subclass or Java application code. The port installs AndroidJni and
// owns the Activity pointer. Activity-specific operations run on its composition thread.
private class NativeHost(private val activity: CPointer<ANativeActivity>) : NiaHost {
    private val vm = checkNotNull(activity.pointed.vm)
    override val sdk get() = AndroidJni.sdkVersion
    override val launchUrl get() = AndroidJni.withEnv {
        val intent = call(activity.pointed.clazz, "getIntent", "()Landroid/content/Intent;")
        text(intent, "getDataString")
    }

    private fun AndroidJni.preferences(): jobject? = call(
        application,
        "getSharedPreferences",
        "(Ljava/lang/String;I)Landroid/content/SharedPreferences;",
        "nia",
        0,
    )

    override fun readPreferences() = AndroidJni.withEnv {
        string(call(preferences(), "getString", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;", "user", null))
    }

    override fun writePreferences(value: String) {
        AndroidJni.withEnv {
            val editor = call(preferences(), "edit", "()Landroid/content/SharedPreferences\$Editor;")
            call(editor, "putString", "(Ljava/lang/String;Ljava/lang/String;)Landroid/content/SharedPreferences\$Editor;", "user", value)
            void(editor, "apply", "()V")
        }
    }

    override fun isOnline(): Boolean = AndroidJni.withEnv {
        val manager = call(application, "getSystemService", "(Ljava/lang/String;)Ljava/lang/Object;", "connectivity")
        val network = call(manager, "getActiveNetwork", "()Landroid/net/Network;") ?: return@withEnv false
        val capabilities = call(
            manager,
            "getNetworkCapabilities",
            "(Landroid/net/Network;)Landroid/net/NetworkCapabilities;",
            network,
        ) ?: return@withEnv false
        boolean(capabilities, "hasCapability", "(I)Z", 12) // NET_CAPABILITY_INTERNET
    } ?: false

    override fun systemColor(name: String) = AndroidJni.withEnv {
        val resources = call(application, "getResources", "()Landroid/content/res/Resources;")
        val id = int(resources, "getIdentifier", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I", name, "color", "android")
        if (id == 0) null else int(application, "getColor", "(I)I", id)
    }

    override fun setSystemBars(dark: Boolean) {
        AndroidJni.withEnv {
            val window = call(activity.pointed.clazz, "getWindow", "()Landroid/view/Window;")
            if (sdk >= 30) {
                val insets = call(window, "getInsetsController", "()Landroid/view/WindowInsetsController;")
                val light = 8 or 16 // APPEARANCE_LIGHT_STATUS_BARS | APPEARANCE_LIGHT_NAVIGATION_BARS
                void(insets, "setSystemBarsAppearance", "(II)V", if (dark) 0 else light, light)
            } else {
                val decor = call(window, "getDecorView", "()Landroid/view/View;")
                val previous = int(decor, "getSystemUiVisibility")
                val light = 0x2000 or if (sdk >= 27) 0x10 else 0
                val flags = if (dark) previous and light.inv() else previous or light
                void(decor, "setSystemUiVisibility", "(I)V", flags)
            }
        }
    }

    override fun formatDate(epochMillis: Long): String = AndroidJni.withEnv {
        val format = static("java/text/DateFormat", "getDateInstance", "(I)Ljava/text/DateFormat;", 2)
        val date = construct("java/util/Date", "(J)V", epochMillis)
        string(call(format, "format", "(Ljava/util/Date;)Ljava/lang/String;", date))
    } ?: Instant.fromEpochMilliseconds(epochMillis).toString().substringBefore('T')

    override fun dragText(label: String, text: String) =
        DragAndDropTransferData(ClipEntry.withText(text), allowExternalDrop = true)

    override fun reportFullyDrawn() {
        AndroidJni.withEnv { void(activity.pointed.clazz, "reportFullyDrawn", "()V") }
    }

    override fun loadImage(url: String) = loadNativeImage(vm, url)
}
