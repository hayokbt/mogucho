package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*

@Composable
internal fun RecipeDetailScreen(recipe: DemoRecipe, onBack: () -> Unit, onOpenRecipe: () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("料理詳細", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)) {
            DesignHeading("RECIPE DETAIL  /  1人前", recipe.name, "材料の目安と、栄養をチェック")
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                DesignMetric("推定材料費", yen(recipe.price), "1人前の参考価格", Modifier.weight(1f), Mint)
                DesignMetric("エネルギー", recipe.energy.toString(), "kcal · 1人前", Modifier.weight(1f))
            }
            DesignCard {
                Text("使用材料（1人前）", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                recipe.ingredients.forEach { (name, weight) -> DataRow(name, weight) }
                HorizontalDivider(color = Line)
                DataRow("基準重量", "${recipe.weight} g")
            }
            DesignCard {
                Text("栄養の目安", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                DataRow("たんぱく質", recipe.protein)
                DataRow("食塩相当量", recipe.salt)
                Label("栄養と価格はデザイン用のサンプル値です。")
            }
            DesignNotice("詳しいレシピは外部サイトで\n調理手順は、紹介先のレシピをご確認ください。")
        }
        Column(Modifier.padding(20.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Label("UIデモ · レシピURLはまだ登録されていません。")
            Spacer(Modifier.height(6.dp))
            PrimaryAction("↗  ブラウザでレシピを見る", onOpenRecipe)
        }
    }
}

@Preview(name = "09 料理詳細", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun RecipeDetailPreview() { MealDesignTheme { RecipeDetailScreen(DemoRecipes[0], {}, {}) } }
