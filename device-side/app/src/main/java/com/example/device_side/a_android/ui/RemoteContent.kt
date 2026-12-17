package com.example.device_side.a_android.ui

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.state.RemoteState

@Composable
internal fun <T> RemoteContent(state: RemoteState<T>, onRetry: () -> Unit, onCancel: () -> Unit,
    onSettings: () -> Unit, content: @Composable (T) -> Unit) {
    when {
        state.loading -> Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            CircularProgressIndicator()
            Text("サーバーへ問い合わせています…")
            TextButton(onClick = onCancel) { Text("キャンセル") }
        }
        state.error != null -> Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            DesignNotice(state.error, true)
            PrimaryAction("再試行", onRetry)
            TextButton(onClick = onSettings) { Text("接続先・アプリ設定") }
        }
        state.data != null -> content(state.data)
        else -> Column(Modifier.padding(20.dp)) { PrimaryAction("読み込む", onRetry) }
    }
}
