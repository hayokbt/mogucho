package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun HomeScreen(
    onCapture: () -> Unit, onDemo: () -> Unit, onFeature: () -> Unit,
    onNavigate: (MealPage) -> Unit, onMeal: () -> Unit,
) {
    Column(Modifier.fillMaxSize()) {
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(shape = RoundedCornerShape(12.dp), color = Forest) {
                    Text("も", Modifier.padding(10.dp), color = Color.White, fontWeight = FontWeight.Black)
                }
                Text("もぐもぐぱん", Modifier.weight(1f).padding(start = 10.dp), fontWeight = FontWeight.Bold, fontSize = 20.sp)
                TextButton(onClick = onDemo, contentPadding = PaddingValues(8.dp)) { Text("デモ", fontSize = 11.sp) }
                Surface(shape = CircleShape, color = Mint, modifier = Modifier.size(36.dp).clickable(onClick = onFeature)) {
                    Box(contentAlignment = Alignment.Center) { Text("A", color = Green, fontWeight = FontWeight.Bold) }
                }
            }
            Column {
                Label("6月8日 月曜日  ·  今日もおいしく", color = Green)
                Text("今日の食事", fontSize = 29.sp, fontWeight = FontWeight.Black)
                Label("小さな記録が、元気を育てる。")
            }
            Surface(onClick = { onNavigate(MealPage.Nutrition) }, shape = RoundedCornerShape(20.dp), color = Forest) {
                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("今日のエネルギー", color = Color.White, fontSize = 12.sp, modifier = Modifier.weight(1f))
                        Surface(shape = CircleShape, color = Color.White.copy(alpha = .14f)) {
                            Text("いい調子", Modifier.padding(horizontal = 10.dp, vertical = 4.dp), color = Color.White, fontSize = 10.sp)
                        }
                    }
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text("1,200", color = Color.White, fontSize = 40.sp, fontWeight = FontWeight.Bold)
                        Text(" / 2,200 kcal", Modifier.padding(bottom = 8.dp), color = Color(0xFFB9CFBC), fontSize = 12.sp)
                    }
                    LinearProgressIndicator(
                        progress = { 1200f / 2200f }, modifier = Modifier.fillMaxWidth().height(6.dp).clip(CircleShape),
                        color = Color(0xFFB9D79E), trackColor = Color.White.copy(alpha = .15f),
                    )
                    Text("あと少しで目標の半分。 · 参考値 / UIデモ", color = Color(0xFFCFDDCD), fontSize = 10.sp)
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                MetricCard("今日の食費", "¥1,200", "記録済みの実費", Color.White, Modifier.weight(1f))
                MetricCard("今日の残り予算", "¥600", "あと1食の目安", Mint, Modifier.weight(1f))
            }
            PrimaryAction("＋  食事を撮って記録", onCapture)
            Surface(onClick = { onNavigate(MealPage.Growth) }, shape = RoundedCornerShape(18.dp), color = Color.White, border = BorderStroke(1.dp, Line)) {
                Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Surface(shape = CircleShape, color = Mint) { EggCharacter(3, Modifier.size(58.dp)) }
                    Column(Modifier.weight(1f).padding(horizontal = 12.dp)) {
                        Label("あなたの相棒")
                        Text("ゆで卵", fontWeight = FontWeight.Bold, fontSize = 15.sp)
                        Label("あと40 XPでレベルアップ")
                    }
                    Text("Lv. 3", fontSize = 13.sp, fontWeight = FontWeight.Bold)
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("今日の記録", Modifier.weight(1f), fontSize = 17.sp, fontWeight = FontWeight.Bold)
                TextButton(onClick = { onNavigate(MealPage.History) }) { Text("すべて見る  ›", fontSize = 11.sp) }
            }
            Surface(onClick = onMeal, shape = RoundedCornerShape(16.dp), color = Color.White, border = BorderStroke(1.dp, Line)) {
                Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    MealIllustration(Modifier.size(58.dp).clip(RoundedCornerShape(12.dp)))
                    Column(Modifier.weight(1f).padding(start = 12.dp)) {
                        Label("昼食  ·  12:30")
                        Text("鶏むね肉のワンプレート", fontSize = 13.sp, fontWeight = FontWeight.Bold)
                        Label("サンプルの食事記録")
                    }
                    Text("360\nkcal", textAlign = TextAlign.End, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
        MealBottomBar(MealPage.Home, onNavigate) { onNavigate(MealPage.Growth) }
    }
}

@Composable
private fun MetricCard(label: String, value: String, detail: String, color: Color, modifier: Modifier) {
    Surface(modifier, shape = RoundedCornerShape(16.dp), color = color, border = BorderStroke(1.dp, Line)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Label(label)
            Text(value, fontSize = 27.sp, fontWeight = FontWeight.Bold)
            Label(detail)
        }
    }
}

@Preview(name = "01 ホーム", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun HomePreview() { MealDesignTheme { HomeScreen({}, {}, {}, {}, {}) } }
