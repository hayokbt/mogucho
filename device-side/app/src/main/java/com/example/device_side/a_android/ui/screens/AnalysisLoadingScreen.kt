package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun AnalysisLoadingScreen(onCancel: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("食事の解析", onCancel)
        Column(Modifier.weight(1f).fillMaxWidth().padding(30.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
            StatusBadge("▣", Mint, Green)
            Spacer(Modifier.height(22.dp))
            Text("画像を解析しています", fontSize = 21.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(10.dp))
            Text("材料と栄養を、ひとつずつ確認しています。", fontSize = 12.sp, color = Muted, textAlign = TextAlign.Center)
            Spacer(Modifier.height(24.dp))
            LinearProgressIndicator(modifier = Modifier.width(140.dp).height(5.dp).clip(CircleShape), color = Green, trackColor = Mint)
            Spacer(Modifier.height(14.dp))
            Label("デモの解析結果を表示します")
        }
        Box(Modifier.padding(20.dp)) { PrimaryAction("‹  写真の確認に戻る", onCancel) }
    }
}

@Preview(name = "14 解析中", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun LoadingPreview() { MealDesignTheme { AnalysisLoadingScreen {} } }
