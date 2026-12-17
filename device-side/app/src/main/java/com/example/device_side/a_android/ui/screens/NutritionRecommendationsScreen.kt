package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.network.Recommendation
import com.example.device_side.a_android.state.RemoteState
import com.example.device_side.a_android.ui.*

@Composable
internal fun NutritionRecommendationsScreen(state: RemoteState<List<Recommendation>>, dishes: Int, limit: Int,
    onConditions: (Int, Int) -> Unit, onLoad: () -> Unit, onCancel: () -> Unit, onSettings: () -> Unit,
    onRecipe: (String) -> Unit, onNutrition: () -> Unit, onNavigate: (MealPage) -> Unit,
    onLimits: (Map<String, Double>) -> Unit = {}, initialLimits: Map<String, Double> = emptyMap()) {
    var showLimits by androidx.compose.runtime.saveable.rememberSaveable { mutableStateOf(false) }
    val inputs = androidx.compose.runtime.saveable.rememberSaveable(saver =
        androidx.compose.runtime.saveable.Saver<androidx.compose.runtime.snapshots.SnapshotStateMap<String, String>, HashMap<String, String>>(
            save = { HashMap(it) }, restore = { it.toList().toMutableStateMap() })) { mutableStateMapOf<String, String>().apply { putAll(initialLimits.mapValues { it.value.toString() }) } }
    val validLimits = inputs.values.all { it.isBlank() || (it.toDoubleOrNull()?.let { n -> n.isFinite() && n >= 0 } == true) }
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            DesignHeading("NUTRITION", "メニュー推薦", "今日の摂取量と個人別の参考値から料理を探します。")
            Text("品数上限: $dishes")
            Row { (1..3).forEach { n -> TextButton(onClick = { onConditions(n, limit) }) { Text("$n 品") } } }
            Text("候補数: $limit")
            Row { (1..3).forEach { n -> TextButton(onClick = { onConditions(dishes, n) }) { Text("$n 候補") } } }
            TextButton(onClick = { showLimits = !showLimits }) { Text("栄養の上限（任意）") }
            if (showLimits) {
                Label("摂取済み分と候補の合計に適用する上限です。空欄は制約なし。医療上の基準を自動設定する機能ではありません。")
                nutrientLabels.forEach { (key, label) ->
                    val value = inputs[key].orEmpty()
                    OutlinedTextField(value, { inputs[key] = it }, label = { Text(label.first + " (" + label.second + ")") },
                        singleLine = true, modifier = Modifier.fillMaxWidth(),
                        isError = value.isNotBlank() && value.toDoubleOrNull()?.let { it.isFinite() && it >= 0 } != true)
                }
            }
            PrimaryAction("現在の栄養で推薦を更新", {
                onLimits(inputs.mapNotNull { (key, text) -> text.toDoubleOrNull()?.let { key to it } }.toMap())
            }, !state.loading && validLimits)
            RemoteContent(state, onLoad, onCancel, onSettings) { candidates ->
                if (candidates.isEmpty()) DesignNotice("条件に合う候補がありません。プロフィールの参考値、今日の栄養の欠損・部分値、利用できる料理を確認してください。")
                candidates.forEach { candidate ->
                    DesignCard {
                        Text("候補 ${candidate.rank}")
                        candidate.recipes.forEach { recipe ->
                            TextButton(onClick = { onRecipe(recipe.id) }) { Text(recipe.name + " · " + number(recipe.weight) + " g") }
                        }
                        nutrientLabels.forEach { (key, label) ->
                            DataRow(label.first, number(candidate.nutrition.asMap()[key]) + " " + label.second)
                        }
                    }
                }
            }
            DesignNotice("推薦の表示や料理の選択だけでは、食事・XPは記録されません。")
            TextButton(onClick = onNutrition) { Text("今日の栄養を確認する") }
            TextButton(onClick = onSettings) { Text("接続先・アプリ設定") }
        }
        MealBottomBar(MealPage.Recommendations, onNavigate, { onNavigate(MealPage.Growth) })
    }
}
