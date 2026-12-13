package com.example.device_side.a_android.ui

/** デザイン用の固定記録。保存層のモデル・集計ロジックには依存させない。 */
internal data class DemoMeal(
    val id: String, val type: String, val time: String, val name: String,
    val energy: Int, val actualPrice: Int, val estimatedPrice: Int,
    val ingredients: List<Pair<String, String>>, val protein: String,
    val fat: String, val carbohydrate: String, val salt: String,
)

internal val DemoMeals = listOf(
    DemoMeal("breakfast", "朝食", "08:00", "おにぎりとお味噌汁", 360, 300, 160,
        listOf("ごはん" to "150 g", "豆腐" to "40 g", "わかめ" to "5 g"), "10.0 g", "5.2 g", "68.0 g", "1.8 g"),
    DemoMeal("lunch", "昼食", "12:30", "鶏むね肉のワンプレート", 520, 600, 280,
        listOf("ごはん" to "180 g", "鶏むね肉" to "130 g", "ブロッコリー" to "50 g"), "38.0 g", "8.2 g", "70.0 g", "1.2 g"),
    DemoMeal("dinner", "夕食", "19:00", "豆腐と野菜のスープ", 320, 300, 180,
        listOf("豆腐" to "150 g", "にんじん" to "50 g", "キャベツ" to "80 g"), "16.0 g", "9.5 g", "42.0 g", "1.5 g"),
)

internal data class DemoRecipe(
    val id: String, val name: String, val price: Int, val energy: Int, val weight: Int,
    val protein: String, val salt: String, val ingredients: List<Pair<String, String>>,
)

internal val DemoRecipes = listOf(
    DemoRecipe("chicken", "鶏むね肉のソテー", 250, 240, 150, "30.0 g", "0.8 g",
        listOf("鶏むね肉" to "120 g", "ブロッコリー" to "25 g", "オリーブオイル" to "5 g")),
    DemoRecipe("rice", "ごはん", 100, 250, 160, "4.0 g", "0.0 g",
        listOf("炊飯米" to "160 g")),
    DemoRecipe("tofu", "豆腐と野菜のあんかけ", 200, 180, 200, "14.0 g", "1.0 g",
        listOf("豆腐" to "120 g", "にんじん" to "30 g", "キャベツ" to "50 g")),
)

