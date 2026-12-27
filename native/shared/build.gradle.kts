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
    kotlin("multiplatform")
    kotlin("plugin.compose")
    kotlin("plugin.serialization")
    id("org.jetbrains.compose")
    id("com.android.kotlin.multiplatform.library")
}

val fork = rootProject.projectDir.parentFile
apply(from = rootProject.file("gradle/compose-native.gradle.kts"))

// Material Icons is source compatible, but has no Android Native artifact. Compile
// the same small set of vector definitions referenced by the fork's NiaIcons.
val iconSources = configurations.create("iconSources") { isTransitive = false }
dependencies {
    iconSources("androidx.compose.material:material-icons-core:1.7.8:sources@jar")
    iconSources("androidx.compose.material:material-icons-extended:1.7.8:sources@jar")
}

val niaSources = tasks.register<Sync>("niaSources") {
    into(layout.buildDirectory.dir("nia/kotlin"))
    from(fork.resolve("core/designsystem/src/main/kotlin")) {
        include("**/theme/*.kt", "**/icon/NiaIcons.kt", "**/component/scrollbar/*.kt")
        exclude("**/theme/AndroidTheme.kt")
        listOf("Background", "Button", "Chip", "IconButton", "LoadingWheel", "Navigation", "Tag")
            .forEach { include("**/component/$it.kt") }
    }
    from(fork.resolve("core/navigation/src/main/kotlin")) { include("**/Navigator.kt") }
    from(fork.resolve("feature")) {
        include("*/api/src/main/kotlin/**/*NavKey.kt")
        include("*/impl/src/main/kotlin/**/OnboardingUiState.kt")
        include("*/impl/src/main/kotlin/**/SearchResultUiState.kt")
        include("*/impl/src/main/kotlin/**/TabContent.kt")
    }
    from(iconSources.elements.map { jars -> jars.map { zipTree(it.asFile) } }) {
        val base = "commonMain/androidx/compose/material/icons"
        include("$base/Icons.kt", "$base/filled/MoreVert.kt")
        listOf("ArrowBack", "ShortText").forEach { include("$base/automirrored/rounded/$it.kt") }
        listOf("Bookmarks", "Upcoming").forEach { include("$base/outlined/$it.kt") }
        listOf("Add", "Bookmark", "BookmarkBorder", "Bookmarks", "Check", "Close", "Grid3x3",
            "Person", "Search", "Settings", "Upcoming", "ViewDay").forEach { include("$base/rounded/$it.kt") }
    }
}

// Stage the fork's demo fixtures, strings and illustrations as Compose resources.
val niaResources = tasks.register<Sync>("niaResources") {
    into(layout.buildDirectory.dir("nia/resources"))
    from(fork.resolve("core/network/src/main/assets")) {
        include("news.json", "topics.json")
        into("files")
    }
    from(fork.resolve("LICENSE")) {
        into("files/licenses")
        rename { "NIA-LICENSE" }
    }
    from(rootProject.file(providers.gradleProperty("compose.repo").getOrElse("../../compose-android-native/maven"))) {
        include("COMPOSE-LICENSE.txt", "LICENSE", "NOTICE", "SKIA-LICENSE")
        into("files/licenses")
    }
    listOf("app", "core/ui", "core/designsystem", "feature/foryou/api", "feature/bookmarks/api",
        "feature/interests/api", "feature/search/api", "feature/topic/api", "feature/settings/impl")
        .forEach { module ->
            from(fork.resolve("$module/src/main/res")) {
                include("values/strings.xml")
                if (module != "app") include("drawable/*.xml")
                rename("strings.xml", module.replace('/', '_') + ".xml")
            }
        }
}

compose {
    resources {
        packageOfResClass = "com.google.samples.apps.nowinandroid.resources"
        generateResClass = always
        customDirectory("commonMain", layout.dir(niaResources.map { it.destinationDir }))
    }
    dependencyCompatibility {
        listOf("animation", "components", "foundation", "material", "material3", "runtime", "ui")
            .forEach { exclude("org.jetbrains.compose.$it") }
    }
}

kotlin {
    android {
        namespace = "com.google.samples.apps.nowinandroid.shared"
        compileSdk { version = release(37) { minorApiLevel = 2 } }
        minSdk = 24
        androidResources.enable = true
    }
    sourceSets.commonMain {
        kotlin.srcDir(niaSources)
        dependencies {
            implementation("org.jetbrains.compose.material3:material3:1.13.0")
            implementation("org.jetbrains.compose.material3:material3-adaptive-navigation-suite:1.13.0")
            implementation("org.jetbrains.compose.material3.adaptive:adaptive-navigation3:1.3.0")
            implementation("org.jetbrains.androidx.navigation3:navigation3-ui:1.2.0")
            implementation("org.jetbrains.compose.components:components-resources:1.13.0")
            implementation("org.jetbrains.compose.ui:ui-tooling-preview:1.13.0")
            api(project(":data"))
            implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
            implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.10.2")
        }
    }
}
