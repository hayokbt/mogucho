package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.links.RecipeLink
import com.example.device_side.a_android.network.RecipeDetail
import com.example.device_side.a_android.state.RemoteState
import com.example.device_side.a_android.ui.*

@Composable
internal fun RemoteRecipeScreen(state: RemoteState<RecipeDetail>, onBack: () -> Unit, onLoad: () -> Unit,
    onCancel: () -> Unit, onSettings: () -> Unit, onMessage: (String) -> Unit) {
    val context = LocalContext.current
    Column(Modifier.fillMaxSize()) {
        PageHeader("料理詳細", onBack)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            RemoteContent(state, onLoad, onCancel, onSettings) { recipe ->
                DesignHeading("1人前", recipe.name, "仕上がり重量: ${number(recipe.weight)} g")
                DesignCard {
                    Text("使用材料（1人前）")
                    recipe.ingredients.forEach {
                        DataRow(it.name, number(it.weight) + " g")
                        Label(if (it.basis == "prepared") "食べる状態の可食部" else "投入時の可食部（加熱前）")
                    }
                    Label("投入量の合計と、仕上がり重量は異なる場合があります。")
                }
                DesignCard {
                    Text("栄養（欠損は —）")
                    nutrientLabels.forEach { (key, label) -> DataRow(label.first, number(recipe.nutrition.asMap()[key]) + " " + label.second) }
                }
                recipe.note?.let { DesignNotice(it, true) }
                DesignNotice("分量・栄養はアプリ独自の標準構成です。リンク先の分量・栄養値そのものではありません。")
                PrimaryAction("ブラウザでレシピを見る", {
                    if (!RecipeLink.open(context, recipe.url!!)) onMessage("レシピを開けませんでした。ブラウザを確認してください。")
                }, RecipeLink.valid(recipe.url))
            }
        }
    }
}
