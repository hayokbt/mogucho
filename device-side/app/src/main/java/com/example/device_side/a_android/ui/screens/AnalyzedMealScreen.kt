package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.domain.JapaneseTime
import com.example.device_side.a_android.network.Analysis
import com.example.device_side.a_android.ui.*
import java.time.LocalTime
import java.time.format.DateTimeFormatter

@Composable
internal fun AnalyzedMealScreen(result: Analysis, photo: String?, onBack: () -> Unit, onSave: (String, String, Long, Boolean) -> Unit) {
    var name by rememberSaveable(result.id) { mutableStateOf(result.name) }
    var type by rememberSaveable(result.id) { mutableStateOf("昼食") }
    var date by rememberSaveable(result.id) { mutableStateOf(JapaneseTime.today().toString()) }
    var time by rememberSaveable(result.id) { mutableStateOf(LocalTime.now(JapaneseTime.zone).format(DateTimeFormatter.ofPattern("HH:mm"))) }
    var keep by rememberSaveable(result.id) { mutableStateOf(true) }
    var menu by remember { mutableStateOf(false) }
    val timestamp = runCatching { JapaneseTime.timestamp(date, time) }.getOrNull()
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("解析結果", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            PhotoImage(photo, Modifier.fillMaxWidth().aspectRatio(1.4f))
            DesignHeading("食事の推定結果", name.ifBlank { "食事" }, "材料・重量・栄養は推定値です。")
            if (!result.canRegister) DesignNotice("料理の材料を確認できないため、この写真は記録できません。料理を撮り直してください。", true)
            OutlinedTextField(name, { if (it.length <= 100) name = it }, label = { Text("料理名") },
                singleLine = true, modifier = Modifier.fillMaxWidth())
            DesignCard {
                result.ingredients.forEach { DataRow(it.name, number(it.weightG) + " g") }
                DataRow("総重量 / その他", number(result.weight) + " / " + number(result.unidentified) + " g")
            }
            DesignCard {
                Text("栄養状態: ${result.status}")
                nutrientLabels.forEach { (key, label) -> DataRow(label.first, number(result.nutrition.asMap()[key]) + " " + label.second) }
            }
            result.warnings.forEach { DesignNotice(it, true) }
            DesignNotice("隠れた調味料などは含まれない場合があります。推定値を実測値として扱わないでください。", true)
            Box {
                OutlinedButton(onClick = { menu = true }) { Text("食事 · $type") }
                DropdownMenu(menu, { menu = false }) {
                    listOf("朝食", "昼食", "夕食", "間食").forEach { value ->
                        DropdownMenuItem(text = { Text(value) }, onClick = { type = value; menu = false })
                    }
                }
            }
            MealDateTimeFields(date, time, { date = it }, { time = it })
            Row(verticalAlignment = Alignment.CenterVertically) {
                Checkbox(keep, { keep = it })
                Text("写真を端末内の記録に残す")
            }
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("食事を記録", { onSave(name, type, timestamp!!, keep) }, timestamp != null && result.canRegister) }
    }
}
