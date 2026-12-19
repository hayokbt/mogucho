package com.example.device_side.a_android.state

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.viewModelScope
import com.example.device_side.a_android.camera.MealPhotos
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.network.*
import java.io.File
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

data class RemoteState<T>(val loading: Boolean = false, val data: T? = null, val error: String? = null,
    val errorCode: String? = null)
class RemoteViewModel(application: Application, private val saved: SavedStateHandle) : AndroidViewModel(application) {
    private val api = ApiClient()
    private val discovery = LanDiscovery(application)
    private val endpoints = LanEndpointResolver(discovery)
    private val photos = MealPhotos(application)
    private val repository = MealRepository(MealDatabase.get(application))
    val photo = saved.getStateFlow<String?>("pending_photo", null)
    private val _analysis = MutableStateFlow(RemoteState<Analysis>())
    val analysis = _analysis.asStateFlow()
    private val _recommendations = MutableStateFlow(RemoteState<List<Recommendation>>())
    val recommendations = _recommendations.asStateFlow()
    private val _recipe = MutableStateFlow(RemoteState<RecipeDetail>())
    val recipe = _recipe.asStateFlow()
    private val _health = MutableStateFlow(RemoteState<Health>())
    val health = _health.asStateFlow()
    private val _servers = MutableStateFlow(RemoteState<List<LanServer>>())
    val servers = _servers.asStateFlow()
    private var discoveryJob: Job? = null
    private var analysisJob: Job? = null
    private var recommendationsJob: Job? = null
    private var recipeJob: Job? = null
    private var healthJob: Job? = null
    init {
        viewModelScope.launch(Dispatchers.IO) {
            val snapshot = repository.snapshot.filterNotNull().first()
            photos.cleanup((snapshot.meals.mapNotNull { it.meal.imagePath } + listOfNotNull(photo.value)).toSet())
        }
    }
    fun captured(path: String) {
        discardPhoto()
        saved["pending_photo"] = path
    }
    fun discardPhoto() {
        cancelAnalysis()
        val old = photo.value
        saved["pending_photo"] = null
        _analysis.value = RemoteState()
        viewModelScope.launch(Dispatchers.IO) { photos.delete(old) }
    }
    fun markSaved(keepPhoto: Boolean) {
        val old = photo.value
        saved["pending_photo"] = null
        _analysis.value = RemoteState()
        if (!keepPhoto) viewModelScope.launch(Dispatchers.IO) { photos.delete(old) }
    }
    private suspend fun <T> load(target: MutableStateFlow<RemoteState<T>>, block: suspend () -> T) {
        target.value = RemoteState(loading = true)
        try { target.value = RemoteState(data = block()) }
        catch (e: CancellationException) { throw e }
        catch (e: Exception) { target.value = RemoteState(error = if (e is ApiException) e.message else "処理に失敗しました。設定やネットワークを確認して再試行してください。",
            errorCode = (e as? ApiException)?.code) }
    }
    fun analyze(base: String, serviceName: String? = null) {
        if (analysisJob?.isActive == true) return
        val file = photo.value?.let(::File)
        if (file?.isFile != true) { _analysis.value = RemoteState(error = "写真が見つかりません。撮り直してください。"); return }
        analysisJob = viewModelScope.launch { load(_analysis) { api.analyze(endpoints.resolve(base, serviceName), file) } }
    }
    fun cancelAnalysis() { analysisJob?.cancel(); analysisJob = null; _analysis.value = _analysis.value.copy(loading = false) }
    fun recommend(base: String, state: LocalUiState, dishes: Int, limit: Int, limits: Map<String, Double> = emptyMap()) {
        recommendationsJob?.cancel()
        recommendationsJob = viewModelScope.launch { load(_recommendations) { api.recommendations(endpoints.resolve(base, state.settings.apiServiceName), ApiCodec.recommendationRequest(state, dishes, limit, limits)) } }
    }
    fun cancelRecommendations() { recommendationsJob?.cancel(); _recommendations.value = _recommendations.value.copy(loading = false) }
    fun recipe(base: String, id: String, serviceName: String? = null) {
        recipeJob?.cancel()
        recipeJob = viewModelScope.launch { load(_recipe) { api.recipe(endpoints.resolve(base, serviceName), id).also { require(it.id == id) } } }
    }
    fun cancelRecipe() { recipeJob?.cancel(); _recipe.value = _recipe.value.copy(loading = false) }
    fun health(base: String, serviceName: String? = null) {
        healthJob?.cancel()
        healthJob = viewModelScope.launch { load(_health) { api.health(endpoints.resolve(base, serviceName)) } }
    }
    fun discoverServers() {
        discoveryJob?.cancel()
        discoveryJob = viewModelScope.launch {
            _servers.value = RemoteState(loading = true, data = emptyList())
            try {
                withTimeoutOrNull(8_000) {
                    discovery.servers().collect { _servers.value = RemoteState(loading = true, data = it) }
                }
                _servers.value = _servers.value.copy(loading = false, error =
                    if (_servers.value.data.isNullOrEmpty()) "サーバーが見つかりません。同じLANでPCのLAN用サーバーを起動してください。" else null)
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) { _servers.value = RemoteState(error = "検索できませんでした。LANの許可とWi-Fi接続を確認して再試行してください。") }
        }
    }
    fun stopDiscovery() { discoveryJob?.cancel(); _servers.value = _servers.value.copy(loading = false) }
}
