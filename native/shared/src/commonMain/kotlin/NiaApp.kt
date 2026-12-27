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

@file:OptIn(androidx.compose.material3.adaptive.ExperimentalMaterial3AdaptiveApi::class)

package com.google.samples.apps.nowinandroid

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.adaptive.navigation3.ListDetailSceneStrategy
import androidx.compose.material3.adaptive.navigation3.rememberListDetailSceneStrategy
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import androidx.navigation3.runtime.NavKey
import androidx.navigation3.runtime.entryProvider
import androidx.navigation3.ui.NavDisplay
import com.google.samples.apps.nowinandroid.core.designsystem.component.LocalOnline
import com.google.samples.apps.nowinandroid.core.designsystem.component.NiaBackground
import com.google.samples.apps.nowinandroid.core.designsystem.component.NiaGradientBackground
import com.google.samples.apps.nowinandroid.core.designsystem.component.NiaLoadingWheel
import com.google.samples.apps.nowinandroid.core.designsystem.component.NiaNavigationSuiteScaffold
import com.google.samples.apps.nowinandroid.core.designsystem.component.NiaTopAppBar
import com.google.samples.apps.nowinandroid.core.designsystem.icon.NiaIcons
import com.google.samples.apps.nowinandroid.core.designsystem.theme.GradientColors
import com.google.samples.apps.nowinandroid.core.designsystem.theme.LocalGradientColors
import com.google.samples.apps.nowinandroid.core.designsystem.theme.NiaTheme
import com.google.samples.apps.nowinandroid.core.model.data.DarkThemeConfig
import com.google.samples.apps.nowinandroid.core.model.data.FollowableTopic
import com.google.samples.apps.nowinandroid.core.model.data.ThemeBrand
import com.google.samples.apps.nowinandroid.core.navigation.Navigator
import com.google.samples.apps.nowinandroid.core.navigation.rememberNavigationState
import com.google.samples.apps.nowinandroid.core.navigation.toEntries
import com.google.samples.apps.nowinandroid.core.ui.NewsFeedUiState
import com.google.samples.apps.nowinandroid.data.Catalog
import com.google.samples.apps.nowinandroid.data.NiaRepository
import com.google.samples.apps.nowinandroid.data.Preferences
import com.google.samples.apps.nowinandroid.data.linkedNewsId
import com.google.samples.apps.nowinandroid.feature.bookmarks.api.navigation.BookmarksNavKey
import com.google.samples.apps.nowinandroid.feature.bookmarks.impl.BookmarksScreen
import com.google.samples.apps.nowinandroid.feature.foryou.api.navigation.ForYouNavKey
import com.google.samples.apps.nowinandroid.feature.foryou.impl.ForYouScreen
import com.google.samples.apps.nowinandroid.feature.foryou.impl.OnboardingUiState
import com.google.samples.apps.nowinandroid.feature.interests.api.navigation.InterestsNavKey
import com.google.samples.apps.nowinandroid.feature.interests.impl.InterestsDetailPlaceholder
import com.google.samples.apps.nowinandroid.feature.interests.impl.TopicsTabContent
import com.google.samples.apps.nowinandroid.feature.search.api.navigation.SearchNavKey
import com.google.samples.apps.nowinandroid.feature.search.impl.SearchResultUiState
import com.google.samples.apps.nowinandroid.feature.search.impl.SearchScreen
import com.google.samples.apps.nowinandroid.feature.settings.impl.SettingsDialog
import com.google.samples.apps.nowinandroid.feature.topic.api.navigation.TopicNavKey
import com.google.samples.apps.nowinandroid.feature.topic.api.navigation.navigateToTopic
import com.google.samples.apps.nowinandroid.feature.topic.impl.TopicScreen
import com.google.samples.apps.nowinandroid.platform.LocalNiaHost
import com.google.samples.apps.nowinandroid.platform.LocalOpenUrl
import com.google.samples.apps.nowinandroid.platform.NiaHost
import com.google.samples.apps.nowinandroid.resources.Res
import com.google.samples.apps.nowinandroid.resources.app_name
import com.google.samples.apps.nowinandroid.resources.feature_bookmarks_api_removed
import com.google.samples.apps.nowinandroid.resources.feature_bookmarks_api_title
import com.google.samples.apps.nowinandroid.resources.feature_bookmarks_api_undo
import com.google.samples.apps.nowinandroid.resources.feature_foryou_api_loading
import com.google.samples.apps.nowinandroid.resources.feature_foryou_api_title
import com.google.samples.apps.nowinandroid.resources.feature_interests_api_title
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_top_app_bar_action_icon_description
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_top_app_bar_navigation_icon_description
import com.google.samples.apps.nowinandroid.resources.not_connected
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.jetbrains.compose.resources.StringResource
import org.jetbrains.compose.resources.stringResource

