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
import com.google.samples.apps.nowinandroid.core.model.data.FollowableTopic
import com.google.samples.apps.nowinandroid.core.model.data.NewsResource
import com.google.samples.apps.nowinandroid.core.model.data.ThemeBrand
import com.google.samples.apps.nowinandroid.core.model.data.Topic
import com.google.samples.apps.nowinandroid.core.model.data.UserData
import com.google.samples.apps.nowinandroid.core.model.data.UserSearchResult
import com.google.samples.apps.nowinandroid.core.model.data.mapToUserNewsResources
import com.google.samples.apps.nowinandroid.core.network.model.NetworkNewsResource
import com.google.samples.apps.nowinandroid.core.network.model.NetworkTopic
import com.google.samples.apps.nowinandroid.core.network.model.asExternalModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json

private val json = Json { ignoreUnknownKeys = true }

/** The demo API is immutable. Read it once, retaining asset order for onboarding. */
class Catalog private constructor(val topics: List<Topic>, val news: List<NewsResource>) {
    private val topicIndex = topics.map { "${it.name} ${it.shortDescription} ${it.longDescription}".lowercase() }
    private val newsIndex = news.map { "${it.title} ${it.content}".lowercase() }

    fun search(query: String, user: UserData): UserSearchResult {
        val term = query.trim().lowercase()
        if (term.length < 2) return UserSearchResult()
        return UserSearchResult(
            topics = topics.filterIndexed { index, _ -> term in topicIndex[index] }
                .map { FollowableTopic(it, it.id in user.followedTopics) },
            newsResources = news.filterIndexed { index, _ -> term in newsIndex[index] }
                .mapToUserNewsResources(user),
        )
    }

    fun forYou(user: UserData) = news.filter { item ->
        item.topics.any { it.id in user.followedTopics }
    }.mapToUserNewsResources(user)

    fun bookmarks(user: UserData) = news.filter { it.id in user.bookmarkedNewsResources }
        .mapToUserNewsResources(user)

    fun forTopic(id: String, user: UserData) = news.filter { article ->
        article.topics.any { it.id == id }
    }.mapToUserNewsResources(user)

    companion object {
        fun decode(topicsJson: String, newsJson: String): Catalog {
            val topics = json.decodeFromString<List<NetworkTopic>>(topicsJson)
                .map(NetworkTopic::asExternalModel)
            val byId = topics.associateBy(Topic::id)
            val news = json.decodeFromString<List<NetworkNewsResource>>(newsJson)
                .map {
                    NewsResource(
                        id = it.id,
                        title = it.title,
                        content = it.content,
                        url = it.url,
                        headerImageUrl = it.headerImageUrl,
                        publishDate = it.publishDate,
                        type = it.type,
                        // Room returns the original cross-reference rows in string ID order.
                        topics = it.topics.sorted().map(byId::getValue),
                    )
                }
                .sortedByDescending { it.publishDate }
            return Catalog(topics, news)
        }
    }
}

/** Only mutable state goes to disk. The JSON format is identical in both APKs. */
@Serializable
data class Preferences(
    val follows: Set<String> = emptySet(),
    val bookmarks: Set<String> = emptySet(),
    val viewed: Set<String> = emptySet(),
    val initialized: Boolean = false,
    val hideOnboarding: Boolean = false,
    val theme: ThemeBrand = ThemeBrand.DEFAULT,
    val darkMode: DarkThemeConfig = DarkThemeConfig.FOLLOW_SYSTEM,
    val dynamicColor: Boolean = false,
    val searches: List<String> = emptyList(),
) {
    fun asUserData() = UserData(
        followedTopics = follows,
        bookmarkedNewsResources = bookmarks,
        viewedNewsResources = viewed,
        shouldHideOnboarding = hideOnboarding,
        themeBrand = theme,
        darkThemeConfig = darkMode,
        useDynamicColor = dynamicColor,
    )
}

/** Mutations are serialized on the UI thread. Android applies disk writes asynchronously. */
class NiaRepository(initial: String?, private val persist: (String) -> Unit) {
    private val state = MutableStateFlow(
        try {
            initial?.let { json.decodeFromString<Preferences>(it) } ?: Preferences()
        } catch (_: SerializationException) {
            Preferences()
        },
    )
    val preferences = state.asStateFlow()

    private fun update(change: Preferences.() -> Preferences) {
        val next = state.value.change()
        if (state.value == next) return
        persist(json.encodeToString(next))
        state.value = next
    }

    // OfflineFirstNewsRepository treats existing articles as read on the first sync.
    // Subsequent catalog updates must leave genuinely new articles unread.
    fun initializeCatalog(news: List<NewsResource>) = update {
        if (initialized) this else copy(initialized = true, viewed = viewed + news.map { it.id })
    }

    fun follow(id: String, selected: Boolean) = update {
        val next = if (selected) follows + id else follows - id
        copy(follows = next, hideOnboarding = hideOnboarding && next.isNotEmpty())
    }

    fun finishOnboarding() = update { copy(hideOnboarding = follows.isNotEmpty()) }

    fun bookmark(id: String, selected: Boolean) = update {
        copy(bookmarks = if (selected) bookmarks + id else bookmarks - id)
    }

    fun viewed(id: String) = update { copy(viewed = viewed + id) }

    fun recordSearch(input: String) = update {
        val query = input.trim()
        if (query.isEmpty()) this else copy(searches = (listOf(query) + (searches - query)).take(10))
    }

    fun clearSearches() = update { copy(searches = emptyList()) }

    fun theme(value: ThemeBrand) = update { copy(theme = value) }

    fun darkMode(value: DarkThemeConfig) = update { copy(darkMode = value) }

    fun dynamicColor(value: Boolean) = update { copy(dynamicColor = value) }
}

private const val NEWS_LINK = "https://www.nowinandroid.apps.samples.google.com/foryou/"

fun linkedNewsId(uri: String?): String? {
    if (uri == null || !uri.startsWith(NEWS_LINK)) return null
    return uri.removePrefix(NEWS_LINK).substringBefore('?').substringBefore('#')
        .takeIf { it.isNotBlank() && '/' !in it }
}
