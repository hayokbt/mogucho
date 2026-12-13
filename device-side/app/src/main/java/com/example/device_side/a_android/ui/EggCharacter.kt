package com.example.device_side.a_android.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.example.device_side.a_android.growth.EggStages
import com.example.device_side.a_android.growth.eggStage

@Composable
internal fun EggCharacter(level: Int, modifier: Modifier = Modifier) {
    val stage = eggStage(level)
    Image(
        painter = painterResource(stage.drawable),
        contentDescription = "Lv.${stage.level} ${stage.name}",
        modifier = modifier, contentScale = ContentScale.Fit,
    )
}

@Preview(name = "キャラクター Lv.1〜10", showBackground = true, widthDp = 360, heightDp = 800)
@Composable
private fun EggStagesPreview() {
    MealDesignTheme {
        Column(Modifier.fillMaxSize().padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            EggStages.chunked(2).forEach { pair ->
                Row(Modifier.weight(1f)) {
                    pair.forEach { stage ->
                        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                            EggCharacter(stage.level, Modifier.weight(1f).fillMaxWidth())
                            Label("Lv.${stage.level} ${stage.name}", Green)
                        }
                    }
                }
            }
        }
    }
}
