package com.example.device_side.a_android.ui

import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.data.repository.MealDraft
import com.example.device_side.a_android.domain.*
import java.time.Instant
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale

internal fun number(value: Double?): String = value?.let { String.format(Locale.JAPAN, "%.1f", it).removeSuffix(".0") } ?: "—"
internal fun money(value: Long?): String = value?.let { "¥" + java.text.NumberFormat.getIntegerInstance(Locale.JAPAN).format(it) } ?: "未設定"
internal val StoredMeal.mealTypeText get() = mapOf("breakfast" to "朝食", "lunch" to "昼食", "dinner" to "夕食", "snack" to "間食")[meal.mealType] ?: meal.mealType
internal val StoredMeal.displayName get() = meal.dishName ?: "料理名未推定"
internal val StoredMeal.isSample get() = meal.modelVersion.startsWith("sample")
internal val StoredMeal.timeText get() = Instant.ofEpochMilli(meal.eatenAt).atZone(JapaneseTime.zone).format(DateTimeFormatter.ofPattern("HH:mm"))
internal fun StoredMeal.nutrient(key: String, unit: String): String = number(nutrition?.values?.asMap()?.get(key)) + " " + unit
internal fun nutrientTotalText(total: NutrientTotal?): String = if (total?.knownTotal == null) "—" else
    (if (total.complete) "" else "既知分 ") + number(total.knownTotal)
internal val nutrientLabels = linkedMapOf(
    "energy_kcal" to ("エネルギー" to "kcal"), "protein_g" to ("たんぱく質" to "g"),
    "fat_g" to ("脂質" to "g"), "carbohydrate_g" to ("炭水化物" to "g"),
    "fiber_g" to ("食物繊維" to "g"), "salt_equivalent_g" to ("食塩相当量" to "g"),
    "calcium_mg" to ("カルシウム" to "mg"), "iron_mg" to ("鉄" to "mg"),
    "potassium_mg" to ("カリウム" to "mg"), "magnesium_mg" to ("マグネシウム" to "mg"),
    "zinc_mg" to ("亜鉛" to "mg"), "vitamin_a_ug" to ("ビタミンA" to "µg"),
    "vitamin_b1_mg" to ("ビタミンB1" to "mg"), "vitamin_b2_mg" to ("ビタミンB2" to "mg"),
    "vitamin_b6_mg" to ("ビタミンB6" to "mg"), "vitamin_b12_ug" to ("ビタミンB12" to "µg"),
    "vitamin_c_mg" to ("ビタミンC" to "mg"), "vitamin_d_ug" to ("ビタミンD" to "µg"),
    "vitamin_e_mg" to ("ビタミンE" to "mg"),
)
internal fun sampleDraft(id: String, price: Int, type: String, eatenAt: Long): MealDraft = MealDraft(
    MealEntity(analysisId = id, dishName = null, mealType = com.example.device_side.a_android.data.repository.MealRepository.mealTypeCode(type), eatenAt = eatenAt,
        mealDate = JapaneseTime.date(eatenAt).toString(), priceYen = price, estimatedPriceYen = 280,
        totalWeightG = 360.0, unidentifiedWeightG = 0.0, nutritionStatus = "partial",
        priceStatus = "estimated", modelVersion = "sample-v1",
        warningsJson = "[\"保存確認用のサンプル解析結果です。実際の食事の推定値ではありません。\"]"),
    listOf(IngredientEntity(ingredientId = "sample_rice", name = "ごはん", weightG = 180.0, confidence = 1.0, estimatedPriceYen = 64),
        IngredientEntity(ingredientId = "sample_chicken", name = "鶏むね肉", weightG = 130.0, confidence = 1.0, estimatedPriceYen = 156),
        IngredientEntity(ingredientId = "sample_broccoli", name = "ブロッコリー", weightG = 50.0, confidence = 1.0, estimatedPriceYen = 60)),
    NutritionValues(energy_kcal = 520.0, protein_g = 38.0, fat_g = 8.2, carbohydrate_g = 70.0, salt_equivalent_g = 1.2),
)
