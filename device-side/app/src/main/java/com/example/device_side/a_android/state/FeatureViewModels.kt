package com.example.device_side.a_android.state

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.data.repository.*
import com.example.device_side.a_android.data.settings.*
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.growth.GrowthProgress
import java.time.LocalDate
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

data class LocalUiState(
    val snapshot: LocalSnapshot? = null,
    val settings: SettingsState = SettingsState(),
    val today: LocalDate = JapaneseTime.today(),
    val reference: DietaryReference = DietaryReference(),
    val loading: Boolean = true,
    val loadError: String? = null,
) {
    val profile get() = snapshot?.profile
    val meals get() = snapshot?.meals.orEmpty().sortedByDescending { it.meal.eatenAt }
    fun mealsOn(date: LocalDate) = meals.filter { it.meal.mealDate == date.toString() }
    val todayMeals get() = mealsOn(today)
    val nutrition get() = nutritionSummary(todayMeals)
    val targets get() = reference.targets(profile)
    val growth get() = GrowthProgress(snapshot?.character?.logs.orEmpty().sumOf { it.delta.toLong() })
}

@OptIn(ExperimentalCoroutinesApi::class)
class LocalViewModel(application: Application) : AndroidViewModel(application) {
    private val repository = MealRepository(MealDatabase.get(application))
    private val settings = AppSettings(application)
    private val references = MutableStateFlow(DietaryReference())
    private val reload = MutableStateFlow(0)
    private val _busy = MutableStateFlow(false)
    val busy = _busy.asStateFlow()
    private val _message = MutableStateFlow<String?>(null)
    val message = _message.asStateFlow()
    private val dates = flow { while (currentCoroutineContext().isActive) { emit(JapaneseTime.today()); delay(60_000) } }
    val state = reload.flatMapLatest {
        combine(repository.snapshot, settings.flow, dates, references) { snapshot, preferences, today, reference ->
            LocalUiState(snapshot, preferences, today, reference, loading = false)
        }.catch { emit(LocalUiState(loading = false, loadError = "端末内データを読み込めませんでした。再読み込みしてください。")) }
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), LocalUiState())

    init {
        viewModelScope.launch {
            try { references.value = withContext(Dispatchers.IO) { DietaryReference.load(application) } }
            catch (e: CancellationException) { throw e }
            catch (_: Exception) { _message.value = "栄養基準データを読み込めませんでした。参考値は表示しません。" }
        }
    }
    fun retry() { reload.value++ }
    fun dismissMessage() { _message.value = null }
    fun notify(message: String) { _message.value = message }
    private fun action(block: suspend () -> Unit) {
        if (_busy.value) return
        _busy.value = true
        viewModelScope.launch {
            try { block() }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                _message.value = when (e.message) {
                    "先にプロフィールを登録してください。", "記録が見つかりません。", MealRepository.UNRECOGNIZED_MEAL_MESSAGE -> e.message
                    else -> if (e is IllegalArgumentException) "入力内容を確認してください。"
                        else "保存に失敗しました。もう一度お試しください。"
                }
            }
            finally { _busy.value = false }
        }
    }
    fun saveProfile(profile: ProfileEntity) = action {
        repository.saveProfile(profile)
        settings.completeOnboarding()
        _message.value = "プロフィールを保存しました。"
    }
    fun saveSettings(url: String, theme: String, serviceName: String?) = action {
        settings.save(url, theme, serviceName)
        _message.value = "アプリ設定を保存しました。"
    }
    fun saveMeal(draft: MealDraft, onSaved: (Long) -> Unit) = action {
        val result = repository.saveMeal(draft)
        _message.value = if (result.inserted) "食事を保存しました。+10 XP" else "この解析結果は保存済みです。"
        onSaved(result.id)
    }
    fun editMeal(id: Long, name: String?, type: String, eatenAt: Long, onSaved: () -> Unit) = action {
        repository.editMeal(id, name, type, eatenAt)
        _message.value = "記録を更新しました。"
        onSaved()
    }
    fun deleteMeal(id: Long, onDeleted: () -> Unit) = action {
        val path = state.value.meals.firstOrNull { it.meal.mealId == id }?.meal?.imagePath
        repository.deleteMeal(id)
        withContext(Dispatchers.IO) { com.example.device_side.a_android.camera.MealPhotos(getApplication()).delete(path) }
        _message.value = "記録を削除し、この食事の経験値を取り消しました。"
        onDeleted()
    }
}
