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

package com.google.samples.apps.nowinandroid.jvmcontrol

import android.content.ClipData
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Build
import android.os.Bundle
import android.view.View
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.ui.draganddrop.DragAndDropTransferData
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.core.view.WindowCompat
import com.caverock.androidsvg.SVG
import com.google.samples.apps.nowinandroid.NiaApp
import com.google.samples.apps.nowinandroid.platform.NiaHost
import java.io.ByteArrayOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.text.DateFormat
import java.util.Date

class MainActivity : ComponentActivity(), NiaHost {
    private val prefs by lazy { getSharedPreferences("nia", Context.MODE_PRIVATE) }
    override val sdk get() = Build.VERSION.SDK_INT
    override val launchUrl get() = intent.dataString

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { NiaApp(this) }
    }

    override fun readPreferences() = prefs.getString("user", null)

    override fun writePreferences(value: String) {
        prefs.edit().putString("user", value).apply()
    }

    override fun isOnline(): Boolean {
        val network = getSystemService(ConnectivityManager::class.java)
        return network.getNetworkCapabilities(network.activeNetwork)
            ?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) == true
    }

    override fun systemColor(name: String): Int? {
        val id = resources.getIdentifier(name, "color", "android")
        return if (id == 0) null else getColor(id)
    }

    override fun setSystemBars(dark: Boolean) {
        WindowCompat.getInsetsController(window, window.decorView).apply {
            isAppearanceLightStatusBars = !dark
            isAppearanceLightNavigationBars = !dark
        }
    }

    override fun formatDate(epochMillis: Long): String =
        DateFormat.getDateInstance(DateFormat.MEDIUM).format(Date(epochMillis))

    override fun dragText(label: String, text: String) = DragAndDropTransferData(
        clipData = ClipData.newPlainText(label, text),
        flags = View.DRAG_FLAG_GLOBAL,
    )

    override fun loadImage(url: String): ImageBitmap? {
        try {
            val connection = URL(url).openConnection() as HttpURLConnection
            val bytes = try {
                connection.connectTimeout = 5_000
                connection.readTimeout = 5_000
                val limit = 8 * 1024 * 1024
                if (connection.contentLength > limit) return null
                connection.inputStream.use { input ->
                    val result = ByteArrayOutputStream()
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        val count = input.read(buffer)
                        if (count == -1) break
                        if (count <= 0 || result.size() + count > limit) return null
                        result.write(buffer, 0, count)
                    }
                    result.toByteArray()
                }
            } finally {
                connection.disconnect()
            }
            if (url.substringBefore('?').endsWith(".svg", ignoreCase = true)) {
                val image = Bitmap.createBitmap(384, 384, Bitmap.Config.ARGB_8888)
                SVG.getFromInputStream(bytes.inputStream()).renderToCanvas(Canvas(image))
                return image.asImageBitmap()
            }
            val options = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options)
            if (options.outWidth.toLong() * options.outHeight > 16_000_000) return null
            options.inJustDecodeBounds = false
            while (maxOf(options.outWidth, options.outHeight) / options.inSampleSize.coerceAtLeast(1) > 1280) {
                options.inSampleSize = options.inSampleSize.coerceAtLeast(1) * 2
            }
            return BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options)?.asImageBitmap()
        } catch (_: Exception) {
            return null
        }
    }
}
