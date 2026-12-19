package com.example.device_side.a_android.network

import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.data.repository.MealDraft
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.domain.JapaneseTime
import org.json.JSONArray

data class Health(val status: String, val modelLoaded: Boolean, val databaseReady: Boolean)
data class Analysis(val id: String, val version: String, val name: String,
    val weight: Double, val unidentified: Double, val ingredients: List<IngredientEntity>,
    val nutrition: NutritionValues, val status: String, val warnings: List<String>) {
    val canRegister get() = ingredients.any { it.weightG.isFinite() && it.weightG > 0 }
    fun draft(type: String, time: Long, image: String?, editedName: String = name) = MealDraft(
        MealEntity(analysisId = id, dishName = MealRepository.mealName(editedName),
            mealType = MealRepository.mealTypeCode(type), eatenAt = time, mealDate = JapaneseTime.date(time).toString(),
            totalWeightG = weight, unidentifiedWeightG = unidentified, nutritionStatus = status,
            modelVersion = version, warningsJson = JSONArray(warnings).toString(), imagePath = image),
        ingredients, nutrition)
}
data class RecipeSummary(val id: String, val name: String, val weight: Double)
data class Recommendation(val rank: Int, val score: Double, val recipes: List<RecipeSummary>, val nutrition: NutritionValues)
data class RecipeIngredient(val id: String, val name: String, val weight: Double, val basis: String)
data class RecipeDetail(val id: String, val name: String, val weight: Double, val nutrition: NutritionValues,
    val url: String?, val ingredients: List<RecipeIngredient>, val note: String?)
class ApiException(val code: String, override val message: String) : Exception(message)
