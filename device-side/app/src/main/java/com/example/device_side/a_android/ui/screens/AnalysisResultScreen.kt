package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun AnalysisResultScreen(onBack: () -> Unit, onSave: (Int, String, Long) -> Unit) {
    var price by rememberSaveable { mutableStateOf("600") }
    var mealType by rememberSaveable { mutableStateOf("昼食") }
    var mealMenu by remember { mutableStateOf(false) }
    var date by rememberSaveable { mutableStateOf(com.example.device_side.a_android.domain.JapaneseTime.today().toString()) }
    var time by rememberSaveable { mutableStateOf(java.time.LocalTime.now(com.example.device_side.a_android.domain.JapaneseTime.zone).format(java.time.format.DateTimeFormatter.ofPattern("HH:mm"))) }
    val eatenAt = runCatching { com.example.device_side.a_android.domain.JapaneseTime.timestamp(date, time) }.getOrNull()
    val priceValid = price.toIntOrNull()?.let { it >= 0 } == true
    Column(Modifier.fillMaxSize()) {
        PageHeader("解析結果", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Surface(color = Mint, shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row {
                        Text("推定総重量  360 g", Modifier.weight(1f), fontWeight = FontWeight.Bold, fontSize = 17.sp)
                        Text("推定値", color = Green, fontSize = 10.sp)
                    }
                    Label("材料と量を推定しました。", color = Green)
                    Label("UIデモ・サンプル結果  /  料理名は未推定", color = Green)
                }
            }
            Surface(color = MaterialTheme.colorScheme.surface, shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Line)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("推定材料", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    DataRow("ごはん", "180 g / ¥64")
                    DataRow("鶏むね肉", "130 g / ¥156")
                    DataRow("ブロッコリー", "50 g / ¥60")
                }
            }
            Surface(color = MaterialTheme.colorScheme.surface, shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Line)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("栄養の目安", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    DataRow("エネルギー", "520 kcal")
                    DataRow("たんぱく質 / 脂質", "38.0 g / 8.2 g")
                    DataRow("炭水化物 / 食塩相当量", "70.0 g / 1.2 g")
                }
            }
            Surface(color = Amber, shape = RoundedCornerShape(14.dp)) {
                Column(Modifier.padding(14.dp)) {
                    Text("そのままの実測値ではありません", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Color(0xFF8E6824))
                    Text("材料・重量・栄養は推定です。隠れた調味料などは\n含まれない場合があります。", color = Color(0xFF8E6824), fontSize = 10.sp, lineHeight = 17.sp)
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Box(Modifier.weight(1f)) {
                    OutlinedButton(onClick = { mealMenu = true }, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth()) { Text("食事  ·  $mealType  ⌄") }
                    DropdownMenu(expanded = mealMenu, onDismissRequest = { mealMenu = false }) {
                        listOf("朝食", "昼食", "夕食", "間食").forEach { type ->
                            DropdownMenuItem(text = { Text(type) }, onClick = { mealType = type; mealMenu = false })
                        }
                    }
                }
                Column(Modifier.weight(1f)) { Label("食事の日時"); Text("$date $time", fontSize = 12.sp) }
            }
            MealDateTimeFields(date, time, { date = it }, { time = it })
            OutlinedTextField(
                value = price, onValueChange = { value -> if (value.length <= 8 && value.all { it.isDigit() }) price = value },
                modifier = Modifier.fillMaxWidth(), label = { Text("実際に使った金額（円）") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true,
                shape = RoundedCornerShape(12.dp), isError = !priceValid,
                supportingText = { Text(if (priceValid) "推定材料費 ¥280  ·  実費とは別の参考値です" else "0以上の整数を入力してください") },
            )
        }
        Column(Modifier.padding(horizontal = 20.dp, vertical = 12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Label("保存確認用のサンプルです。保存すると履歴・実費・XPに反映されます。")
            Spacer(Modifier.height(6.dp))
            PrimaryAction("✓  サンプル食事を記録", { onSave(price.toInt(), mealType, eatenAt!!) }, enabled = priceValid && eatenAt != null)
        }
    }
}

@Preview(name = "04 解析結果", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun ResultPreview() { MealDesignTheme { AnalysisResultScreen({}, { _, _, _ -> }) } }
