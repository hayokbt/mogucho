package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.ui.*

@Composable
internal fun RejectedMealScreen(nonFood: Boolean, message: String, onBack: () -> Unit, onRetake: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader(if (nonFood) "料理の写真ではありません" else "料理を確認できませんでした", onBack)
        Column(Modifier.weight(1f).padding(20.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
            DesignNotice(message, true)
            Text("この写真は食事として登録できません。食事・経験値は記録していません。")
            Text("料理全体が写るようにして、明るい場所で撮り直してください。")
        }
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            PrimaryAction("料理を撮り直す", onRetake)
            TextButton(onClick = onBack) { Text("写真の確認に戻る") }
        }
    }
}
