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

package com.google.samples.apps.nowinandroid.data

import kotlinx.cinterop.ExperimentalForeignApi
import kotlinx.cinterop.addressOf
import kotlinx.cinterop.convert
import kotlinx.cinterop.usePinned
import platform.posix.SEEK_END
import platform.posix.SEEK_SET
import platform.posix.fclose
import platform.posix.fopen
import platform.posix.fread
import platform.posix.fseek
import platform.posix.ftell

@OptIn(ExperimentalForeignApi::class)
internal actual fun fixture(name: String): String {
    val file = checkNotNull(fopen(name, "rb")) { "Missing fixture $name in the test directory" }
    try {
        check(fseek(file, 0, SEEK_END) == 0)
        val bytes = ByteArray(ftell(file).toInt())
        check(fseek(file, 0, SEEK_SET) == 0)
        val count = bytes.usePinned { fread(it.addressOf(0), 1.convert(), bytes.size.convert(), file) }
        check(count.toInt() == bytes.size)
        return bytes.decodeToString()
    } finally {
        fclose(file)
    }
}
