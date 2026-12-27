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

package com.google.samples.apps.nowinandroid.platform

import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.draganddrop.DragAndDropTransferData
import androidx.compose.ui.graphics.ImageBitmap

/** OS operations only. App state, resource parsing, navigation and rendering live in shared. */
interface NiaHost {
    val sdk: Int
    val launchUrl: String?
    fun readPreferences(): String?
    fun writePreferences(value: String)
    fun isOnline(): Boolean
    fun systemColor(name: String): Int?
    fun setSystemBars(dark: Boolean)
    fun formatDate(epochMillis: Long): String
    fun dragText(label: String, text: String): DragAndDropTransferData
    fun reportFullyDrawn()

    /** Called on an IO worker. Implementations must never borrow the activity on this thread. */
    fun loadImage(url: String): ImageBitmap?
}

internal val LocalNiaHost = staticCompositionLocalOf<NiaHost> { error("Missing Android host") }
internal val LocalOpenUrl = staticCompositionLocalOf<(String) -> Unit> { error("Missing URL handler") }
