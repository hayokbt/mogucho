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
internal fun MealDetailScreen(meal: DemoMeal, onBack: () -> Unit, onEdit: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("食事詳細", onBack)
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            DesignHeading("6月8日（月）  ·  ${meal.type}  ${meal.time}", meal.name, "材料・栄養・金額を振り返る")
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                DesignMetric("実費", "¥${meal.actualPrice}", "入力した金額", Modifier.weight(1f), Mint)
                DesignMetric("推定材料費", "約 ¥${meal.estimatedPrice}", "参考値", Modifier.weight(1f))
            }
            DesignCard {
                Text("認識された材料", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                meal.ingredients.forEach { (name, weight) -> DataRow(name, weight) }
            }
            DesignCard {
                Text("栄養の目安", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                DataRow("エネルギー", "${meal.energy} kcal")
                DataRow("たんぱく質 / 脂質", "${meal.protein} / ${meal.fat}")
                DataRow("炭水化物 / 食塩相当量", "${meal.carbohydrate} / ${meal.salt}")
            }
            DesignNotice("栄養・材料費は推定値です。実費とは異なります。\nデータがない栄養素は、0として扱いません。")
            Label("UIデモ · 記録の編集や削除は保存されません。")
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("記録を編集", onEdit) }
    }
}

@Preview(name = "06 食事詳細", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun MealDetailPreview() { MealDesignTheme { MealDetailScreen(DemoMeals[1], {}, {}) } }
