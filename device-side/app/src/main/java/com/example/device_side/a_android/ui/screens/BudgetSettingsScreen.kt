package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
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
internal fun BudgetSettingsScreen(onBack: () -> Unit, onSave: (com.example.device_side.a_android.data.local.entity.BudgetEntity) -> Unit, initial: com.example.device_side.a_android.data.local.entity.BudgetEntity? = null) {
    var perMeal by rememberSaveable { mutableStateOf(initial?.perMeal?.toString() ?: "") }
    var weekly by rememberSaveable { mutableStateOf(initial?.weekly?.toString() ?: "") }
    var monthly by rememberSaveable { mutableStateOf(initial?.monthly?.toString() ?: "") }
    val valid = listOf(perMeal, weekly, monthly).all { it.isBlank() || (it.toIntOrNull() ?: -1) >= 0 }
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("予算設定", onBack)
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            DesignHeading("1食・週・月", "予算を設定", "設定したい期間に、金額を入力してください。")
            BudgetInput("1食の予算", perMeal) { perMeal = it }
            BudgetInput("週の予算", weekly) { weekly = it }
            BudgetInput("月の予算", monthly) { monthly = it }
            DesignCard(color = Mint) {
                Text("食費は入力した実費で集計", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                Label("推定材料費を支出に含めることはありません。\n使う予定のない期間は、空欄のままで設定できます。")
            }
            Label("空欄は未設定、0円は予算0円として保存します。")
            if (!valid) Text("0以上の整数を入力してください。", color = MaterialTheme.colorScheme.error, fontSize = 11.sp)
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("✓  予算を保存", { onSave(com.example.device_side.a_android.data.local.entity.BudgetEntity(perMeal = perMeal.toIntOrNull(), weekly = weekly.toIntOrNull(), monthly = monthly.toIntOrNull())) }, enabled = valid) }
    }
}

@Composable
private fun BudgetInput(label: String, value: String, onValue: (String) -> Unit) {
    OutlinedTextField(value = value, onValueChange = { if (it.length <= 8 && it.all(Char::isDigit)) onValue(it) },
        label = { Text(label, fontSize = 12.sp) }, singleLine = true,
        suffix = { Text("円", fontSize = 12.sp) },
        shape = androidx.compose.foundation.shape.RoundedCornerShape(16.dp),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        modifier = Modifier.fillMaxWidth())
}

@Preview(name = "13 予算設定", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun BudgetSettingsPreview() { MealDesignTheme { BudgetSettingsScreen({}, {}) } }
