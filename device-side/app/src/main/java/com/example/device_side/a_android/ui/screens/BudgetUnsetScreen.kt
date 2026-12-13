package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun BudgetUnsetScreen(onSetup: () -> Unit, onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.padding(horizontal = 20.dp, vertical = 16.dp)) { Label("食費・予算", Green) }
        Column(
            Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()).padding(24.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            StatusBadge("▣", Mint, Green)
            Spacer(Modifier.height(22.dp))
            Text("食費の予算が未設定です", fontSize = 20.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
            Spacer(Modifier.height(10.dp))
            Text("1食・週・月の予算を設定すると、\n使える金額や残りの予算を確認できます。",
                color = Muted, fontSize = 12.sp, lineHeight = 21.sp, textAlign = TextAlign.Center)
            Spacer(Modifier.height(24.dp))
            PrimaryAction("▣  予算を設定する", onSetup)
        }
        MealBottomBar(MealPage.BudgetUnset, onNavigate, onGrowth)
    }
}

@Preview(name = "16 予算未設定", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun BudgetUnsetPreview() { MealDesignTheme { BudgetUnsetScreen({}, {}, {}) } }
