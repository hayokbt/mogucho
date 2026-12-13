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
import kotlinx.coroutines.delay
import com.example.device_side.a_android.ui.screens.*

internal enum class MealPage {
    Home, Camera, Confirm, Loading, Result, Failure,
    History, MealDetail, Budget, Recommendations, RecipeDetail, BudgetUnset, RecommendationsEmpty,
    Growth, Profile, Nutrition, BudgetSettings,
}


/** UIデモの画面切り替えと状態を管理する。各画面はscreensに配置する。 */
@Composable
internal fun MealDesignApp(modifier: Modifier = Modifier) {
    var page by rememberSaveable { mutableStateOf(MealPage.Home) }
    var showPages by rememberSaveable { mutableStateOf(false) }
    var message by rememberSaveable { mutableStateOf<String?>(null) }
    var selectedMealId by rememberSaveable { mutableStateOf("lunch") }
    var selectedRecipeId by rememberSaveable { mutableStateOf("chicken") }
    var budgetSettingsReturn by rememberSaveable { mutableStateOf(MealPage.Budget) }
    val onBudgetSettings = { budgetSettingsReturn = page; page = MealPage.BudgetSettings }
    val onGrowth = { page = MealPage.Growth }
    val onNavigate: (MealPage) -> Unit = { page = it }
    val onBack: () -> Unit = {
        page = when (page) {
            MealPage.BudgetSettings -> budgetSettingsReturn
            MealPage.MealDetail -> MealPage.History
            MealPage.RecipeDetail -> MealPage.Recommendations
            MealPage.Confirm -> MealPage.Camera
            MealPage.Loading, MealPage.Result, MealPage.Failure -> MealPage.Confirm
            else -> MealPage.Home
        }
    }
    BackHandler(page != MealPage.Home, onBack = onBack)
    LaunchedEffect(page) {
        if (page == MealPage.Loading) {
            delay(2400)
            page = MealPage.Result
        }
    }
    MealDesignTheme {
        Surface(modifier.fillMaxSize(), color = Cream) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
                Column(Modifier.widthIn(max = 480.dp).fillMaxSize()) {
                    when (page) {
                        MealPage.Home -> HomeScreen(
                            onCapture = { page = MealPage.Camera },
                            onDemo = { showPages = true },
                            onFeature = { page = MealPage.Profile },
                            onNavigate = onNavigate,
                            onMeal = { selectedMealId = "lunch"; page = MealPage.MealDetail },
                        )
                        MealPage.Camera -> CameraScreen({ page = MealPage.Home }, { page = MealPage.Confirm })
                        MealPage.Confirm -> ConfirmScreen({ page = MealPage.Camera }, { page = MealPage.Loading })
                        MealPage.Loading -> AnalysisLoadingScreen { page = MealPage.Confirm }
                        MealPage.Result -> AnalysisResultScreen(
                            onBack = { page = MealPage.Confirm },
                            onSave = { message = "記録のデザイン確認が完了しました。デモのため、データは保存されません。" },
                        )
                        MealPage.Failure -> AnalysisFailureScreen(
                            onRetry = { page = MealPage.Camera }, onBack = { page = MealPage.Home },
                        )
                        MealPage.History -> MealHistoryScreen(
                            onMeal = { selectedMealId = it; page = MealPage.MealDetail },
                            onCapture = { page = MealPage.Camera }, onNavigate = onNavigate, onGrowth = onGrowth,
                        )
                        MealPage.MealDetail -> MealDetailScreen(
                            meal = DemoMeals.first { it.id == selectedMealId },
                            onBack = { page = MealPage.History },
                            onEdit = { message = "記録の編集は本機能の実装時に接続します。現在はサンプル記録の詳細表示です。" },
                        )
                        MealPage.Budget -> BudgetScreen(
                            onNavigate = onNavigate, onGrowth = onGrowth,
                            onRecommend = { page = MealPage.Recommendations },
                            onSettings = onBudgetSettings,
                        )
                        MealPage.BudgetUnset -> BudgetUnsetScreen(
                            onSetup = onBudgetSettings,
                            onNavigate = onNavigate, onGrowth = onGrowth,
                        )
                        MealPage.Recommendations -> RecommendationScreen(
                            onRecipe = { selectedRecipeId = it; page = MealPage.RecipeDetail },
                            onConditions = { page = MealPage.Budget },
                            onNavigate = onNavigate, onGrowth = onGrowth,
                        )
                        MealPage.RecipeDetail -> RecipeDetailScreen(
                            recipe = DemoRecipes.first { it.id == selectedRecipeId },
                            onBack = { page = MealPage.Recommendations },
                            onOpenRecipe = { message = "デザイン用のサンプル料理です。外部レシピはURL登録後にブラウザへ接続します。" },
                        )
                        MealPage.Growth -> GrowthScreen(onNavigate)
                        MealPage.Profile -> ProfileScreen(
                            onBack = onBack,
                            onSave = { message = "プロフィールの入力を確認しました。UIデモのため保存・参考値の再計算は行いません。" },
                        )
                        MealPage.Nutrition -> NutritionScreen(onBack)
                        MealPage.BudgetSettings -> BudgetSettingsScreen(
                            onBack = onBack,
                            onSave = { message = "予算の入力を確認しました。UIデモのため保存・集計への反映は行いません。" },
                        )
                        MealPage.RecommendationsEmpty -> RecommendationsEmptyScreen(
                            onConditions = { page = MealPage.Budget },
                            onNavigate = onNavigate, onGrowth = onGrowth,
                        )
                    }
                }
            }
        }
        if (showPages) {
            AlertDialog(
                onDismissRequest = { showPages = false },
                title = { Text("デザインを確認") },
                text = {
                    Column(Modifier.verticalScroll(rememberScrollState())) {
                        Text("サンプル画像・固定データを使うUIデモです。", fontSize = 12.sp, color = Muted)
                        listOf(
                            MealPage.Home to "01  ホーム", MealPage.Camera to "02  食事を撮影",
                            MealPage.Confirm to "03  写真を確認", MealPage.Result to "04  解析結果",
                            MealPage.History to "05  食事履歴", MealPage.MealDetail to "06  食事詳細",
                            MealPage.Budget to "07  食費・予算", MealPage.Recommendations to "08  メニュー推薦",
                            MealPage.RecipeDetail to "09  料理詳細",
                            MealPage.Growth to "10  育成", MealPage.Profile to "11  プロフィール",
                            MealPage.Nutrition to "12  今日の栄養", MealPage.BudgetSettings to "13  予算設定",
                            MealPage.Loading to "14  解析中", MealPage.Failure to "15  解析失敗",
                            MealPage.BudgetUnset to "16  予算未設定",
                            MealPage.RecommendationsEmpty to "17  推薦候補なし",
                        ).forEach { (target, label) ->
                            TextButton(onClick = { page = target; showPages = false }) { Text(label) }
                        }
                    }
                },
                confirmButton = { TextButton(onClick = { showPages = false }) { Text("閉じる") } },
            )
        }
        message?.let { text ->
            AlertDialog(
                onDismissRequest = { message = null }, title = { Text("もぐもぐぱん") },
                text = { Text(text) },
                confirmButton = { TextButton(onClick = { message = null }) { Text("閉じる") } },
            )
        }
    }
}
