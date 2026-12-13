package com.example.device_side.a_android.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.device_side.a_android.state.LocalViewModel
import com.example.device_side.a_android.ui.screens.*
import kotlinx.coroutines.delay
import java.util.UUID

internal enum class MealPage {
    Home, Camera, Confirm, Loading, Result, Failure,
    History, MealDetail, Budget, Recommendations, RecipeDetail, BudgetUnset, RecommendationsEmpty,
    Growth, Profile, Nutrition, BudgetSettings, MealEdit, Settings,
}

private fun pageName(page: MealPage): String = when (page) {
    MealPage.Home -> "ホーム"; MealPage.Camera -> "撮影（デモ）"
    MealPage.Confirm -> "写真確認（デモ）"; MealPage.Loading -> "解析中（デモ）"
    MealPage.Result -> "解析結果（サンプル）"; MealPage.Failure -> "解析失敗（デモ）"
    MealPage.History -> "食事履歴"; MealPage.MealDetail -> "食事詳細"
    MealPage.Budget -> "食費・予算"; MealPage.Recommendations -> "推薦（サンプル）"
    MealPage.RecipeDetail -> "料理詳細"; MealPage.BudgetUnset -> "予算未設定（デモ）"
    MealPage.RecommendationsEmpty -> "推薦候補なし（デモ）"; MealPage.Growth -> "育成"
    MealPage.Profile -> "プロフィール"; MealPage.Nutrition -> "今日の栄養"
    MealPage.BudgetSettings -> "予算設定"; MealPage.MealEdit -> "記録編集"; MealPage.Settings -> "アプリ設定"
}

