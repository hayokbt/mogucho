package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun NutritionScreen(onBack: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("今日の栄養", onBack)
        Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)) {
            DesignHeading("6月8日（月）  /  食事サンプル", "今日の栄養", "食事記録の推定値を、1日の参考値と比較。")
            NutritionRow("エネルギー", "1,200 / 2,200 kcal", "参考値まで約 1,000 kcal", highlight = true)
            NutritionRow("たんぱく質", "50 / 65 g", "参考値との差 15 g")
            NutritionRow("脂質 / 炭水化物", "39 g / 162 g", "現在までの推定合計")
            NutritionRow("食塩相当量", "—", "未計測の食事があるため、合計は表示していません。")
            DesignNotice("一部の栄養は未計測です。\n単日の推定値で不足・過剰や健康状態を判断するものではありません。", warning = true)
            Label("参考：日本人の食事摂取基準（2025年版）")
            Label("UIデモ · 栄養値と参考値は固定のサンプルです。")
        }
    }
}

@Composable
private fun NutritionRow(title: String, value: String, note: String, highlight: Boolean = false) {
    DesignCard(color = if (highlight) Mint else androidx.compose.ui.graphics.Color.White, compact = true) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(title, Modifier.weight(1f), fontSize = 12.sp)
            Text(value, fontWeight = FontWeight.Bold, fontSize = 13.sp)
        }
        Label(note)
    }
}

@Preview(name = "12 今日の栄養", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun NutritionPreview() { MealDesignTheme { NutritionScreen {} } }
