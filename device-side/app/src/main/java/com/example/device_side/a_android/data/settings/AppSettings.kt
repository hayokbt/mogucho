package com.example.device_side.a_android.data.settings

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStore
import java.net.URI
import kotlinx.coroutines.flow.map

private val Context.localSettings by preferencesDataStore(name = "app_settings")

data class SettingsState(val apiBaseUrl: String = "", val onboardingCompleted: Boolean = false, val themeMode: String = "light",
    val apiServiceName: String? = null)

class AppSettings(context: Context, private val store: androidx.datastore.core.DataStore<Preferences> = context.applicationContext.localSettings) {
    private val url = stringPreferencesKey("api_base_url")
    private val onboarded = booleanPreferencesKey("onboarding_completed")
    private val theme = stringPreferencesKey("theme_mode")
    private val service = stringPreferencesKey("api_service_name")
    val flow = store.data.map { SettingsState(it[url] ?: "", it[onboarded] ?: false, it[theme] ?: "light", it[service]) }
    suspend fun completeOnboarding() { store.edit { it[onboarded] = true } }
    suspend fun save(baseUrl: String, themeMode: String, serviceName: String? = null) {
        require(themeMode in listOf("light", "dark", "system"))
        require(serviceName == null || (serviceName.isNotBlank() && serviceName.toByteArray(Charsets.UTF_8).size <= 63))
        val normalized = normalizeBaseUrl(baseUrl)
        require(serviceName == null || normalized.isNotBlank())
        store.edit {
            it[url] = normalized; it[theme] = themeMode
            if (serviceName == null) it.remove(service) else it[service] = serviceName
        }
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
