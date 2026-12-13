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
internal fun MealDetailScreen(meal: StoredMeal, onBack: () -> Unit, onEdit: () -> Unit, onDelete: () -> Unit = {}) {
    var confirmDelete by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize()) {
        PageHeader("食事詳細", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            DesignHeading(meal.meal.mealDate + " · " + meal.mealTypeText + " " + meal.timeText, meal.displayName, "保存した食事")
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                DesignMetric("実費", money(meal.meal.priceYen.toLong()), "予算集計の対象", Modifier.weight(1f), Mint)
                DesignMetric("推定材料費", meal.meal.estimatedPriceYen?.let { money(it.toLong()) } ?: "—", "参考値", Modifier.weight(1f))
            }
            if (meal.isSample) DesignNotice("保存確認用のサンプルです。実際の食事の解析結果ではありません。", true)
            DesignCard {
                Text("材料", fontWeight = FontWeight.Bold)
                meal.ingredients.forEach { DataRow(it.name, number(it.weightG) + " g") }
                DataRow("総重量 / その他", number(meal.meal.totalWeightG) + " / " + number(meal.meal.unidentifiedWeightG) + " g")
            }
            DesignCard {
                Text("栄養（欠損は —）", fontWeight = FontWeight.Bold)
                nutrientLabels.forEach { (key, label) -> DataRow(label.first, meal.nutrient(key, label.second)) }
            }
            Label("栄養状態: ${meal.meal.nutritionStatus} / 価格状態: ${meal.meal.priceStatus}")
            val warnings = runCatching { org.json.JSONArray(meal.meal.warningsJson).let { array -> (0 until array.length()).map { array.getString(it) } } }.getOrDefault(emptyList())
            warnings.forEach { DesignNotice(it, true) }
            TextButton(onClick = { confirmDelete = true }) { Text("この食事を削除", color = MaterialTheme.colorScheme.error) }
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("記録を編集", onEdit) }
    }
    if (confirmDelete) AlertDialog(onDismissRequest = { confirmDelete = false }, title = { Text("食事を削除しますか？") },
        text = { Text("材料・栄養と、この食事で得た10XPも取り消します。") },
        confirmButton = { TextButton(onClick = { confirmDelete = false; onDelete() }) { Text("削除") } },
        dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("キャンセル") } })
}