private data class Destination(
    val label: StringResource,
    val icon: ImageVector,
    val selected: ImageVector = icon,
    val title: StringResource = label,
)

private val home = ForYouNavKey()
private val interests = InterestsNavKey(null)
private val destinations = mapOf(
    home to Destination(Res.string.feature_foryou_api_title, NiaIcons.UpcomingBorder, NiaIcons.Upcoming, Res.string.app_name),
    BookmarksNavKey to Destination(Res.string.feature_bookmarks_api_title, NiaIcons.BookmarksBorder, NiaIcons.Bookmarks),
    interests to Destination(Res.string.feature_interests_api_title, NiaIcons.Grid3x3),
)

@Composable
fun NiaApp(host: NiaHost) {
    val repository = remember(host) { NiaRepository(host.readPreferences(), host::writePreferences) }
    val settings by repository.preferences.collectAsState()
    val dark = when (settings.darkMode) {
        DarkThemeConfig.DARK -> true
        DarkThemeConfig.LIGHT -> false
        DarkThemeConfig.FOLLOW_SYSTEM -> isSystemInDarkTheme()
    }
    LaunchedEffect(host, dark) { host.setSystemBars(dark) }
    val catalog by produceState<Catalog?>(null, repository) {
        value = withContext(Dispatchers.Default) {
            Catalog.decode(
                Res.readBytes("files/topics.json").decodeToString(),
                Res.readBytes("files/news.json").decodeToString(),
            )
        }.also { repository.initializeCatalog(it.news) }
    }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    val online by produceState(remember(host) { host.isOnline() }, host, lifecycle) {
        lifecycle.repeatOnLifecycle(Lifecycle.State.STARTED) {
            while (true) {
                value = host.isOnline()
                delay(5_000)
            }
        }
    }
    val snackbar = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    val handler = LocalUriHandler.current
    val open: (String) -> Unit = remember(handler) {
        { url ->
            try {
                handler.openUri(url)
            } catch (_: IllegalArgumentException) {
                scope.launch {
                    snackbar.currentSnackbarData?.dismiss()
                    snackbar.showSnackbar("No app can open this link")
                }
            }
        }
    }
    CompositionLocalProvider(LocalNiaHost provides host, LocalOnline provides online, LocalOpenUrl provides open) {
        NiaTheme(
            darkTheme = dark,
            androidTheme = settings.theme == ThemeBrand.ANDROID,
            disableDynamicTheming = !settings.dynamicColor,
        ) {
            NiaBackground {
                val data = catalog
                if (data == null) {
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        NiaLoadingWheel(stringResource(Res.string.feature_foryou_api_loading))
                    }
                } else {
                    NiaContent(data, repository, settings, snackbar)
                    // Wait for the populated composition to draw, including on NativeActivity
                    // where the window can be reported displayed before Skia has submitted a frame.
                    LaunchedEffect(host) {
                        withFrameNanos { }
                        host.reportFullyDrawn()
                    }
                    var handled by rememberSaveable { mutableStateOf(false) }
                    LaunchedEffect(host, data) {
                        if (handled) return@LaunchedEffect
                        handled = true
                        val id = linkedNewsId(host.launchUrl) ?: return@LaunchedEffect
                        data.news.find { it.id == id }?.let {
                            repository.viewed(id)
                            open(it.url)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun NiaContent(
    catalog: Catalog,
    repo: NiaRepository,
    settings: Preferences,
    snackbar: SnackbarHostState,
) {
    val nav = rememberNavigationState(home, destinations.keys)
    val navigator = remember(nav) { Navigator(nav) }
    var showSettings by rememberSaveable { mutableStateOf(false) }
    val online = LocalOnline.current
    val offlineMessage = stringResource(Res.string.not_connected)
    LaunchedEffect(online) {
        if (!online) snackbar.showSnackbar(offlineMessage, duration = SnackbarDuration.Indefinite)
    }
    if (showSettings) {
        SettingsDialog(
            settings = settings,
            onDismiss = { showSettings = false },
            onChangeThemeBrand = repo::theme,
            onChangeDynamicColorPreference = repo::dynamicColor,
            onChangeDarkThemeConfig = repo::darkMode,
        )
    }

    val user = remember(settings) { settings.asUserData() }
    val topics = remember(catalog, settings.follows) {
        catalog.topics.map { FollowableTopic(it, it.id in settings.follows) }
    }
    val feed = remember(catalog, user) { catalog.forYou(user) }
    val saved = remember(catalog, user) { catalog.bookmarks(user) }
    val unread = setOfNotNull<NavKey>(
        home.takeIf { feed.any { !it.hasBeenViewed } },
        BookmarksNavKey.takeIf { saved.any { !it.hasBeenViewed } },
    )

    NiaScaffold(navigator, snackbar, unread, onSettings = { showSettings = true }) {
        val strategy = rememberListDetailSceneStrategy<NavKey>()
        val entries = entryProvider<NavKey> {
            entry<ForYouNavKey> {
                ForYouScreen(
                    isSyncing = false,
                    onboardingUiState = if (settings.hideOnboarding) {
                        OnboardingUiState.NotShown
                    } else {
                        OnboardingUiState.Shown(topics)
                    },
                    feedState = NewsFeedUiState.Success(feed),
                    onTopicCheckedChanged = repo::follow,
                    onTopicClick = navigator::navigateToTopic,
                    saveFollowedTopics = repo::finishOnboarding,
                    onNewsResourcesCheckedChanged = repo::bookmark,
                    onNewsResourceViewed = repo::viewed,
                )
            }
            entry<BookmarksNavKey> {
                val removed = stringResource(Res.string.feature_bookmarks_api_removed)
                val undo = stringResource(Res.string.feature_bookmarks_api_undo)
                val scope = rememberCoroutineScope()
                BookmarksScreen(
                    feedState = NewsFeedUiState.Success(saved),
                    removeFromBookmarks = { id ->
                        repo.bookmark(id, false)
                        scope.launch {
                            snackbar.currentSnackbarData?.dismiss()
                            val result = snackbar.showSnackbar(removed, undo, duration = SnackbarDuration.Short)
                            if (result == SnackbarResult.ActionPerformed) repo.bookmark(id, true)
                        }
                    },
                    onNewsResourceViewed = repo::viewed,
                    onTopicClick = navigator::navigateToTopic,
                )
            }
            entry<InterestsNavKey>(metadata = ListDetailSceneStrategy.listPane { InterestsDetailPlaceholder() }) {
                TopicsTabContent(
                    topics = remember(topics) { topics.sortedBy { it.topic.name } },
                    onTopicClick = navigator::navigateToTopic,
                    onFollowButtonClick = repo::follow,
                    selectedTopicId = (nav.currentKey as? TopicNavKey)?.id,
                )
            }
            entry<TopicNavKey>(metadata = ListDetailSceneStrategy.detailPane()) { key ->
                val topic = topics.first { it.topic.id == key.id }
                TopicScreen(
                    topic = topic,
                    news = remember(key, user) { catalog.forTopic(key.id, user) },
                    showBackButton = true,
                    onBackClick = navigator::goBack,
                    onFollowClick = { repo.follow(key.id, it) },
                    onTopicClick = navigator::navigateToTopic,
                    onBookmarkChanged = repo::bookmark,
                    onNewsResourceViewed = repo::viewed,
                    modifier = Modifier.testTag("topic:${key.id}"),
                )
            }
            entry<SearchNavKey> {
                var query by rememberSaveable { mutableStateOf("") }
                val results = remember(query, user) {
                    if (query.trim().length < 2) {
                        SearchResultUiState.EmptyQuery
                    } else {
                        val items = catalog.search(query, user)
                        SearchResultUiState.Success(items.topics, items.newsResources)
                    }
                }
                SearchScreen(
                    searchQuery = query,
                    recentQueries = settings.searches,
                    searchResultUiState = results,
                    onSearchQueryChanged = { query = it },
                    onSearchTriggered = repo::recordSearch,
                    onClearRecentSearches = repo::clearSearches,
                    onNewsResourcesCheckedChanged = repo::bookmark,
                    onNewsResourceViewed = repo::viewed,
                    onFollowButtonClick = repo::follow,
                    onBackClick = navigator::goBack,
                    onInterestsClick = { navigator.navigate(interests) },
                    onTopicClick = navigator::navigateToTopic,
                )
            }
        }
        NavDisplay(
            entries = nav.toEntries(entries),
            sceneStrategies = listOf(strategy),
            onBack = navigator::goBack,
        )
    }
}

@Composable
private fun NiaScaffold(
    navigator: Navigator,
    snackbar: SnackbarHostState,
    unread: Set<NavKey>,
    onSettings: () -> Unit,
    content: @Composable () -> Unit,
) {
    val nav = navigator.state
    val unreadColor = MaterialTheme.colorScheme.tertiary
    NiaGradientBackground(
        gradientColors = if (nav.currentTopLevelKey == home) LocalGradientColors.current else GradientColors(),
    ) {
        NiaNavigationSuiteScaffold(
            navigationSuiteItems = {
                destinations.forEach { (key, destination) ->
                    item(
                        selected = key == nav.currentTopLevelKey,
                        onClick = { navigator.navigate(key) },
                        icon = { Icon(destination.icon, null) },
                        selectedIcon = { Icon(destination.selected, null) },
                        label = { Text(stringResource(destination.label)) },
                        modifier = Modifier.testTag("NiaNavItem")
                            .then(if (key in unread) notificationDot(unreadColor) else Modifier),
                    )
                }
            },
        ) {
            Scaffold(
                containerColor = Color.Transparent,
                contentColor = MaterialTheme.colorScheme.onBackground,
                contentWindowInsets = WindowInsets(0, 0, 0, 0),
                snackbarHost = { SnackbarHost(snackbar) },
            ) { padding ->
                Column(
                    Modifier.fillMaxSize().padding(padding).consumeWindowInsets(padding)
                        .windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Horizontal)),
                ) {
                    if (nav.isAtTopLevel) {
                        NiaTopAppBar(
                            title = stringResource(destinations.getValue(nav.currentTopLevelKey).title),
                            navigationIcon = NiaIcons.Search,
                            navigationIconContentDescription = stringResource(Res.string.feature_settings_impl_top_app_bar_navigation_icon_description),
                            actionIcon = NiaIcons.Settings,
                            actionIconContentDescription = stringResource(Res.string.feature_settings_impl_top_app_bar_action_icon_description),
                            colors = TopAppBarDefaults.topAppBarColors(containerColor = Color.Transparent),
                            onActionClick = onSettings,
                            onNavigationClick = { navigator.navigate(SearchNavKey) },
                        )
                    }
                    val insets = if (nav.isAtTopLevel) {
                        WindowInsets.safeDrawing.only(WindowInsetsSides.Top)
                    } else {
                        WindowInsets(0, 0, 0, 0)
                    }
                    Box(Modifier.consumeWindowInsets(insets)) { content() }
                }
            }
        }
    }
}

private fun notificationDot(color: Color): Modifier = Modifier.drawWithContent {
    drawContent()
    drawCircle(
        color,
        radius = 5.dp.toPx(),
        center = center + Offset(64.dp.toPx() * .45f, 32.dp.toPx() * -.45f - 6.dp.toPx()),
    )
}
