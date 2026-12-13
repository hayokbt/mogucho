package com.example.device_side.a_android.data.settings

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStore
import java.net.URI
import kotlinx.coroutines.flow.map

private val Context.localSettings by preferencesDataStore(name = "app_settings")

data class SettingsState(val apiBaseUrl: String = "", val onboardingCompleted: Boolean = false, val themeMode: String = "light")

class AppSettings(context: Context, private val store: androidx.datastore.core.DataStore<Preferences> = context.applicationContext.localSettings) {
    private val url = stringPreferencesKey("api_base_url")
    private val onboarded = booleanPreferencesKey("onboarding_completed")
    private val theme = stringPreferencesKey("theme_mode")
    val flow = store.data.map { SettingsState(it[url] ?: "", it[onboarded] ?: false, it[theme] ?: "light") }
    suspend fun completeOnboarding() { store.edit { it[onboarded] = true } }
    suspend fun save(baseUrl: String, themeMode: String) {
        require(themeMode in listOf("light", "dark", "system"))
        val normalized = normalizeBaseUrl(baseUrl)
        store.edit { it[url] = normalized; it[theme] = themeMode }
    }
    companion object {
        fun normalizeBaseUrl(value: String): String {
            if (value.isBlank()) return ""
            val uri = URI(value.trim())
            require(uri.scheme in listOf("http", "https") && !uri.host.isNullOrBlank() &&
                uri.rawUserInfo == null && uri.rawQuery == null && uri.rawFragment == null) { "http(s)の接続先URLを入力してください。" }
            return uri.toString().trimEnd('/') + "/"
        }
    }
}
