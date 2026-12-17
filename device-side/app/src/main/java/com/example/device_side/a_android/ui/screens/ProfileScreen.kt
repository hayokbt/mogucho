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
import com.example.device_side.a_android.domain.DietaryReference

@Composable
internal fun ProfileScreen(onBack: () -> Unit, onSave: (com.example.device_side.a_android.data.local.entity.ProfileEntity) -> Unit,
    initial: com.example.device_side.a_android.data.local.entity.ProfileEntity? = null,
    reference: com.example.device_side.a_android.domain.DietaryReference = com.example.device_side.a_android.domain.DietaryReference(),
    onSettings: () -> Unit = {},
) {
    var age by rememberSaveable { mutableStateOf(initial?.age?.toString() ?: "") }
    var sex by rememberSaveable { mutableStateOf(initial?.sex ?: "男性") }
    var height by rememberSaveable { mutableStateOf(initial?.heightCm?.toString() ?: "") }
    var weight by rememberSaveable { mutableStateOf(initial?.weightKg?.toString() ?: "") }
    val activities = listOf("低い（レベル I）", "ふつう（レベル II）", "高い（レベル III）")
    var activity by rememberSaveable { mutableStateOf(activities[(initial?.activityLevel ?: 2) - 1]) }
    var stage by rememberSaveable { mutableStateOf(initial?.lifeStage ?: "none") }
    var menstruating by rememberSaveable { mutableStateOf(initial?.menstruating ?: false) }
    var useWeight by rememberSaveable { mutableStateOf(initial?.useWeightEnergy ?: false) }
    val valid = age.toIntOrNull() in 1..120 &&
        (height.toDoubleOrNull()?.let { it.isFinite() && it > 0 } == true) &&
        (weight.toDoubleOrNull()?.let { it.isFinite() && it > 0 } == true) &&
        (stage in listOf("none", "unspecified") || (sex == "女性" && age.toIntOrNull() in 12..59))
    val draft = if (valid) com.example.device_side.a_android.data.local.entity.ProfileEntity(
        age = age.toInt(), sex = sex, heightCm = height.toDouble(), weightKg = weight.toDouble(),
        activityLevel = activities.indexOf(activity) + 1, referenceEligible = stage != "unspecified",
        lifeStage = stage, menstruating = sex == "女性" && menstruating, useWeightEnergy = useWeight) else null
    val targets = reference.targets(draft)
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("プロフィール", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)) {
            DesignHeading("個人別の栄養基準", "プロフィール", "基準の算出に使う情報を登録します。")
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ProfileNumberField("年齢", age, "歳", Modifier.weight(1f)) { age = it }
                FormChoice("性別（基準算出用）", sex, listOf("男性", "女性"), Modifier.weight(1f)) { sex = it; if (it == "男性") { stage = "none"; menstruating = false } }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                ProfileNumberField("身長", height, "cm", Modifier.weight(1f), decimal = true) { height = it }
                ProfileNumberField("体重", weight, "kg", Modifier.weight(1f), decimal = true) { weight = it }
            }
            FormChoice("身体活動レベル", activity,
                listOf("低い（レベル I）", "ふつう（レベル II）", "高い（レベル III）"),
                Modifier.fillMaxWidth()) { activity = it }
            if (sex == "女性") {
                FormChoice("妊娠・授乳の状態", DietaryReference.stageLabels.getValue(stage),
                    DietaryReference.stageLabels.values.toList(), Modifier.fillMaxWidth()) { label ->
                    stage = DietaryReference.stageLabels.entries.first { it.value == label }.key
                }
                if (stage == "none") Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                    Checkbox(menstruating, { menstruating = it })
                    Text("月経あり（鉄の参考値に反映）", fontSize = 11.sp)
                }
            }
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                Checkbox(useWeight, { useWeight = it })
                Text("体重をエネルギーの概算に反映（成人）", fontSize = 11.sp)
            }
            DesignCard(color = Mint) {
                Text("1日の参考値", fontSize = 14.sp, fontWeight = FontWeight.Bold)
                nutrientLabels.forEach { (key, label) -> DataRow(label.first, referenceText(targets.references[key]) + " " + label.second) }
            }
            Label(targets.note)
            Label("1歳以上の2025年版基準を参照。妊娠期・授乳期は付加量を反映します。1〜5歳の活動量は普通を使用します。")
            Label("体重による概算は、BMI 18.5〜24.9の成人・妊娠授乳以外が対象です。対象外は参照体位の表を使います。")
            Label("出典：日本人の食事摂取基準（2025年版）。参考情報であり、診断や治療を目的としません。")
            TextButton(onClick = onSettings) { Text("アプリ設定（テーマ・接続先）") }
            if (!valid) Text("年齢は1〜120歳、身長・体重は正の有限数を入力してください。妊娠・授乳の選択は12〜59歳の女性が対象です。",
                color = MaterialTheme.colorScheme.error, fontSize = 11.sp)
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("✓  プロフィールを保存", { onSave(draft!!) }, enabled = valid) }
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
