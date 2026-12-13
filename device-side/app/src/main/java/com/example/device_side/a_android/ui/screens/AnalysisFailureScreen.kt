package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun AnalysisFailureScreen(onRetry: () -> Unit, onBack: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("食事の解析", onBack)
        Column(Modifier.weight(1f).fillMaxWidth().padding(26.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
            StatusBadge("⚠", Amber, Color(0xFF9C742A))
            Spacer(Modifier.height(22.dp))
            Text("食事を解析できませんでした", fontSize = 20.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
            Spacer(Modifier.height(12.dp))
            Text("通信状況を確認して、もう一度お試しください。\n料理が明るく、全体が写るように撮影してください。",
                color = Muted, fontSize = 12.sp, textAlign = TextAlign.Center, lineHeight = 21.sp)
            Spacer(Modifier.height(18.dp))
            Text("食事はまだ記録されていません。", fontSize = 11.sp, color = Color(0xFF9C742A))
        }
        Column(Modifier.padding(20.dp)) {
            PrimaryAction("▣  もう一度撮影", onRetry)
            TextButton(onClick = onBack, modifier = Modifier.fillMaxWidth()) { Text("ホームに戻る", fontSize = 12.sp) }
        }
    }
}

@Preview(name = "15 解析失敗", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun FailurePreview() { MealDesignTheme { AnalysisFailureScreen({}, {}) } }
