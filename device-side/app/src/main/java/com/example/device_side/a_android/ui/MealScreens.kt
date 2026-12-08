package com.example.device_side.a_android.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

internal enum class MealPage { Home, Camera, Confirm, Loading, Result, Failure }

/** UIだけで完結するデモ。解析値は固定サンプルで、端末DBへの保存は行わない。 */
@Composable
internal fun MealDesignApp(modifier: Modifier = Modifier) {
    var page by rememberSaveable { mutableStateOf(MealPage.Home) }
    var showPages by rememberSaveable { mutableStateOf(false) }
    var message by rememberSaveable { mutableStateOf<String?>(null) }
    BackHandler(page != MealPage.Home) {
        page = when (page) {
            MealPage.Confirm -> MealPage.Camera
            MealPage.Loading, MealPage.Result, MealPage.Failure -> MealPage.Confirm
            else -> MealPage.Home
        }
    }
    LaunchedEffect(page) {
        if (page == MealPage.Loading) {
            delay(2400)
            page = MealPage.Result
        }
    }
    MealDesignTheme {
        Surface(modifier.fillMaxSize(), color = Cream) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
                Column(Modifier.widthIn(max = 480.dp).fillMaxSize()) {
                    when (page) {
                        MealPage.Home -> HomeScreen(
                            onCapture = { page = MealPage.Camera },
                            onDemo = { showPages = true },
                            onFeature = { message = "この画面は準備中です。今回は撮影・解析のデザインを確認できます。" },
                        )
                        MealPage.Camera -> CameraScreen({ page = MealPage.Home }, { page = MealPage.Confirm })
                        MealPage.Confirm -> ConfirmScreen({ page = MealPage.Camera }, { page = MealPage.Loading })
                        MealPage.Loading -> AnalysisLoadingScreen { page = MealPage.Confirm }
                        MealPage.Result -> AnalysisResultScreen(
                            onBack = { page = MealPage.Confirm },
                            onSave = { message = "記録のデザイン確認が完了しました。デモのため、データは保存されません。" },
                        )
                        MealPage.Failure -> AnalysisFailureScreen(
                            onRetry = { page = MealPage.Camera }, onBack = { page = MealPage.Home },
                        )
                    }
                }
            }
        }
        if (showPages) {
            AlertDialog(
                onDismissRequest = { showPages = false },
                title = { Text("デザインを確認") },
                text = {
                    Column {
                        Text("サンプル画像・固定データを使うUIデモです。", fontSize = 12.sp, color = Muted)
                        listOf(
                            MealPage.Home to "01  ホーム", MealPage.Camera to "02  食事を撮影",
                            MealPage.Confirm to "03  写真を確認", MealPage.Result to "04  解析結果",
                            MealPage.Loading to "14  解析中", MealPage.Failure to "15  解析失敗",
                        ).forEach { (target, label) ->
                            TextButton(onClick = { page = target; showPages = false }) { Text(label) }
                        }
                    }
                },
                confirmButton = { TextButton(onClick = { showPages = false }) { Text("閉じる") } },
            )
        }
        message?.let { text ->
            AlertDialog(
                onDismissRequest = { message = null }, title = { Text("もぐもぐぱん") },
                text = { Text(text) },
                confirmButton = { TextButton(onClick = { message = null }) { Text("閉じる") } },
            )
        }
    }
}

