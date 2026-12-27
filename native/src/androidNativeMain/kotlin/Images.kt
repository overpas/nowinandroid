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
    kotlinx.cinterop.ExperimentalForeignApi::class,
    androidx.compose.ui.InternalComposeUiApi::class,
)

package com.google.samples.apps.nowinandroid

import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.toComposeImageBitmap
import androidx.compose.ui.internal.AndroidJni
import kotlinx.cinterop.CPointer
import kotlinx.cinterop.CPointerVar
import kotlinx.cinterop.addressOf
import kotlinx.cinterop.alloc
import kotlinx.cinterop.invoke
import kotlinx.cinterop.memScoped
import kotlinx.cinterop.pointed
import kotlinx.cinterop.ptr
import kotlinx.cinterop.reinterpret
import kotlinx.cinterop.usePinned
import kotlinx.cinterop.value
import org.jetbrains.skia.Data
import org.jetbrains.skia.Image
import org.jetbrains.skia.Rect
import org.jetbrains.skia.Surface
import org.jetbrains.skia.impl.use
import org.jetbrains.skia.svg.SVGDOM
import org.jetbrains.skia.svg.SVGLengthContext
import platform.android.JNIEnvVar
import platform.android.JNI_OK
import platform.android.JNI_VERSION_1_6
import platform.android.JavaVMVar
import platform.android.jobject

private const val MAX_BYTES = 8 * 1024 * 1024

/** Android's HTTPS stack handles certificates and redirects. Skia decodes off the main thread. */
internal fun loadNativeImage(vm: CPointer<JavaVMVar>, url: String): ImageBitmap? {
    val bytes = AndroidJni.withEnv {
        val address = construct("java/net/URL", "(Ljava/lang/String;)V", url)
        val connection = call(address, "openConnection", "()Ljava/net/URLConnection;")
        try {
            void(connection, "setConnectTimeout", "(I)V", 5_000)
            void(connection, "setReadTimeout", "(I)V", 5_000)
            if (int(connection, "getContentLength") > MAX_BYTES) return@withEnv null
            val input = call(connection, "getInputStream", "()Ljava/io/InputStream;")
            try {
                val channel = static(
                    "java/nio/channels/Channels",
                    "newChannel",
                    "(Ljava/io/InputStream;)Ljava/nio/channels/ReadableByteChannel;",
                    input,
                ) ?: return@withEnv null
                readChannel(vm, channel)
            } finally {
                void(input, "close", "()V")
            }
        } finally {
            void(connection, "disconnect", "()V")
        }
    } ?: return null
    if (bytes.isEmpty()) return null
    return try {
        if (url.substringBefore('?').endsWith(".svg", ignoreCase = true)) {
            decodeSvg(bytes)
        } else {
            Image.makeFromEncoded(bytes).use { image ->
                if (image.width.toLong() * image.height > 16_000_000) return null
                val scale = minOf(1f, 1280f / maxOf(image.width, image.height))
                val width = (image.width * scale).toInt().coerceAtLeast(1)
                val height = (image.height * scale).toInt().coerceAtLeast(1)
                Surface.makeRasterN32Premul(width, height).use { target ->
                    target.canvas.drawImageRect(image, Rect.makeWH(width.toFloat(), height.toFloat()))
                    target.makeImageSnapshot().use { it.toComposeImageBitmap() }
                }
            }
        }
    } catch (_: Exception) {
        null // A stale link or unsupported format uses the same placeholder as an offline load.
    }
}

// withEnv has attached this worker and owns the local JNI frame. A direct buffer avoids
// converting binary images to strings or keeping Java references after the read completes.
private fun AndroidJni.readChannel(vm: CPointer<JavaVMVar>, channel: jobject): ByteArray? = memScoped {
    val ptr = alloc<CPointerVar<JNIEnvVar>>()
    val invoker = checkNotNull(vm.pointed.value).pointed
    if (invoker.GetEnv!!(vm, ptr.ptr.reinterpret(), JNI_VERSION_1_6) != JNI_OK) return null
    val env = checkNotNull(ptr.value)
    val jni = checkNotNull(env.pointed.value).pointed
    val chunk = ByteArray(64 * 1024)
    var result = ByteArray(chunk.size)
    var size = 0
    chunk.usePinned { pinned ->
        val buffer = jni.NewDirectByteBuffer!!(env, pinned.addressOf(0), chunk.size.toLong()) ?: return null
        while (true) {
            val count = int(channel, "read", "(Ljava/nio/ByteBuffer;)I", buffer)
            if (count == -1) break
            if (count <= 0 || size + count > MAX_BYTES) return null
            if (size + count > result.size) result = result.copyOf(result.size * 2)
            chunk.copyInto(result, size, 0, count)
            size += count
            val cleared = call(buffer, "clear", "()Ljava/nio/Buffer;")
            jni.DeleteLocalRef!!(env, cleared)
        }
    }
    result.copyOf(size)
}

private fun decodeSvg(bytes: ByteArray): ImageBitmap? = Data.makeFromBytes(bytes).use { data ->
    SVGDOM(data).use { svg ->
        val dimension = 384
        val size = dimension.toFloat()
        val intrinsic = svg.root?.use { it.getIntrinsicSize(SVGLengthContext(size, size)) } ?: return null
        svg.setContainerSize(size, size)
        Surface.makeRasterN32Premul(dimension, dimension).use { target ->
            target.canvas.clear(0)
            val scale = size / maxOf(intrinsic.x, intrinsic.y).takeIf { it > 0f }.let { it ?: size }
            target.canvas.scale(scale, scale)
            svg.render(target.canvas)
            target.makeImageSnapshot().use { it.toComposeImageBitmap() }
        }
    }
}
