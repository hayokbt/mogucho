package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun RecommendationScreen(
    onRecipe: (String) -> Unit, onConditions: () -> Unit,
    onNavigate: (MealPage) -> Unit, onGrowth: () -> Unit,
) {
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Label("メニュー推薦", Green)
            DesignHeading("RECOMMENDATIONS", "メニュー推薦", "今のあなたに、ちょうどいい一食を。")
            Surface(color = Mint, shape = RoundedCornerShape(14.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("栄養を基準にした組合せ", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    Label("サンプル候補 · 実際の栄養状況とは未連動", Green)
                }
            }
            RecommendationCard(
                rank = 1, title = "たんぱく質をしっかり補う",
                energy = "490 kcal", protein = "34.0 g",
                recipes = listOf(DemoRecipes[0], DemoRecipes[1]), onRecipe = onRecipe,
            )
            RecommendationCard(
                rank = 2, title = "野菜もとれる、やさしい一食",
                energy = "430 kcal", protein = "18.0 g",
                recipes = listOf(DemoRecipes[2], DemoRecipes[1]), onRecipe = onRecipe,
            )
            DesignNotice("推薦はサンプル表示です。\n表示しただけでは、食事・経験値は記録されません。")
            OutlinedButton(onClick = onConditions, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(24.dp)) {
                Text("今日の栄養を確認する", fontSize = 12.sp)
            }
        }
        MealBottomBar(MealPage.Recommendations, onNavigate, onGrowth)
    }
}

@Composable
private fun RecommendationCard(
    rank: Int, title: String, energy: String, protein: String,
    recipes: List<DemoRecipe>, onRecipe: (String) -> Unit,
) {
    DesignCard(color = if (rank == 1) Mint else MaterialTheme.colorScheme.surface, compact = true) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Surface(color = Mint, shape = RoundedCornerShape(8.dp)) {
                Text("候補 $rank", Modifier.padding(horizontal = 8.dp, vertical = 4.dp), fontSize = 10.sp, color = Green)
            }
            Spacer(Modifier.weight(1f))
            Label("1人前の組合せ", Green)
        }
        Text(title, fontWeight = FontWeight.Bold, fontSize = 14.sp)
        recipes.forEach { recipe ->
            Surface(onClick = { onRecipe(recipe.id) }, color = Color.Transparent, contentColor = Forest,
                shape = RoundedCornerShape(8.dp)) {
                Row(Modifier.fillMaxWidth().heightIn(min = 40.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(recipe.name, Modifier.weight(1f), fontSize = 12.sp)
                    Label("${recipe.energy} kcal")
                    Text("  ›", color = Green)
                }
            }
        }
        HorizontalDivider(color = Line)
        Label("エネルギー $energy  ·  たんぱく質 $protein")
        Label("料理をタップして材料・栄養の詳細へ", Green)
    }
}

@Preview(name = "08 メニュー推薦", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun RecommendationPreview() { MealDesignTheme { RecommendationScreen({}, {}, {}, {}) } }
