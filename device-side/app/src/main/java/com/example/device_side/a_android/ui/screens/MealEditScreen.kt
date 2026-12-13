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
internal fun MealEditScreen(meal: StoredMeal, onBack: () -> Unit, onSave: (String, String, Int, Long) -> Unit) {
    var name by rememberSaveable(meal.meal.mealId) { mutableStateOf(meal.meal.dishName.orEmpty()) }
    var type by rememberSaveable(meal.meal.mealId) { mutableStateOf(meal.mealTypeText) }
    var price by rememberSaveable(meal.meal.mealId) { mutableStateOf(meal.meal.priceYen.toString()) }
    var date by rememberSaveable(meal.meal.mealId) { mutableStateOf(meal.meal.mealDate) }
    var time by rememberSaveable(meal.meal.mealId) { mutableStateOf(meal.timeText) }
    val timestamp = runCatching { JapaneseTime.timestamp(date, time) }.getOrNull()
    val valid = timestamp != null && price.toIntOrNull()?.let { it >= 0 } == true
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("記録を編集", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            OutlinedTextField(name, { if (it.length <= 100) name = it }, label = { Text("料理名（任意）") }, modifier = Modifier.fillMaxWidth())
            Row {
                com.example.device_side.a_android.data.repository.MealRepository.mealTypes.forEach { item ->
                    FilterChip(selected = type == item, onClick = { type = item }, label = { Text(item) })
                }
            }
            OutlinedTextField(price, { if (it.length <= 8 && it.all(Char::isDigit)) price = it },
                label = { Text("実費（円）") }, keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(keyboardType = androidx.compose.ui.text.input.KeyboardType.Number),
                modifier = Modifier.fillMaxWidth())
            MealDateTimeFields(date, time, { date = it }, { time = it })
            DesignNotice("材料・栄養の解析値は保持します。編集で経験値は増えません。")
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("変更を保存", { onSave(name, type, price.toInt(), timestamp!!) }, valid) }
    }
}

@Composable
internal fun MealDateTimeFields(date: String, time: String, onDate: (String) -> Unit, onTime: (String) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedTextField(date, onDate, label = { Text("日付（YYYY-MM-DD）") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(time, onTime, label = { Text("時刻（HH:mm）") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (runCatching { JapaneseTime.timestamp(date, time) }.isFailure) Text("日付・時刻の形式を確認してください。", color = MaterialTheme.colorScheme.error, fontSize = 11.sp)
    }
}
