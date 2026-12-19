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
import androidx.compose.ui.platform.LocalContext
import android.content.pm.ApplicationInfo
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.state.LocalUiState
import com.example.device_side.a_android.state.RemoteState
import com.example.device_side.a_android.network.LanServer
import java.time.LocalDate


@Composable
internal fun AppSettingsScreen(initial: com.example.device_side.a_android.data.settings.SettingsState,
    onBack: () -> Unit, onSave: (String, String, String?) -> Unit,
    onCheck: (String, String?) -> Unit = { _, _ -> }, connection: String? = null,
    servers: RemoteState<List<LanServer>> = RemoteState(), onDiscover: () -> Unit = {}, onStopDiscovery: () -> Unit = {}) {
    var url by rememberSaveable { mutableStateOf(initial.apiBaseUrl) }
    var serviceName by rememberSaveable { mutableStateOf(initial.apiServiceName) }
    var theme by rememberSaveable { mutableStateOf(initial.themeMode) }
    val debug = LocalContext.current.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0
    DisposableEffect(Unit) { onDispose { onStopDiscovery() } }
    val valid = runCatching { com.example.device_side.a_android.data.settings.AppSettings.normalizeBaseUrl(url) }.isSuccess
    Column(Modifier.fillMaxSize().imePadding()) {
        PageHeader("アプリ設定", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            if (debug) {
                OutlinedButton(onClick = onDiscover, enabled = !servers.loading) {
                    Text(if (servers.loading) "サーバーを検索中…" else "LAN内のサーバーを探す")
                }
                if (servers.loading) TextButton(onClick = onStopDiscovery) { Text("検索を停止") }
                servers.error?.let { DesignNotice(it) }
                servers.data.orEmpty().forEach { server ->
                    OutlinedButton(onClick = { url = server.url; serviceName = server.name; onStopDiscovery() }, modifier = Modifier.fillMaxWidth()) {
                        Text("${if (serviceName == server.name) "選択中 · " else ""}${server.name}")
                    }
                }
                Label("最初に使うPCを選んで保存すると、IPが変わっても同じサーバーへ自動で接続します。")
            }
            serviceName?.let { DesignNotice("自動接続: $it\nIPは通信時に調べます。URLを手入力すると手動接続に戻ります。") }
            OutlinedTextField(url, { url = it; serviceName = null }, label = { Text("API接続先（任意）") }, placeholder = { Text("http://192.168.1.10:8000/") },
                modifier = Modifier.fillMaxWidth(), singleLine = true, isError = !valid)
            Label("写真の送信先です。エミュレーターからPCへは http://10.0.2.2:8000/ を指定します。HTTPはDebug版のみ対応しています。")
            OutlinedButton(onClick = { onStopDiscovery(); onCheck(url, serviceName) }, enabled = valid && url.isNotBlank()) { Text("接続を確認") }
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
        Box(Modifier.padding(20.dp)) { PrimaryAction("設定を保存", { onSave(url, theme, serviceName) }, valid) }
    }
}
