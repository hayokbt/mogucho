package com.example.device_side.a_android.domain

import com.example.device_side.a_android.data.local.entity.*

data class NutrientTotal(val knownTotal: Double?, val missingMeals: Int, val partial: Boolean) {
    val complete get() = missingMeals == 0 && !partial
}

fun nutritionSummary(meals: List<StoredMeal>): Map<String, NutrientTotal> =
    NutritionValues().asMap().keys.associateWith { key ->
        val values = meals.map { it.nutrition?.values?.asMap()?.get(key) }
        val known = values.filterNotNull()
        NutrientTotal(
            if (known.isEmpty()) null else known.sum(),
            values.count { it == null },
            meals.any { it.meal.nutritionStatus != "estimated" },
        )
    }