@Composable
private fun HomeScreen(onCapture: () -> Unit, onDemo: () -> Unit, onFeature: () -> Unit) {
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
            Surface(shape = RoundedCornerShape(20.dp), color = Forest) {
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
            Surface(shape = RoundedCornerShape(18.dp), color = Color.White, border = BorderStroke(1.dp, Line)) {
                Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Surface(shape = CircleShape, color = Mint) { Text("♧", Modifier.padding(12.dp), color = Green, fontSize = 24.sp) }
                    Column(Modifier.weight(1f).padding(horizontal = 12.dp)) {
                        Label("あなたの相棒")
                        Text("まめぱん", fontWeight = FontWeight.Bold, fontSize = 15.sp)
                        Label("あと30 EXPでレベルアップ")
                    }
                    Text("Lv. 3", fontSize = 13.sp, fontWeight = FontWeight.Bold)
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("今日の記録", Modifier.weight(1f), fontSize = 17.sp, fontWeight = FontWeight.Bold)
                TextButton(onClick = onFeature) { Text("すべて見る  ›", fontSize = 11.sp) }
            }
            Surface(shape = RoundedCornerShape(16.dp), color = Color.White, border = BorderStroke(1.dp, Line)) {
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
        Surface(color = Color(0xFFF0F5E9)) {
            Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), horizontalArrangement = Arrangement.SpaceAround) {
                listOf("⌂" to "ホーム", "▤" to "栄養", "▥" to "食費", "♧" to "育成", "☷" to "履歴").forEachIndexed { index, (icon, title) ->
                    Column(
                        Modifier.clip(RoundedCornerShape(16.dp)).clickable { if (index != 0) onFeature() }.padding(horizontal = 12.dp, vertical = 4.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                    ) {
                        Text(icon, color = if (index == 0) Green else Muted, fontSize = 20.sp)
                        Text(title, fontSize = 10.sp, color = if (index == 0) Green else Muted)
                    }
                }
            }
        }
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

@Composable
internal fun CameraScreen(onBack: () -> Unit, onCapture: () -> Unit) {
    Column(Modifier.fillMaxSize().background(Color(0xFF142D23))) {
        PageHeader("食事を撮影", onBack, dark = true)
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box(Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(24.dp)).background(Color(0xFF264535)).padding(12.dp)) {
                MealIllustration(Modifier.fillMaxSize().clip(RoundedCornerShape(20.dp)))
                Text("サンプル画像", Modifier.align(Alignment.BottomCenter).padding(12.dp).background(Forest, CircleShape).padding(horizontal = 12.dp, vertical = 5.dp),
                    fontSize = 10.sp, color = Color.White)
            }
            Spacer(Modifier.height(20.dp))
            Text("食事全体が枠に入るように撮影", color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(8.dp))
            Text("明るい場所で、真上から撮るのがおすすめです。", color = Color(0xFFAABFB0), fontSize = 11.sp, textAlign = TextAlign.Center)
        }
        Column(Modifier.fillMaxWidth().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Surface(onClick = onCapture, shape = CircleShape, color = Cream, modifier = Modifier.size(76.dp)) {
                Box(Modifier.padding(6.dp).background(Cream, CircleShape), contentAlignment = Alignment.Center) {
                    Surface(shape = CircleShape, border = BorderStroke(1.dp, Green), color = Cream, modifier = Modifier.fillMaxSize()) {
                        Box(contentAlignment = Alignment.Center) { Text("◎", color = Green, fontSize = 32.sp) }
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
            Text("タップしてサンプル写真を確認", color = Color(0xFFAABFB0), fontSize = 10.sp)
        }
    }
}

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

@Composable
internal fun AnalysisResultScreen(onBack: () -> Unit, onSave: () -> Unit) {
    var price by rememberSaveable { mutableStateOf("600") }
    var mealType by rememberSaveable { mutableStateOf("昼食") }
    var mealMenu by remember { mutableStateOf(false) }
    val priceValid = price.toIntOrNull()?.let { it >= 0 } == true
    Column(Modifier.fillMaxSize()) {
        PageHeader("解析結果", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Surface(color = Mint, shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row {
                        Text("推定総重量  360 g", Modifier.weight(1f), fontWeight = FontWeight.Bold, fontSize = 17.sp)
                        Text("推定値", color = Green, fontSize = 10.sp)
                    }
                    Label("材料と量を推定しました。", color = Green)
                    Label("UIデモ・サンプル結果  /  料理名は未推定", color = Green)
                }
            }
            Surface(color = Color.White, shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Line)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("推定材料", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    DataRow("ごはん", "180 g / ¥64")
                    DataRow("鶏むね肉", "130 g / ¥156")
                    DataRow("ブロッコリー", "50 g / ¥60")
                }
            }
            Surface(color = Color.White, shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Line)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("栄養の目安", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    DataRow("エネルギー", "520 kcal")
                    DataRow("たんぱく質 / 脂質", "38.0 g / 8.2 g")
                    DataRow("炭水化物 / 食塩相当量", "70.0 g / 1.2 g")
                }
            }
            Surface(color = Amber, shape = RoundedCornerShape(14.dp)) {
                Column(Modifier.padding(14.dp)) {
                    Text("そのままの実測値ではありません", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Color(0xFF8E6824))
                    Text("材料・重量・栄養は推定です。隠れた調味料などは\n含まれない場合があります。", color = Color(0xFF8E6824), fontSize = 10.sp, lineHeight = 17.sp)
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Box(Modifier.weight(1f)) {
                    OutlinedButton(onClick = { mealMenu = true }, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth()) { Text("食事  ·  $mealType  ⌄") }
                    DropdownMenu(expanded = mealMenu, onDismissRequest = { mealMenu = false }) {
                        listOf("朝食", "昼食", "夕食", "間食").forEach { type ->
                            DropdownMenuItem(text = { Text(type) }, onClick = { mealType = type; mealMenu = false })
                        }
                    }
                }
                Column(Modifier.weight(1f)) { Label("食事の日時"); Text("6/8  12:30", fontSize = 14.sp, fontWeight = FontWeight.Bold) }
            }
            OutlinedTextField(
                value = price, onValueChange = { value -> if (value.length <= 8 && value.all { it.isDigit() }) price = value },
                modifier = Modifier.fillMaxWidth(), label = { Text("実際に使った金額（円）") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true,
                shape = RoundedCornerShape(12.dp), isError = !priceValid,
                supportingText = { Text(if (priceValid) "推定材料費 ¥280  ·  実費とは別の参考値です" else "0以上の整数を入力してください") },
            )
        }
        Column(Modifier.padding(horizontal = 20.dp, vertical = 12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Label("デモ表示です。記録は保存されません。")
            Spacer(Modifier.height(6.dp))
            PrimaryAction("✓  食事を記録", onSave, enabled = priceValid)
        }
    }
}

@Composable
private fun PageHeader(title: String, onBack: () -> Unit, dark: Boolean = false) {
    Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        TextButton(onClick = onBack, contentPadding = PaddingValues(0.dp), modifier = Modifier.size(48.dp)) {
            Surface(shape = CircleShape, color = if (dark) Color(0xFF365044) else Mint) {
                Text("‹", Modifier.padding(horizontal = 11.dp, vertical = 2.dp), color = if (dark) Color.White else Green, fontSize = 24.sp)
            }
        }
        Text(title, fontSize = 16.sp, fontWeight = FontWeight.Bold, color = if (dark) Color.White else Forest)
    }
}

@Composable
private fun PrimaryAction(text: String, onClick: () -> Unit, enabled: Boolean = true) {
    Button(onClick = onClick, enabled = enabled, shape = CircleShape,
        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
        colors = ButtonDefaults.buttonColors(containerColor = Green),
    ) { Text(text, fontWeight = FontWeight.Bold, fontSize = 14.sp) }
}

@Composable
private fun Label(text: String, color: Color = Muted) {
    Text(text, color = color, fontSize = 11.sp, lineHeight = 18.sp)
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

@Composable
private fun StatusBadge(symbol: String, background: Color, foreground: Color) {
    Surface(color = background, shape = RoundedCornerShape(26.dp), modifier = Modifier.size(88.dp)) {
        Box(contentAlignment = Alignment.Center) { Text(symbol, color = foreground, fontSize = 38.sp) }
    }
}

@Composable
private fun DataRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(label, Modifier.weight(1f), fontSize = 12.sp, color = Muted)
        Text(value, fontSize = 12.sp, fontWeight = FontWeight.Medium)
    }
}

@Preview(name = "01 ホーム", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun HomePreview() { MealDesignTheme { HomeScreen({}, {}, {}) } }

@Preview(name = "02 食事を撮影", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun CameraPreview() { MealDesignTheme { CameraScreen({}, {}) } }

@Preview(name = "03 写真を確認", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun ConfirmPreview() { MealDesignTheme { ConfirmScreen({}, {}) } }

@Preview(name = "04 解析結果", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun ResultPreview() { MealDesignTheme { AnalysisResultScreen({}, {}) } }

@Preview(name = "14 解析中", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun LoadingPreview() { MealDesignTheme { AnalysisLoadingScreen {} } }

@Preview(name = "15 解析失敗", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun FailurePreview() { MealDesignTheme { AnalysisFailureScreen({}, {}) } }
