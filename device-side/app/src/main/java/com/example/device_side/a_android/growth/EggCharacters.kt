package com.example.device_side.a_android.growth

import com.example.device_side.R

/** 添付素材の番号とレベルを対応させる。経験値の計算や保存はこの一覧に含めない。 */
internal data class EggStage(val level: Int, val name: String, val drawable: Int)

internal val EggStages = listOf(
    EggStage(1, "生卵", R.drawable.egg_level_01_raw_egg),
    EggStage(2, "目玉焼き", R.drawable.egg_level_02_fried_egg),
    EggStage(3, "ゆで卵", R.drawable.egg_level_03_boiled_egg),
    EggStage(4, "スクランブルエッグ", R.drawable.egg_level_04_scrambled_eggs),
    EggStage(5, "卵焼き", R.drawable.egg_level_05_tamagoyaki),
    EggStage(6, "茶碗蒸し", R.drawable.egg_level_06_chawanmushi),
    EggStage(7, "オムライス", R.drawable.egg_level_07_omurice),
    EggStage(8, "エッグベネディクト", R.drawable.egg_level_08_eggs_benedict),
    EggStage(9, "とろとろオムライス", R.drawable.egg_level_09_soft_omurice),
    EggStage(10, "スフレオムレツ", R.drawable.egg_level_10_souffle_omelette),
)

internal fun eggStage(level: Int): EggStage = EggStages[level.coerceIn(1, EggStages.size) - 1]
