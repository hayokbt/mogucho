package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun MealHistoryScreen(
    onMeal: (String) -> Unit, onCapture: () -> Unit, onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit,
) {
    var previousDay by rememberSaveable { mutableStateOf(false) }
    Column(Modifier.fillMaxSize()) {
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Label("食事記録", Green)
            DesignHeading("MEAL HISTORY", "食事履歴", "食べたものを振り返って、次の一食へ。")
            Surface(color = Mint, shape = CircleShape) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = { previousDay = true }) { Text("‹", fontSize = 22.sp) }
                    Text(if (previousDay) "6月7日（日）" else "6月8日（月） · 今日",
                        Modifier.weight(1f), fontSize = 13.sp, fontWeight = FontWeight.Bold,
                        textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                    TextButton(onClick = { previousDay = false }, enabled = previousDay) { Text("›", fontSize = 22.sp) }
                }
            }
            if (previousDay) {
                DesignCard {
                    Text("この日の記録はありません", fontWeight = FontWeight.Bold)
                    Label("日付を切り替えると、今日のサンプル記録を確認できます。")
                }
            } else {
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    DesignMetric("摂取エネルギー", "1,200", "kcal · 推定値", Modifier.weight(1f))
                    DesignMetric("使った金額", "¥1,200", "入力した実費の合計", Modifier.weight(1f), Mint)
                }
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    DemoMeals.forEach { meal -> HistoryMealRow(meal) { onMeal(meal.id) } }
                }
                DesignNotice("一部の栄養値は推定です。\n記録をタップすると、材料や金額を確認できます。", warning = true)
            }
            OutlinedButton(onClick = onCapture, modifier = Modifier.fillMaxWidth(), shape = CircleShape,
                border = BorderStroke(1.dp, Line)) { Text("＋  食事を追加", fontSize = 13.sp) }
            Label("UIデモ · サンプルの食事記録です。")
        }
        MealBottomBar(MealPage.History, onNavigate, onGrowth)
    }
}

@Composable
private fun HistoryMealRow(meal: DemoMeal, onClick: () -> Unit) {
    Surface(onClick = onClick, color = Color.White, contentColor = Forest,
        shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Line)) {
        Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Surface(color = Mint, shape = RoundedCornerShape(12.dp), modifier = Modifier.size(42.dp)) {
                Box(contentAlignment = Alignment.Center) { Text("♧", color = Green, fontSize = 24.sp) }
            }
            Column(Modifier.weight(1f).padding(horizontal = 10.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Label(meal.type + "  ·  " + meal.time)
                Text(meal.name, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Label("${meal.energy} kcal · 推定")
            }
            Text("¥${meal.actualPrice}", fontSize = 14.sp, fontWeight = FontWeight.Bold)
            Text("  ›", color = Muted)
        }
    }
}

@Preview(name = "05 食事履歴", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun HistoryPreview() { MealDesignTheme { MealHistoryScreen({}, {}, {}, {}) } }