/** 保存データと画面をつなぐ。API・撮影は未接続で、解析結果は明示したサンプルのみ。 */
@Composable
internal fun MealDesignApp(modifier: Modifier = Modifier, model: LocalViewModel = viewModel()) {
    val state by model.state.collectAsStateWithLifecycle()
    val busy by model.busy.collectAsStateWithLifecycle()
    val message by model.message.collectAsStateWithLifecycle()
    var page by rememberSaveable { mutableStateOf(MealPage.Home) }
    var showPages by rememberSaveable { mutableStateOf(false) }
    var selectedMealId by rememberSaveable { mutableStateOf(0L) }
    var selectedRecipeId by rememberSaveable { mutableStateOf("chicken") }
    var analysisId by rememberSaveable { mutableStateOf(UUID.randomUUID().toString()) }
    var budgetSettingsReturn by rememberSaveable { mutableStateOf(MealPage.Budget) }
    val onBudgetSettings = { budgetSettingsReturn = page; page = MealPage.BudgetSettings }
    val onGrowth = { page = MealPage.Growth }
    val onNavigate: (MealPage) -> Unit = { page = it }
    val onBack: () -> Unit = {
        page = when (page) {
            MealPage.BudgetSettings -> budgetSettingsReturn
            MealPage.MealEdit -> MealPage.MealDetail
            MealPage.Settings -> MealPage.Profile
            MealPage.MealDetail -> MealPage.History
            MealPage.RecipeDetail -> MealPage.Recommendations
            MealPage.Confirm -> MealPage.Camera
            MealPage.Loading, MealPage.Result, MealPage.Failure -> MealPage.Confirm
            else -> MealPage.Home
        }
    }
    val onSample: () -> Unit = {
        if (state.profile == null) { page = MealPage.Profile; model.notify("先にプロフィールを登録してください。") }
        else { analysisId = UUID.randomUUID().toString(); page = MealPage.Result }
    }
    BackHandler(page != MealPage.Home && !busy, onBack)
    LaunchedEffect(page) { if (page == MealPage.Loading) { delay(1200); analysisId = UUID.randomUUID().toString(); page = MealPage.Result } }
    MealDesignTheme(mode = state.settings.themeMode) {
        Surface(modifier.fillMaxSize(), color = Cream, contentColor = MaterialTheme.colorScheme.onBackground) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
                Column(Modifier.widthIn(max = 480.dp).fillMaxSize()) {
                    if (state.loading) Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                    else if (state.loadError != null) {
                        Text(state.loadError!!)
                        TextButton(onClick = model::retry) { Text("再読み込み") }
                    } else when (page) {
                        MealPage.Home -> HomeScreen(onSample, { showPages = true }, { page = MealPage.Profile }, onNavigate,
                            { state.todayMeals.firstOrNull()?.let { selectedMealId = it.meal.mealId; page = MealPage.MealDetail } }, state)
                        MealPage.Camera -> CameraScreen({ page = MealPage.Home }, { page = MealPage.Confirm })
                        MealPage.Confirm -> ConfirmScreen({ page = MealPage.Camera }, { page = MealPage.Loading })
                        MealPage.Loading -> AnalysisLoadingScreen { page = MealPage.Confirm }
                        MealPage.Result -> AnalysisResultScreen(onBack, { price, type, timestamp ->
                            model.saveMeal(sampleDraft(analysisId, price, type, timestamp)) { selectedMealId = it; page = MealPage.History }
                        })
                        MealPage.Failure -> AnalysisFailureScreen({ page = MealPage.Camera }, { page = MealPage.Home })
                        MealPage.History -> MealHistoryScreen({ selectedMealId = it; page = MealPage.MealDetail }, onSample, onNavigate, onGrowth, state)
                        MealPage.MealDetail -> {
                            val meal = state.meals.firstOrNull { it.meal.mealId == selectedMealId }
                            if (meal == null) { Text("記録が見つかりません。"); TextButton(onClick = { page = MealPage.History }) { Text("履歴へ") } }
                            else MealDetailScreen(meal, onBack, { page = MealPage.MealEdit },
                                { model.deleteMeal(selectedMealId) { page = MealPage.History } })
                        }
                        MealPage.MealEdit -> state.meals.firstOrNull { it.meal.mealId == selectedMealId }?.let { meal ->
                            MealEditScreen(meal, onBack) { name, type, price, timestamp ->
                                model.editMeal(selectedMealId, name, type, price, timestamp) { page = MealPage.MealDetail }
                            }
                        }
                        MealPage.Budget -> if (state.budget == null || listOf(state.budget?.perMeal, state.budget?.weekly, state.budget?.monthly).all { it == null })
                            BudgetUnsetScreen(onBudgetSettings, onNavigate, onGrowth)
                        else BudgetScreen(onNavigate, onGrowth, { page = MealPage.Recommendations }, onBudgetSettings, state)
                        MealPage.BudgetUnset -> BudgetUnsetScreen(onBudgetSettings, onNavigate, onGrowth)
                        MealPage.BudgetSettings -> BudgetSettingsScreen(onBack, model::saveBudget, state.budget)
                        MealPage.Growth -> GrowthScreen(onNavigate, state.growth)
                        MealPage.Profile -> ProfileScreen(onBack, model::saveProfile, state.profile, state.reference) { page = MealPage.Settings }
                        MealPage.Nutrition -> NutritionScreen(onBack, state)
                        MealPage.Settings -> AppSettingsScreen(state.settings, onBack, model::saveSettings)
                        MealPage.Recommendations -> RecommendationScreen(
                            { selectedRecipeId = it; page = MealPage.RecipeDetail }, { page = MealPage.Budget }, onNavigate, onGrowth)
                        MealPage.RecipeDetail -> RecipeDetailScreen(DemoRecipes.first { it.id == selectedRecipeId }, onBack,
                            { model.notify("推薦とレシピはサンプル表示です。バックエンド接続後に使用できます。") })
                        MealPage.RecommendationsEmpty -> RecommendationsEmptyScreen({ page = MealPage.Budget }, onNavigate, onGrowth)
                    }
                }
                if (busy) Surface(onClick = {}, modifier = Modifier.fillMaxSize(), color = Cream.copy(alpha = .8f)) {
                    Box(contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                }
            }
        }
        if (showPages) AlertDialog(onDismissRequest = { showPages = false }, title = { Text("画面を選択") },
            text = { Column(Modifier.verticalScroll(rememberScrollState())) {
                Label("撮影・解析・推薦はサンプル。保存ボタンは実データを変更します。")
                MealPage.entries.filter { it !in listOf(MealPage.MealDetail, MealPage.MealEdit, MealPage.RecipeDetail) }.forEach { target ->
                    TextButton(onClick = { page = target; showPages = false }) { Text(pageName(target), fontSize = 12.sp) }
                }
            } }, confirmButton = { TextButton(onClick = { showPages = false }) { Text("閉じる") } })
        message?.let { value -> AlertDialog(onDismissRequest = model::dismissMessage, title = { Text("もぐもぐぱん") },
            text = { Text(value) }, confirmButton = { TextButton(onClick = model::dismissMessage) { Text("閉じる") } }) }
    }
}
