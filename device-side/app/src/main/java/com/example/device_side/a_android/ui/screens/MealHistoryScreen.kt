package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.state.LocalUiState
import java.time.LocalDate

@Composable
internal fun MealHistoryScreen(onMeal: (Long) -> Unit, onCapture: () -> Unit,
    onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit, state: LocalUiState = LocalUiState(loading = false)) {
    var day by rememberSaveable { mutableStateOf(state.today.toString()) }
    var showDates by remember { mutableStateOf(false) }
    val savedDates = remember(state.meals, state.today) {
        (state.meals.map { LocalDate.parse(it.meal.mealDate) } + state.today)
            .distinct().sortedDescending()
    }
    val date = LocalDate.parse(day)
    val meals = state.mealsOn(date)
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            DesignHeading("MEAL HISTORY", "食事履歴", "保存した食事を振り返る")
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                TextButton(onClick = { day = date.minusDays(1).toString() }) { Text("‹") }
                Box(Modifier.weight(1f)) {
                    TextButton(onClick = { showDates = true }, modifier = Modifier.fillMaxWidth()) { Text("$day ⌄") }
                    DropdownMenu(expanded = showDates, onDismissRequest = { showDates = false }) {
                        savedDates.forEach { savedDate ->
                            DropdownMenuItem(text = { Text(savedDate.toString()) }, onClick = {
                                day = savedDate.toString()
                                showDates = false
                            })
                        }
                    }
                }
                TextButton(onClick = { day = date.plusDays(1).toString() }, enabled = date < savedDates.first()) { Text("›") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                DesignMetric("推定エネルギー", nutrientTotalText(nutritionSummary(meals)["energy_kcal"]), "kcal", Modifier.weight(1f))
                DesignMetric("使った実費", money(meals.sumOf { it.meal.priceYen.toLong() }), "実費のみ", Modifier.weight(1f), Mint)
            }
            if (meals.isEmpty()) DesignNotice("この日の記録はありません。")
            meals.forEach { meal ->
                Surface(onClick = { onMeal(meal.meal.mealId) }, color = MaterialTheme.colorScheme.surface, shape = CircleShape) {
                    Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Label(meal.mealTypeText + " · " + meal.timeText)
                            Text(meal.displayName, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                            Label(meal.nutrient("energy_kcal", "kcal") + if (meal.isSample) " · サンプル" else "")
                        }
                        Text(money(meal.meal.priceYen.toLong()) + " ›")
                    }
                }
            }
            PrimaryAction("＋  サンプル解析結果を記録", onCapture)
        }
        MealBottomBar(MealPage.History, onNavigate, onGrowth)
    }
}

@Preview(showBackground = true)
@Composable
private fun HistoryPreview() { MealDesignTheme { MealHistoryScreen({}, {}, {}, {}) } }
