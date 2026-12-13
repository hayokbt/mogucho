package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun RecommendationsEmptyScreen(
    onConditions: () -> Unit, onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit,
) {
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.padding(horizontal = 20.dp, vertical = 16.dp)) { Label("メニュー推薦", Green) }
        Column(
            Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()).padding(24.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            StatusBadge("♧", Mint, Green)
            Spacer(Modifier.height(22.dp))
            Text("条件に合う候補がありません", fontSize = 20.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
            Spacer(Modifier.height(10.dp))
            Text("予算や条件を見直して、もう一度探してみましょう。\n予算を超えた料理は表示しません。",
                color = Muted, fontSize = 12.sp, lineHeight = 21.sp, textAlign = TextAlign.Center)
            Spacer(Modifier.height(24.dp))
            PrimaryAction("▣  条件を見直す", onConditions)
        }
        MealBottomBar(MealPage.RecommendationsEmpty, onNavigate, onGrowth)
    }
}

@Preview(name = "17 推薦候補なし", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun RecommendationsEmptyPreview() { MealDesignTheme { RecommendationsEmptyScreen({}, {}, {}) } }
