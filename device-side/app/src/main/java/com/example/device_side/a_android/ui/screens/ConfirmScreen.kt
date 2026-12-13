package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun ConfirmScreen(onBack: () -> Unit, onAnalyze: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("写真を確認", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            MealIllustration(Modifier.fillMaxWidth().aspectRatio(1.35f).clip(RoundedCornerShape(22.dp)))
            Column {
                Label("PHOTO CHECK", color = Green)
                Text("写真を確認", fontSize = 28.sp, fontWeight = FontWeight.Bold)
                Label("食事全体が、はっきり写っていますか？")
            }
            InfoCard("この写真でOK？", "料理が見切れず、明るく写っているほど、\n材料や量を推定しやすくなります。")
            Label("UIデモ：実際の写真撮影・画像送信は行いません。")
        }
        Column(Modifier.padding(20.dp)) {
            PrimaryAction("▣  この写真を解析", onAnalyze)
            TextButton(onClick = onBack, modifier = Modifier.fillMaxWidth()) { Text("撮り直す", fontSize = 12.sp) }
        }
    }
}

@Composable
private fun InfoCard(title: String, description: String) {
    Surface(color = Color.White, shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Line), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(title, fontSize = 13.sp, fontWeight = FontWeight.Bold)
            Label(description)
        }
    }
}

@Preview(name = "03 写真を確認", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun ConfirmPreview() { MealDesignTheme { ConfirmScreen({}, {}) } }
