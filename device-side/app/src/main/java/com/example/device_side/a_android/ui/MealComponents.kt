package com.example.device_side.a_android.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.runtime.*
import java.text.NumberFormat
import java.util.Locale

/** デザイン確認用の共通ナビゲーション。 */
@Composable
internal fun MealBottomBar(selected: MealPage, onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit) {
    val tabs = listOf(
        Triple("⌂", "ホーム", MealPage.Home),
        Triple("▤", "履歴", MealPage.History),
        Triple("▥", "食費", MealPage.Budget),
        Triple("♧", "推薦", MealPage.Recommendations),
    )
    val active = when (selected) {
        MealPage.BudgetUnset -> MealPage.Budget
        MealPage.RecommendationsEmpty -> MealPage.Recommendations
        else -> selected
    }
    Surface(color = MaterialTheme.colorScheme.background, contentColor = Forest) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 8.dp)) {
            tabs.forEach { (symbol, title, page) ->
                NavigationTab(symbol, title, active == page, Modifier.weight(1f)) { onNavigate(page) }
            }
            NavigationTab("♙", "育成", active == MealPage.Growth, Modifier.weight(1f), onGrowth)
        }
    }
}

@Composable
private fun NavigationTab(symbol: String, title: String, selected: Boolean, modifier: Modifier, onClick: () -> Unit) {
    Column(
        modifier.clip(RoundedCornerShape(16.dp)).clickable(onClick = onClick).padding(vertical = 4.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(
            Modifier.width(46.dp).height(28.dp).background(if (selected) Mint else Color.Transparent, CircleShape),
            contentAlignment = Alignment.Center,
        ) { Text(symbol, color = if (selected) Green else Muted, fontSize = 20.sp) }
        Text(title, color = if (selected) Green else Muted, fontSize = 10.sp)
    }
}

@Composable
internal fun DesignHeading(eyebrow: String, title: String, description: String) {
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Label(eyebrow, Green)
        Text(title, fontSize = if (title.length > 10) 22.sp else 28.sp, lineHeight = 34.sp, fontWeight = FontWeight.Bold)
        Label(description)
    }
}

@Composable
internal fun DesignCard(
    modifier: Modifier = Modifier,
    color: Color = MaterialTheme.colorScheme.surface,
    compact: Boolean = false,
    content: @Composable ColumnScope.() -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth(), color = color, contentColor = Forest,
        shape = RoundedCornerShape(18.dp), border = BorderStroke(1.dp, Line),
    ) {
        Column(Modifier.padding(if (compact) 12.dp else 16.dp), verticalArrangement = Arrangement.spacedBy(if (compact) 6.dp else 10.dp), content = content)
    }
}

@Composable
internal fun DesignMetric(label: String, value: String, note: String, modifier: Modifier, color: Color = MaterialTheme.colorScheme.surface) {
    DesignCard(modifier, color) {
        Label(label)
        Text(value, fontSize = if (value.length > 6) 24.sp else 28.sp, fontWeight = FontWeight.Bold, lineHeight = 34.sp)
        Label(note)
    }
}

@Composable
internal fun DesignNotice(text: String, warning: Boolean = false) {
    Surface(
        Modifier.fillMaxWidth(), shape = RoundedCornerShape(14.dp),
        color = if (warning) Amber else Mint,
    ) {
        Text(text, Modifier.padding(14.dp), fontSize = 11.sp, lineHeight = 18.sp,
            color = if (warning) Color(0xFF8E6824) else Green)
    }
}

@Composable
internal fun PageHeader(title: String, onBack: () -> Unit, dark: Boolean = false) {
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
internal fun PrimaryAction(text: String, onClick: () -> Unit, enabled: Boolean = true) {
    Button(onClick = onClick, enabled = enabled, shape = CircleShape,
        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
        colors = ButtonDefaults.buttonColors(containerColor = Green, contentColor = MaterialTheme.colorScheme.onPrimary),
    ) { Text(text, fontWeight = FontWeight.Bold, fontSize = 14.sp) }
}

@Composable
internal fun Label(text: String, color: Color = Muted) {
    Text(text, color = color, fontSize = 11.sp, lineHeight = 18.sp)
}

@Composable
internal fun StatusBadge(symbol: String, background: Color, foreground: Color) {
    Surface(color = background, shape = RoundedCornerShape(26.dp), modifier = Modifier.size(88.dp)) {
        Box(contentAlignment = Alignment.Center) { Text(symbol, color = foreground, fontSize = 38.sp) }
    }
}

@Composable
internal fun DataRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(label, Modifier.weight(1f), fontSize = 12.sp, color = Muted)
        Text(value, fontSize = 12.sp, fontWeight = FontWeight.Medium)
    }
}

internal fun yen(value: Int): String = "¥" + NumberFormat.getIntegerInstance(Locale.JAPAN).format(value)
