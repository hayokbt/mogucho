package com.example.device_side.a_android.ui

import android.content.Intent
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.device_side.a_android.state.*
import com.example.device_side.a_android.ui.screens.*

internal enum class MealPage {
    Home, Camera, Confirm, Loading, Result, Failure,
    History, MealDetail, Recommendations, RecipeDetail, RecommendationsEmpty,
    Growth, Profile, Nutrition, MealEdit, Settings,
}

@Composable
internal fun MealDesignApp(modifier: Modifier = Modifier, model: LocalViewModel = viewModel(),
    remote: RemoteViewModel = viewModel()) {
    val context = LocalContext.current
    val state by model.state.collectAsStateWithLifecycle()
    val busy by model.busy.collectAsStateWithLifecycle()
    val message by model.message.collectAsStateWithLifecycle()
    val photo by remote.photo.collectAsStateWithLifecycle()
    val analysis by remote.analysis.collectAsStateWithLifecycle()
    val recommendations by remote.recommendations.collectAsStateWithLifecycle()
    val recipe by remote.recipe.collectAsStateWithLifecycle()
    val health by remote.health.collectAsStateWithLifecycle()
    val servers by remote.servers.collectAsStateWithLifecycle()
    var page by rememberSaveable { mutableStateOf(MealPage.Home) }
    var showPages by rememberSaveable { mutableStateOf(false) }
    var selectedMealId by rememberSaveable { mutableStateOf(0L) }
    var selectedRecipeId by rememberSaveable { mutableStateOf("") }
    var dishes by rememberSaveable { mutableIntStateOf(3) }
    var candidateLimit by rememberSaveable { mutableIntStateOf(3) }
    var nutritionLimits by rememberSaveable { mutableStateOf(hashMapOf<String, Double>()) }
    val networkAction = rememberNetworkAction { model.notify("LANへのアクセスが許可されませんでした。端末のアプリ設定から許可して再試行してください。") }
    var settingsReturn by rememberSaveable { mutableStateOf(MealPage.Profile) }
    val settings: () -> Unit = { if (page != MealPage.Settings) settingsReturn = page; page = MealPage.Settings }
    val recommend: () -> Unit = { networkAction(state.settings.apiBaseUrl) { remote.recommend(state.settings.apiBaseUrl, state, dishes, candidateLimit, nutritionLimits) } }
    val loadRecipe: () -> Unit = { networkAction(state.settings.apiBaseUrl) { remote.recipe(state.settings.apiBaseUrl, selectedRecipeId, state.settings.apiServiceName) } }
    val analyze: () -> Unit = {
        if (state.settings.apiBaseUrl.isBlank()) { model.notify("アプリ設定でAPI接続先を登録してください。"); settings() }
        else networkAction(state.settings.apiBaseUrl) { page = MealPage.Loading; remote.analyze(state.settings.apiBaseUrl, state.settings.apiServiceName) }
    }
    val onGrowth = { page = MealPage.Growth }
    val onNavigate: (MealPage) -> Unit = { page = it }
    val onCapture: () -> Unit = {
        if (state.profile == null) { page = MealPage.Profile; model.notify("先にプロフィールを登録してください。") }
        else page = if (photo != null) MealPage.Confirm else MealPage.Camera
    }
    val onBack: () -> Unit = {
        when (page) {
            MealPage.Loading -> { remote.cancelAnalysis(); page = MealPage.Confirm }
            MealPage.Confirm -> { remote.discardPhoto(); page = MealPage.Camera }
            MealPage.Result, MealPage.Failure -> page = MealPage.Confirm
            MealPage.MealEdit -> page = MealPage.MealDetail
            MealPage.Settings -> page = settingsReturn
            MealPage.MealDetail -> page = MealPage.History
            MealPage.RecipeDetail -> { remote.cancelRecipe(); page = MealPage.Recommendations }
            else -> { remote.cancelRecommendations(); page = MealPage.Home }
        }
    }
    BackHandler(page != MealPage.Home && !busy, onBack)
    LaunchedEffect(page, analysis.data, analysis.error) {
        if (page == MealPage.Loading && !analysis.loading) {
            page = when { analysis.data != null -> MealPage.Result; analysis.error != null -> MealPage.Failure; else -> MealPage.Confirm }
        }
    }
    LaunchedEffect(page, state.settings.apiBaseUrl, state.settings.apiServiceName, state.today, state.profile, state.meals, state.targets) {
        if (page == MealPage.Recommendations) recommend()
    }
    LaunchedEffect(page, selectedRecipeId, state.settings.apiBaseUrl, state.settings.apiServiceName) {
        if (page == MealPage.RecipeDetail && selectedRecipeId.isNotEmpty()) loadRecipe()
    }
    MealDesignTheme(mode = state.settings.themeMode) {
        Surface(modifier.fillMaxSize(), color = Cream, contentColor = MaterialTheme.colorScheme.onBackground) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
                Column(Modifier.widthIn(max = 480.dp).fillMaxSize()) {
                    if (state.loading) Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                    else if (state.loadError != null) {
                        Text(state.loadError!!)
                        TextButton(onClick = model::retry) { Text("再読み込み") }
                    } else when (page) {
                        MealPage.Home -> HomeScreen(onCapture, { showPages = true }, { page = MealPage.Profile }, onNavigate,
                            { state.todayMeals.firstOrNull()?.let { selectedMealId = it.meal.mealId; page = MealPage.MealDetail } }, state)
                        MealPage.Camera -> CameraCaptureScreen(onBack) { path -> remote.captured(path); page = MealPage.Confirm }
                        MealPage.Confirm -> PhotoConfirmScreen(photo, onBack, analyze)
                        MealPage.Loading -> Column {
                            PageHeader("食事を解析", onBack)
                            RemoteContent(analysis, analyze, onBack, settings) {}
                        }
                        MealPage.Result -> analysis.data?.let { result ->
                            AnalyzedMealScreen(result, photo, onBack) { name, type, timestamp, keep ->
                                model.saveMeal(result.draft(type, timestamp, if (keep) photo else null, name)) {
                                    selectedMealId = it; remote.markSaved(keep); page = MealPage.History
                                }
                            }
                        } ?: PhotoConfirmScreen(photo, onBack, analyze)
                        MealPage.Failure -> if (analysis.errorCode in setOf("NOT_FOOD_IMAGE", "FOOD_NOT_RECOGNIZED")) {
                            RejectedMealScreen(analysis.errorCode == "NOT_FOOD_IMAGE", analysis.error.orEmpty(), onBack) {
                                remote.discardPhoto(); page = MealPage.Camera
                            }
                        } else Column {
                            PageHeader("解析できませんでした", onBack)
                            RemoteContent(analysis, analyze, onBack, settings) {}
                            TextButton(onClick = { remote.discardPhoto(); page = MealPage.Camera }) { Text("撮り直す") }
                        }
                        MealPage.History -> MealHistoryScreen({ selectedMealId = it; page = MealPage.MealDetail }, onCapture, onNavigate, onGrowth, state)
                        MealPage.MealDetail -> {
                            val meal = state.meals.firstOrNull { it.meal.mealId == selectedMealId }
                            if (meal == null) { Text("記録が見つかりません。"); TextButton(onClick = { page = MealPage.History }) { Text("履歴へ") } }
                            else MealDetailScreen(meal, onBack, { page = MealPage.MealEdit },
                                { model.deleteMeal(selectedMealId) { page = MealPage.History } })
                        }
                        MealPage.MealEdit -> state.meals.firstOrNull { it.meal.mealId == selectedMealId }?.let { meal ->
                            MealEditScreen(meal, onBack) { name, type, timestamp ->
                                model.editMeal(selectedMealId, name, type, timestamp) { page = MealPage.MealDetail }
                            }
                        }
                        MealPage.Growth -> GrowthScreen(onNavigate, state.growth)
                        MealPage.Profile -> ProfileScreen(onBack, model::saveProfile, state.profile, state.reference, settings)
                        MealPage.Nutrition -> NutritionScreen(onBack, state)
                        MealPage.Settings -> AppSettingsScreen(state.settings, onBack, model::saveSettings,
                            { url, name -> networkAction(url) { remote.health(url, name) } },
                            if (health.loading) "接続確認中…" else health.error ?: health.data?.let {
                                "接続済み · ${it.status}\n解析モデル: ${if (it.modelLoaded) "準備済み" else "未準備"} / DB: ${if (it.databaseReady) "準備済み" else "未準備"}"
                            }, servers, { networkAction("LAN") { remote.discoverServers() } }, remote::stopDiscovery)
                        MealPage.Recommendations, MealPage.RecommendationsEmpty -> NutritionRecommendationsScreen(recommendations, dishes, candidateLimit,
                            { d, l -> dishes = d; candidateLimit = l }, recommend, remote::cancelRecommendations, settings,
                            { selectedRecipeId = it; page = MealPage.RecipeDetail }, { page = MealPage.Nutrition }, onNavigate,
                            { limits -> nutritionLimits = HashMap(limits); networkAction(state.settings.apiBaseUrl) { remote.recommend(state.settings.apiBaseUrl, state, dishes, candidateLimit, limits) } }, nutritionLimits)
                        MealPage.RecipeDetail -> RemoteRecipeScreen(recipe, onBack, loadRecipe, remote::cancelRecipe, settings, model::notify)
                    }
                }
                if (busy) Surface(onClick = {}, modifier = Modifier.fillMaxSize(), color = Cream.copy(alpha = .8f)) {
                    Box(contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                }
            }
        }
        if (showPages) AlertDialog(onDismissRequest = { showPages = false }, title = { Text("メニュー") },
            text = { Column(Modifier.verticalScroll(rememberScrollState())) {
                listOf("食事を撮影" to MealPage.Camera, "ホーム" to MealPage.Home, "履歴" to MealPage.History,
                    "メニュー推薦" to MealPage.Recommendations, "育成" to MealPage.Growth, "今日の栄養" to MealPage.Nutrition,
                    "プロフィール" to MealPage.Profile, "アプリ設定" to MealPage.Settings).forEach { (title, target) ->
                    TextButton(onClick = { if (target == MealPage.Camera) onCapture() else if (target == MealPage.Settings) settings() else page = target; showPages = false }) { Text(title) }
                }
            } }, confirmButton = { TextButton(onClick = { showPages = false }) { Text("閉じる") } })
        message?.let { value -> AlertDialog(onDismissRequest = model::dismissMessage, title = { Text("もぐもぐぱん") },
            text = { Text(value) }, confirmButton = { TextButton(onClick = model::dismissMessage) { Text("閉じる") } },
            dismissButton = { if (value.contains("LAN")) TextButton(onClick = {
                context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${context.packageName}")))
                model.dismissMessage()
            }) { Text("端末のアプリ設定") } }) }
    }
}
