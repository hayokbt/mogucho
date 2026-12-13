package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.growth.EggStages
import com.example.device_side.a_android.growth.eggStage
import com.example.device_side.a_android.ui.*

@Composable
internal fun GrowthScreen(onNavigate: (MealPage) -> Unit) {
    var level by rememberSaveable { mutableStateOf(3) }
    var showLevels by remember { mutableStateOf(false) }
    val stage = eggStage(level)
    Column(Modifier.fillMaxSize()) {
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Text("育成", fontSize = 17.sp, fontWeight = FontWeight.Bold)
            Surface(color = Mint, shape = RoundedCornerShape(24.dp)) {
                EggCharacter(level, Modifier.fillMaxWidth().height(230.dp).padding(14.dp))
            }
            DesignHeading("記録を続けて育てる", "たまごの成長", "毎日の一食が、成長につながる。")
            DesignCard {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Lv. $level  ${stage.name}", Modifier.weight(1f), fontWeight = FontWeight.Bold, fontSize = 16.sp)
                    Surface(color = Mint, shape = CircleShape) {
                        Text(if (level == 10) "MAX LEVEL" else "60 / 100 XP",
                            Modifier.padding(horizontal = 8.dp, vertical = 4.dp), color = Green, fontSize = 10.sp)
                    }
                }
                LinearProgressIndicator(
                    progress = { if (level == 10) 1f else .6f },
                    modifier = Modifier.fillMaxWidth().height(7.dp).clip(CircleShape),
                    color = Green, trackColor = Mint,
                )
                Label(if (level == 10) "最後の成長段階です。" else "次のレベルまで 40 XP")
            }
            DesignCard {
                Row {
                    Text("食事を記録", Modifier.weight(1f), fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    Text("+10 XP", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                }
                Label("記録や継続利用で成長します。")
            }
            Column {
                Label("成長段階をプレビュー")
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = { level-- }, enabled = level > 1) { Text("‹", fontSize = 24.sp) }
                    Box(Modifier.weight(1f)) {
                        OutlinedButton(onClick = { showLevels = true }, modifier = Modifier.fillMaxWidth(), shape = CircleShape) {
                            Text("Lv. $level  ${stage.name}  ⌄", fontSize = 12.sp)
                        }
                        DropdownMenu(expanded = showLevels, onDismissRequest = { showLevels = false }) {
                            EggStages.forEach { entry ->
                                DropdownMenuItem(
                                    text = { Text("Lv. ${entry.level}  ${entry.name}") },
                                    onClick = { level = entry.level; showLevels = false },
                                )
                            }
                        }
                    }
                    TextButton(onClick = { level++ }, enabled = level < 10) { Text("›", fontSize = 24.sp) }
                }
                Label("UIデモ · 経験値・成長条件は仮の表示です。")
            }
        }
        MealBottomBar(MealPage.Growth, onNavigate) { onNavigate(MealPage.Growth) }
    }
}

@Preview(name = "10 育成", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun GrowthPreview() { MealDesignTheme { GrowthScreen {} } }
