package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun ProfileScreen(onBack: () -> Unit, onSave: () -> Unit) {
    var age by rememberSaveable { mutableStateOf("25") }
    var sex by rememberSaveable { mutableStateOf("男性") }
    var height by rememberSaveable { mutableStateOf("170") }
    var weight by rememberSaveable { mutableStateOf("60") }
    var activity by rememberSaveable { mutableStateOf("ふつう（レベル II）") }
    val valid = age.toIntOrNull() in 1..120 &&
        (height.toFloatOrNull() ?: 0f) > 0f && (weight.toFloatOrNull() ?: 0f) > 0f
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("プロフィール", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)) {
            DesignHeading("個人別の栄養基準", "プロフィール", "基準の算出に使う情報を登録します。")
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ProfileNumberField("年齢", age, "歳", Modifier.weight(1f)) { age = it }
                FormChoice("性別（基準算出用）", sex, listOf("男性", "女性"), Modifier.weight(1f)) { sex = it }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ProfileNumberField("身長", height, "cm", Modifier.weight(1f), decimal = true) { height = it }
                ProfileNumberField("体重", weight, "kg", Modifier.weight(1f), decimal = true) { weight = it }
            }
            FormChoice("身体活動レベル", activity,
                listOf("低い（レベル I）", "ふつう（レベル II）", "高い（レベル III）"),
                Modifier.fillMaxWidth()) { activity = it }
            DesignCard(color = Mint) {
                Text("1日の参考値（表示例）", fontSize = 14.sp, fontWeight = FontWeight.Bold)
                DataRow("エネルギー / たんぱく質", "2,200 kcal / 65 g")
            }
            Label("日本人の食事摂取基準（2025年版）を参照する想定です。\n診断や治療を目的とするものではありません。")
            Label("UIデモ · 参考値は固定のサンプルです。入力変更では再計算されません。")
            if (!valid) Text("年齢は1〜120歳、身長・体重は0より大きい数値を入力してください。",
                color = MaterialTheme.colorScheme.error, fontSize = 11.sp)
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("✓  プロフィールを保存", onSave, enabled = valid) }
    }
}

@Composable
private fun ProfileNumberField(
    label: String, value: String, unit: String, modifier: Modifier, decimal: Boolean = false,
    onChange: (String) -> Unit,
) {
    OutlinedTextField(
        value = value, onValueChange = { next ->
            if (next.length <= 6 && next.all { it.isDigit() || (decimal && it == '.') } && next.count { it == '.' } <= 1) onChange(next)
        },
        modifier = modifier, label = { Text(label, fontSize = 11.sp) },
        suffix = { Text(unit, fontSize = 11.sp) }, singleLine = true,
        shape = RoundedCornerShape(14.dp),
        keyboardOptions = KeyboardOptions(keyboardType = if (decimal) KeyboardType.Decimal else KeyboardType.Number),
    )
}

@Composable
private fun FormChoice(label: String, value: String, options: List<String>, modifier: Modifier, onSelect: (String) -> Unit) {
    var expanded by remember { mutableStateOf(false) }
    Box(modifier) {
        OutlinedButton(onClick = { expanded = true }, modifier = Modifier.fillMaxWidth().heightIn(min = 68.dp),
            shape = RoundedCornerShape(14.dp), contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp)) {
            Column(Modifier.weight(1f)) {
                Text(label, fontSize = 10.sp, color = Muted)
                Text(value, fontSize = 13.sp, color = Forest)
            }
            Text("⌄", color = Green)
        }
        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            options.forEach { option ->
                DropdownMenuItem(text = { Text(option) }, onClick = { onSelect(option); expanded = false })
            }
        }
    }
}

@Preview(name = "11 プロフィール", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun ProfilePreview() { MealDesignTheme { ProfileScreen({}, {}) } }
