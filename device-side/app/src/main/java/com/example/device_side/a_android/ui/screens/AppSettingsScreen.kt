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
internal fun AppSettingsScreen(initial: com.example.device_side.a_android.data.settings.SettingsState,
    onBack: () -> Unit, onSave: (String, String) -> Unit,
    onCheck: (String) -> Unit = {}, connection: String? = null) {
    var url by rememberSaveable { mutableStateOf(initial.apiBaseUrl) }
    var theme by rememberSaveable { mutableStateOf(initial.themeMode) }
    val valid = runCatching { com.example.device_side.a_android.data.settings.AppSettings.normalizeBaseUrl(url) }.isSuccess
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("アプリ設定", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            OutlinedTextField(url, { url = it }, label = { Text("API接続先（任意）") }, placeholder = { Text("http://192.168.1.10:8000/") },
                modifier = Modifier.fillMaxWidth(), singleLine = true, isError = !valid)
            Label("写真の送信先です。エミュレーターからPCへは http://10.0.2.2:8000/ を指定します。HTTPはDebug版のみ対応しています。")
            OutlinedButton(onClick = { onCheck(url) }, enabled = valid && url.isNotBlank()) { Text("接続を確認") }
            connection?.let { DesignNotice(it) }
            Text("テーマ", fontWeight = FontWeight.Bold)
            listOf("light" to "ライト", "dark" to "ダーク", "system" to "端末に合わせる").forEach { (value, label) ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(selected = theme == value, onClick = { theme = value })
                    Text(label)
                }
            }
            Label(if (initial.onboardingCompleted) "プロフィール登録済み" else "プロフィール未登録")
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("設定を保存", { onSave(url, theme) }, valid) }
    }
}
