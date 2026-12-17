package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.ui.*

@Composable
internal fun PhotoConfirmScreen(path: String?, onBack: () -> Unit, onAnalyze: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("写真を確認", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            PhotoImage(path, Modifier.fillMaxWidth().aspectRatio(1f))
            Text("食事全体が、はっきり写っていますか？")
            DesignNotice("「この写真を解析」で、写真を設定したサーバーへ送信します。プロフィールや食事履歴は送りません。")
        }
        Column(Modifier.padding(20.dp)) {
            PrimaryAction("この写真を解析", onAnalyze, path != null)
            TextButton(onClick = onBack) { Text("撮り直す") }
        }
    }
}
