package com.example.device_side.a_android.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.device_side.a_android.ui.*
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.state.LocalUiState
import java.time.LocalDate

@Composable
internal fun NutritionScreen(onBack: () -> Unit, state: LocalUiState = LocalUiState(loading = false)) {
    Column(Modifier.fillMaxSize()) {
        PageHeader("今日の栄養", onBack)
        Column(Modifier.verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            DesignHeading(state.today.toString(), "今日の栄養", "保存した食事の推定値を集計")
            if (state.todayMeals.isEmpty()) DesignNotice("今日の記録はまだありません。")
            nutrientLabels.forEach { (key, label) ->
                val total = state.nutrition[key]
                val target = when (key) { "energy_kcal" -> state.targets.energy; "protein_g" -> state.targets.protein; else -> null }
                DesignCard(compact = true, color = if (key == "energy_kcal") Mint else MaterialTheme.colorScheme.surface) {
                    DataRow(label.first, nutrientTotalText(total) + (target?.let { " / " + number(it) } ?: "") + " " + label.second)
                    if (total?.complete == false) Label("未測定・部分値を含みます。欠損を0として補完していません。")
                }
            }
            if (state.todayMeals.any { it.isSample }) DesignNotice("保存確認用サンプルを含む集計です。", true)
            DesignNotice("参考値は18歳以上・妊娠授乳以外の参照体位に対する目安です。単日だけで不足・過剰を断定しません。")
            Label("出典：日本人の食事摂取基準（2025年版）")
        }
    }
}

@Preview(showBackground = true)
@Composable
private fun NutritionPreview() { MealDesignTheme { NutritionScreen({}) } }
