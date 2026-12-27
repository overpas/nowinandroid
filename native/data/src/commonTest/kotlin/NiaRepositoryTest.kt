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

import com.google.samples.apps.nowinandroid.core.model.data.DarkThemeConfig
import com.google.samples.apps.nowinandroid.core.model.data.ThemeBrand
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

internal expect fun fixture(name: String): String

class NiaRepositoryTest {
    private var saved: String? = null
    private val repository = NiaRepository(null) { saved = it }
    private val current get() = repository.preferences.value
    private val catalog by lazy {
        Catalog.decode(fixture("topics.json"), fixture("news.json"))
    }

    @Test
    fun demoBenchmarkFeedUsesOriginalAssets() {
        assertEquals(19, catalog.topics.size)
        assertEquals(311, catalog.news.size)
        assertEquals(listOf("Headlines", "UI", "Compose"), catalog.topics.take(3).map { it.name })
        assertTrue(catalog.forYou(current.asUserData()).isEmpty())
        catalog.topics.take(3).forEach { repository.follow(it.id, true) }
        val feed = catalog.forYou(current.asUserData())
        assertEquals(131, feed.size)
        assertEquals(131, feed.map { it.id }.distinct().size)
        assertTrue(feed.zipWithNext().all { (a, b) -> a.publishDate >= b.publishDate })
        assertTrue(feed.all { it.followableTopics.any { it.isFollowed } })
        assertEquals(55, catalog.forTopic("3", current.asUserData()).size)
        assertEquals(
            listOf("Headlines", "Wear OS", "Compose"),
            feed.first().followableTopics.map { it.topic.name },
        )
    }

    @Test
    fun firstSyncMarksOnlyHistoricalNewsAsRead() {
        val historical = catalog.news.drop(1)
        repository.initializeCatalog(historical)
        assertEquals(historical.map { it.id }.toSet(), current.viewed)
        val restored = NiaRepository(saved) { saved = it }
        restored.initializeCatalog(catalog.news)
        val newId = catalog.news.first().id
        assertFalse(newId in restored.preferences.value.viewed)
        restored.viewed(newId)
        assertEquals(catalog.news.size, restored.preferences.value.viewed.size)
    }

    @Test
    fun lastUnfollowReopensOnboarding() {
        repository.finishOnboarding()
        assertFalse(current.hideOnboarding)
        repository.follow("1", true)
        repository.follow("3", true)
        repository.finishOnboarding()
        repository.follow("1", false)
        assertTrue(current.hideOnboarding)
        repository.follow("3", false)
        assertFalse(current.hideOnboarding)
    }

    @Test
    fun settingsBookmarksReadStatusAndSearchHistorySurviveRestart() {
        repository.theme(ThemeBrand.ANDROID)
        repository.darkMode(DarkThemeConfig.DARK)
        repository.dynamicColor(true)
        repository.follow("3", true)
        repository.finishOnboarding()
        repository.viewed("1")
        repository.bookmark("1", true)
        repository.recordSearch("Résumé 🎉")
        val restored = NiaRepository(saved) {}.preferences.value
        assertEquals(current, restored)
        val item = catalog.bookmarks(restored.asUserData()).single()
        assertTrue(item.isSaved && item.hasBeenViewed)
        repository.bookmark(item.id, false)
        assertTrue(catalog.bookmarks(current.asUserData()).isEmpty())
        repository.bookmark(item.id, true)
        assertEquals(item, catalog.bookmarks(current.asUserData()).single())
    }

    @Test
    fun searchAcrossTopicDetailsAndNewsIsCaseInsensitive() {
        repository.follow("3", true)
        val user = current.asUserData()
        assertTrue(catalog.search(" a ", user).newsResources.isEmpty())
        val result = catalog.search(" CoMpoSe ", user)
        assertTrue(result.topics.single { it.topic.name == "Compose" }.isFollowed)
        assertTrue(result.newsResources.any { "Compose" in it.title })
        assertTrue(catalog.search("l10n", user).topics.any { it.topic.name == "UI" })
    }

    @Test
    fun recentSearchesAreDistinctMostRecentFirstAndBounded() {
        repeat(12) { repository.recordSearch("Query $it") }
        repository.recordSearch("Query 9")
        repository.recordSearch("   ")
        assertEquals(10, current.searches.size)
        assertEquals(listOf("Query 9", "Query 11", "Query 10"), current.searches.take(3))
        assertEquals(1, current.searches.count { it == "Query 9" })
        repository.clearSearches()
        assertTrue(current.searches.isEmpty())
    }

    @Test
    fun damagedStateAndUnknownFieldsAreTolerated() {
        assertEquals(Preferences(), NiaRepository("{broken") {}.preferences.value)
        val prefs = NiaRepository("""{"follows":["3"], "future":42}""") {}.preferences.value
        assertEquals(setOf("3"), prefs.follows)
    }

    @Test
    fun deepLinksOnlyAcceptTheDemoNewsPath() {
        val base = "https://www.nowinandroid.apps.samples.google.com/foryou/"
        assertEquals("2", linkedNewsId("${base}2?from=notification"))
        assertNull(linkedNewsId(null))
        assertNull(linkedNewsId(base))
        assertNull(linkedNewsId("${base}2/3"))
        assertNull(linkedNewsId("https://example.org/foryou/2"))
    }
}
