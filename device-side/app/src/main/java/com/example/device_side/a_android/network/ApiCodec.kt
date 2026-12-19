package com.example.device_side.a_android.network

import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.state.LocalUiState
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.abs

/** null/既知0を区別し、旧価格付き応答や壊れた値を保存層へ入れない。 */
object ApiCodec {
    private fun JSONObject.keysOnly(vararg names: String) {
        require(keys().asSequence().all { it in names })
    }
    private fun JSONObject.text(key: String): String = (get(key) as? String)?.also { require(it.isNotBlank()) }
        ?: error("Expected string")
    private fun JSONObject.optionalText(key: String): String? = if (isNull(key)) null else text(key)
    private fun JSONObject.num(key: String): Double = (get(key) as? Number)?.toDouble()?.also {
        require(it.isFinite() && it >= 0)
    } ?: error("Expected number")
    private fun JSONObject.optionalNum(key: String): Double? = if (isNull(key)) null else num(key)
    private fun JSONArray.objects() = (0 until length()).map { getJSONObject(it) }
    private fun JSONArray.strings() = (0 until length()).map { get(it) as String }
    fun nutrition(o: JSONObject): NutritionValues {
        val keys = NutritionValues().asMap().keys
        require(o.keys().asSequence().all { it in keys })
        val n = keys.associateWith { o.optionalNum(it) }
        return NutritionValues(n["energy_kcal"], n["protein_g"], n["fat_g"], n["carbohydrate_g"],
            n["fiber_g"], n["salt_equivalent_g"], n["calcium_mg"], n["iron_mg"], n["potassium_mg"],
            n["magnesium_mg"], n["zinc_mg"], n["vitamin_a_ug"], n["vitamin_b1_mg"], n["vitamin_b2_mg"],
            n["vitamin_b6_mg"], n["vitamin_b12_ug"], n["vitamin_c_mg"], n["vitamin_d_ug"], n["vitamin_e_mg"])
    }
    fun health(o: JSONObject): Health {
        o.keysOnly("status", "model_loaded", "database_ready", "model_version")
        val status = o.text("status")
        require(status in listOf("ok", "degraded", "scaffold"))
        return Health(status, o.get("model_loaded") as Boolean, o.get("database_ready") as Boolean)
    }
    fun analysis(o: JSONObject): Analysis {
        o.keysOnly("analysis_id", "model_version", "dish_name", "dish_confidence", "estimated_total_weight_g",
            "unidentified_weight_g", "ingredients", "nutrition", "nutrition_status", "warnings")
        val ingredients = o.getJSONArray("ingredients").objects().map {
            it.keysOnly("ingredient_id", "name", "estimated_weight_g", "confidence")
            IngredientEntity(ingredientId = it.text("ingredient_id"), name = it.text("name"),
                weightG = it.num("estimated_weight_g"))
        }
        require(ingredients.map { it.ingredientId }.distinct().size == ingredients.size)
        if (ingredients.none { it.weightG > 0 }) {
            throw ApiException("FOOD_NOT_RECOGNIZED", ApiClient.errorMessage("FOOD_NOT_RECOGNIZED", 422))
        }
        val weight = o.num("estimated_total_weight_g")
        val unidentified = o.num("unidentified_weight_g")
        require(abs(weight - unidentified - ingredients.sumOf { it.weightG }) <= .1 + 1e-8)
        // 古いサーバーの信頼度は受信できるが、表示・保存・判定には使用しない。
        val name = com.example.device_side.a_android.data.repository.MealRepository.mealName(o.optionalText("dish_name"))
        val nutrients = nutrition(o.getJSONObject("nutrition"))
        val values = nutrients.asMap().values
        val status = o.text("nutrition_status")
        require(when (status) {
            "unavailable" -> values.all { it == null }
            "estimated" -> values.all { it != null } && unidentified == 0.0
            "partial" -> values.any { it != null }
            else -> false
        })
        return Analysis(o.text("analysis_id"), o.text("model_version"), name, weight, unidentified,
            ingredients, nutrients, status, o.getJSONArray("warnings").strings())
    }
    fun recommendations(o: JSONObject): List<Recommendation> {
        o.keysOnly("recommendations")
        return o.getJSONArray("recommendations").objects().mapIndexed { index, r ->
            r.keysOnly("rank", "score", "recipes", "total_nutrition")
            require(r.num("rank") == (index + 1).toDouble())
            val recipes = r.getJSONArray("recipes").objects().map {
                it.keysOnly("recipe_id", "name", "serving_weight_g")
                RecipeSummary(it.text("recipe_id"), it.text("name"), it.num("serving_weight_g"))
            }
            require(recipes.size in 1..3 && recipes.map { it.id }.distinct().size == recipes.size)
            Recommendation(index + 1, r.num("score"), recipes, nutrition(r.getJSONObject("total_nutrition")))
        }.also { require(it.size <= 3) }
    }
    fun recipe(o: JSONObject): RecipeDetail {
        o.keysOnly("recipe_id", "name", "serving_weight_g", "nutrition", "recipe_url", "ingredients", "calculation_note")
        val ingredients = (o.optJSONArray("ingredients") ?: JSONArray()).objects().map {
            it.keysOnly("ingredient_id", "name", "weight_g", "weight_basis")
            RecipeIngredient(it.text("ingredient_id"), it.text("name"), it.num("weight_g"),
                it.text("weight_basis").also { s -> require(s in listOf("prepared", "raw_input")) })
        }
        return RecipeDetail(o.text("recipe_id"), o.text("name"), o.num("serving_weight_g"),
            nutrition(o.getJSONObject("nutrition")), o.optionalText("recipe_url"), ingredients, o.optionalText("calculation_note"))
    }
    fun recommendationRequest(state: LocalUiState, maxDishes: Int = 3, limit: Int = 3, limits: Map<String, Double> = emptyMap()): JSONObject {
        require(limits.all { (key, value) -> key in NutritionValues().asMap() && value.isFinite() && value >= 0 })
        require(maxDishes in 1..3 && limit in 1..3)
        val current = JSONObject()
        val partial = JSONArray()
        state.nutrition.forEach { (key, total) ->
            // 未記録・欠損を、既知の摂取量0として補完しない。
            current.put(key, total.knownTotal ?: JSONObject.NULL)
            if (state.todayMeals.isNotEmpty() && !total.complete) partial.put(key)
        }
        val targets = JSONObject()
        state.targets.asMap().forEach { (key, value) -> targets.put(key, value ?: JSONObject.NULL) }
        return JSONObject().put("current_nutrition", current).put("target_nutrition", targets)
            .put("nutrition_limits", JSONObject(limits)).put("partial_nutrients", partial)
            .put("max_dishes", maxDishes).put("limit", limit)
    }
}
