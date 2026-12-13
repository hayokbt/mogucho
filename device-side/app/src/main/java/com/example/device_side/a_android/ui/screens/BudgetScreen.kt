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
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun BudgetScreen(
    onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit, onRecommend: () -> Unit,
    onSettings: () -> Unit,
    state: com.example.device_side.a_android.state.LocalUiState = com.example.device_side.a_android.state.LocalUiState(loading = false),
) {
    var monthly by rememberSaveable { mutableStateOf(false) }
    val period = com.example.device_side.a_android.domain.periodBudget(state.meals, state.budget, state.today, monthly)
    val spent = money(period.spent)
    val budget = money(period.budget?.toLong())
    val remaining = money(period.remaining)
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Label("食費・予算", Green)
            DesignHeading("BUDGET & EXPENSES", "食費・予算", "おいしく食べて、無理なくやりくり。")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(selected = !monthly, onClick = { monthly = false }, label = { Text("今週", fontSize = 12.sp) })
                FilterChip(selected = monthly, onClick = { monthly = true }, label = { Text("今月", fontSize = 12.sp) })
            }
            Surface(color = DeepForest, contentColor = androidx.compose.ui.graphics.Color.White,
                shape = androidx.compose.foundation.shape.RoundedCornerShape(20.dp)) {
                Column(Modifier.fillMaxWidth().padding(20.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(if (monthly) "今月の食費" else "今週の食費", Modifier.weight(1f), fontSize = 12.sp)
                        Text("${period.start} – ${period.end}", fontSize = 11.sp)
                    }
                    Text(spent, fontSize = 38.sp, fontWeight = FontWeight.Bold, lineHeight = 44.sp)
                    LinearProgressIndicator(progress = { if ((period.budget ?: 0) > 0) (period.spent.toFloat() / period.budget!!).coerceIn(0f, 1f) else 0f },
                        modifier = Modifier.fillMaxWidth().height(6.dp),
                        color = Mint, trackColor = Green)
                    Text("予算 $budget  ·  入力した実費のみ集計", fontSize = 11.sp)
                }
            }
            DesignCard {
                Text("予算の状況", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                DataRow(if (monthly) "今月の残り" else "今週の残り", remaining)
                DataRow("残り日数", "${period.daysLeft}日")
                DataRow("1日あたりの目安", money(period.dailyAllowance))
                DataRow("1食の予算", money(state.budget?.perMeal?.toLong()))
            }
            Button(onClick = onRecommend, modifier = Modifier.fillMaxWidth(), shape = CircleShape,
                colors = ButtonDefaults.buttonColors(containerColor = Mint, contentColor = Green)) {
                Text("♧  予算内のメニューを探す", fontSize = 13.sp)
            }
            OutlinedButton(onClick = onSettings, shape = CircleShape, modifier = Modifier.fillMaxWidth()) {
                Text("予算を確認・編集", fontSize = 13.sp)
            }
            DesignNotice("推定材料費・推薦価格は、実際の支出には含めません。\n週は月曜始まり、月は暦月、日本時間で集計します。")
        }
        MealBottomBar(MealPage.Budget, onNavigate, onGrowth)
    }
}

@Preview(name = "07 食費・予算", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun BudgetPreview() { MealDesignTheme { BudgetScreen({}, {}, {}, {}) } }
