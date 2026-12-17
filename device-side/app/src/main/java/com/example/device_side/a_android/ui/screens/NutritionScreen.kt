package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.state.LocalUiState
import com.example.device_side.a_android.ui.*

@Composable
internal fun NutritionScreen(onBack: () -> Unit, state: LocalUiState = LocalUiState(loading = false)) {
    var period by rememberSaveable { mutableIntStateOf(0) }
    val trend = remember(state.meals, state.today, state.targets, period) {
        if (period == 0) null else nutritionTrends(state.meals, state.today, period, state.targets)
    }
    Column(Modifier.fillMaxSize()) {
        PageHeader("栄養と傾向", onBack)
        Column(Modifier.verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf(0 to "今日", 7 to "7日", 30 to "30日").forEach { (days, label) ->
                    FilterChip(selected = period == days, onClick = { period = days }, label = { Text(label) })
                }
            }
            if (trend == null) {
                DesignHeading(state.today.toString(), "今日の栄養", "保存した食事の推定値を集計")
                if (state.todayMeals.isEmpty()) DesignNotice("今日の記録はまだありません。")
                nutrientLabels.forEach { (key, label) ->
                    val total = state.nutrition[key]
                    DesignCard(compact = true) {
                        DataRow(label.first, nutrientTotalText(total) + " " + label.second)
                        Label(referenceText(state.targets.references[key]) + " " + label.second)
                        if (total?.complete == false) Label("未測定・部分値を含みます。")
                    }
                }
            } else {
                DesignHeading("${trend.days.first().date}〜${state.today}", "${period}日間の傾向", "記録のある日の栄養を平均")
                DesignNotice("記録 ${trend.recordedDays}/$period 日。未記録日は平均から除き、未知の栄養は0にしません。記録がある日も、すべての食事が揃っているとは限りません。")
                DesignCard {
                    Text("エネルギーの推移")
                    val max = maxOf(state.targets.energy ?: 0.0, trend.days.maxOfOrNull { it.totals["energy_kcal"]?.knownTotal ?: 0.0 } ?: 0.0, 1.0)
                    trend.days.forEach { day ->
                        val total = day.totals.getValue("energy_kcal")
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Label("${day.date.monthValue}/${day.date.dayOfMonth}")
                            Column(Modifier.weight(1f)) {
                                Label(if (day.mealCount == 0) "未記録" else nutrientTotalText(total) + " kcal")
                                if (total.knownTotal != null) LinearProgressIndicator(progress = { (total.knownTotal / max).toFloat().coerceIn(0f, 1f) }, modifier = Modifier.fillMaxWidth())
                            }
                        }
                    }
                }
                nutrientLabels.forEach { (key, label) ->
                    val item = trend.nutrients.getValue(key)
                    DesignCard(compact = true) {
                        DataRow(label.first + " · 1日平均", number(item.average) + " " + label.second)
                        Label(referenceText(item.reference) + " " + label.second)
                        Label("既知値 ${item.knownDays}日 · 部分・欠損 ${item.partialDays}日")
                        Text(item.comparison())
                        item.previousAverage?.let { previous ->
                            Label("前の${period}日: ${number(previous)} ${label.second} · 差 ${number(item.average!! - previous)} ${label.second}")
                        }
                    }
                }
                if (state.meals.any { it.isSample && it.meal.mealDate in trend.days.first().date.toString()..state.today.toString() })
                    DesignNotice("保存確認用サンプルを含む集計です。", true)
            }
            Label(state.targets.note)
            DesignNotice("記録の平均と参考値の比較です。栄養不足・過剰の診断ではありません。目安量を下回っても不足とは判定しません。")
            Label("出典：日本人の食事摂取基準（2025年版）")
        }
    }
}
