/*
 * Copyright 2025 The Android Open Source Project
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

@file:Suppress("ktlint:standard:max-line-length")

package com.google.samples.apps.nowinandroid.feature.settings.impl

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalWindowInfo
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties
import com.google.samples.apps.nowinandroid.core.designsystem.component.NiaTextButton
import com.google.samples.apps.nowinandroid.core.designsystem.theme.supportsDynamicTheming
import com.google.samples.apps.nowinandroid.core.model.data.DarkThemeConfig
import com.google.samples.apps.nowinandroid.core.model.data.DarkThemeConfig.DARK
import com.google.samples.apps.nowinandroid.core.model.data.DarkThemeConfig.FOLLOW_SYSTEM
import com.google.samples.apps.nowinandroid.core.model.data.DarkThemeConfig.LIGHT
import com.google.samples.apps.nowinandroid.core.model.data.ThemeBrand
import com.google.samples.apps.nowinandroid.core.model.data.ThemeBrand.ANDROID
import com.google.samples.apps.nowinandroid.core.model.data.ThemeBrand.DEFAULT
import com.google.samples.apps.nowinandroid.data.Preferences
import com.google.samples.apps.nowinandroid.platform.LocalOpenUrl
import com.google.samples.apps.nowinandroid.resources.Res
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_brand_android
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_brand_default
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_brand_guidelines
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dark_mode_config_dark
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dark_mode_config_light
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dark_mode_config_system_default
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dark_mode_preference
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dismiss_dialog_button_text
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dynamic_color_no
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dynamic_color_preference
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_dynamic_color_yes
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_feedback
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_licenses
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_privacy_policy
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_theme
import com.google.samples.apps.nowinandroid.resources.feature_settings_impl_title
import org.jetbrains.compose.resources.stringResource

@Composable
fun SettingsDialog(
    settings: Preferences,
    supportDynamicColor: Boolean = supportsDynamicTheming(),
    onDismiss: () -> Unit,
    onChangeThemeBrand: (themeBrand: ThemeBrand) -> Unit,
    onChangeDynamicColorPreference: (useDynamicColor: Boolean) -> Unit,
    onChangeDarkThemeConfig: (darkThemeConfig: DarkThemeConfig) -> Unit,
) {
    var licenses by rememberSaveable { mutableStateOf(false) }
    if (licenses) {
        LicenseDialog { licenses = false }
        return
    }
    AlertDialog(
        properties = DialogProperties(usePlatformDefaultWidth = false),
        modifier = Modifier.widthIn(max = LocalWindowInfo.current.containerDpSize.width - 80.dp),
        onDismissRequest = { onDismiss() },
        title = {
            Text(
                text = stringResource(Res.string.feature_settings_impl_title),
                style = MaterialTheme.typography.titleLarge,
            )
        },
        text = {
            HorizontalDivider()
            Column(Modifier.verticalScroll(rememberScrollState())) {
                SettingsPanel(
                    settings = settings,
                    supportDynamicColor = supportDynamicColor,
                    onChangeThemeBrand = onChangeThemeBrand,
                    onChangeDynamicColorPreference = onChangeDynamicColorPreference,
                    onChangeDarkThemeConfig = onChangeDarkThemeConfig,
                )
                HorizontalDivider(Modifier.padding(top = 8.dp))
                LinksPanel(onLicenses = { licenses = true })
            }
        },
        confirmButton = {
            NiaTextButton(
                onClick = onDismiss,
                modifier = Modifier.padding(horizontal = 8.dp),
            ) {
                Text(
                    text = stringResource(Res.string.feature_settings_impl_dismiss_dialog_button_text),
                    style = MaterialTheme.typography.labelLarge,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
        },
    )
}

// [ColumnScope] is used for using the [ColumnScope.AnimatedVisibility] extension overload composable.
@Composable
private fun ColumnScope.SettingsPanel(
    settings: Preferences,
    supportDynamicColor: Boolean,
    onChangeThemeBrand: (themeBrand: ThemeBrand) -> Unit,
    onChangeDynamicColorPreference: (useDynamicColor: Boolean) -> Unit,
    onChangeDarkThemeConfig: (darkThemeConfig: DarkThemeConfig) -> Unit,
) {
    SettingsDialogSectionTitle(text = stringResource(Res.string.feature_settings_impl_theme))
    Column(Modifier.selectableGroup()) {
        SettingsDialogThemeChooserRow(
            text = stringResource(Res.string.feature_settings_impl_brand_default),
            selected = settings.theme == DEFAULT,
            onClick = { onChangeThemeBrand(DEFAULT) },
        )
        SettingsDialogThemeChooserRow(
            text = stringResource(Res.string.feature_settings_impl_brand_android),
            selected = settings.theme == ANDROID,
            onClick = { onChangeThemeBrand(ANDROID) },
        )
    }
    AnimatedVisibility(visible = settings.theme == DEFAULT && supportDynamicColor) {
        Column {
            SettingsDialogSectionTitle(text = stringResource(Res.string.feature_settings_impl_dynamic_color_preference))
            Column(Modifier.selectableGroup()) {
                SettingsDialogThemeChooserRow(
                    text = stringResource(Res.string.feature_settings_impl_dynamic_color_yes),
                    selected = settings.dynamicColor,
                    onClick = { onChangeDynamicColorPreference(true) },
                )
                SettingsDialogThemeChooserRow(
                    text = stringResource(Res.string.feature_settings_impl_dynamic_color_no),
                    selected = !settings.dynamicColor,
                    onClick = { onChangeDynamicColorPreference(false) },
                )
            }
        }
    }
    SettingsDialogSectionTitle(text = stringResource(Res.string.feature_settings_impl_dark_mode_preference))
    Column(Modifier.selectableGroup()) {
        SettingsDialogThemeChooserRow(
            text = stringResource(Res.string.feature_settings_impl_dark_mode_config_system_default),
            selected = settings.darkMode == FOLLOW_SYSTEM,
            onClick = { onChangeDarkThemeConfig(FOLLOW_SYSTEM) },
        )
        SettingsDialogThemeChooserRow(
            text = stringResource(Res.string.feature_settings_impl_dark_mode_config_light),
            selected = settings.darkMode == LIGHT,
            onClick = { onChangeDarkThemeConfig(LIGHT) },
        )
        SettingsDialogThemeChooserRow(
            text = stringResource(Res.string.feature_settings_impl_dark_mode_config_dark),
            selected = settings.darkMode == DARK,
            onClick = { onChangeDarkThemeConfig(DARK) },
        )
    }
}

@Composable
private fun SettingsDialogSectionTitle(text: String) {
    Text(
        text = text,
        style = MaterialTheme.typography.titleMedium,
        modifier = Modifier.padding(top = 16.dp, bottom = 8.dp),
    )
}

@Composable
fun SettingsDialogThemeChooserRow(
    text: String,
    selected: Boolean,
    onClick: () -> Unit,
) {
    Row(
        Modifier
            .fillMaxWidth()
            .selectable(
                selected = selected,
                role = Role.RadioButton,
                onClick = onClick,
            )
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RadioButton(
            selected = selected,
            onClick = null,
        )
        Spacer(Modifier.width(8.dp))
        Text(text)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun LinksPanel(onLicenses: () -> Unit) {
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(
            space = 16.dp,
            alignment = Alignment.CenterHorizontally,
        ),
        modifier = Modifier.fillMaxWidth(),
    ) {
        val open = LocalOpenUrl.current
        NiaTextButton(
            onClick = { open(PRIVACY_POLICY_URL) },
        ) {
            Text(text = stringResource(Res.string.feature_settings_impl_privacy_policy))
        }
        NiaTextButton(
            onClick = onLicenses,
        ) {
            Text(text = stringResource(Res.string.feature_settings_impl_licenses))
        }
        NiaTextButton(
            onClick = { open(BRAND_GUIDELINES_URL) },
        ) {
            Text(text = stringResource(Res.string.feature_settings_impl_brand_guidelines))
        }
        NiaTextButton(
            onClick = { open(FEEDBACK_URL) },
        ) {
            Text(text = stringResource(Res.string.feature_settings_impl_feedback))
        }
    }
}

// The native package has no Google Play services OSS license activity. Read the
// notices distributed with the fork and the local Compose repository while offline.
private val licenseFiles = mapOf(
    "Now in Android" to "NIA-LICENSE",
    "Compose Multiplatform" to "COMPOSE-LICENSE.txt",
    "Skiko" to "LICENSE",
    "Skiko notice" to "NOTICE",
    "Skia" to "SKIA-LICENSE",
)

@Composable
private fun LicenseDialog(onDismiss: () -> Unit) {
    var selection by rememberSaveable { mutableStateOf<String?>(null) }
    val title = selection
    val close: () -> Unit = { if (title == null) onDismiss() else selection = null }
    AlertDialog(
        onDismissRequest = close,
        title = { Text(title ?: stringResource(Res.string.feature_settings_impl_licenses)) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                if (title == null) {
                    licenseFiles.keys.forEach { name ->
                        NiaTextButton(onClick = { selection = name }) { Text(name) }
                    }
                } else {
                    val license by produceState("", title) {
                        value = Res.readBytes("files/licenses/${licenseFiles.getValue(title)}").decodeToString()
                    }
                    Text(license, style = MaterialTheme.typography.bodySmall)
                }
            }
        },
        confirmButton = {
            NiaTextButton(onClick = close) {
                Text(stringResource(Res.string.feature_settings_impl_dismiss_dialog_button_text))
            }
        },
    )
}

private const val PRIVACY_POLICY_URL = "https://policies.google.com/privacy"
private const val BRAND_GUIDELINES_URL = "https://developer.android.com/distribute/marketing-tools/brand-guidelines"
private const val FEEDBACK_URL = "https://goo.gle/nia-app-feedback"
