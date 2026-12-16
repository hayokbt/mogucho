package com.example.device_side.a_android.data.repository

import androidx.room.withTransaction
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.domain.*

data class MealDraft(val meal: MealEntity, val ingredients: List<IngredientEntity>, val nutrition: NutritionValues)
data class SaveMealResult(val id: Long, val inserted: Boolean)

/** 書込みと履歴・経験値の整合性をここで一元管理する。 */
class MealRepository(private val db: MealDatabase) {
    private val dao = db.localDao()
    val snapshot = dao.observe()

    suspend fun saveProfile(profile: ProfileEntity) = db.withTransaction {
        require(profile.userId == 1L && profile.age in 1..120 && profile.sex in listOf("男性", "女性"))
        require(profile.heightCm.isFinite() && profile.heightCm > 0 && profile.weightKg.isFinite() && profile.weightKg > 0)
        require(profile.activityLevel in 1..3)
        val existing = dao.profile()
        dao.saveProfile(profile.copy(createdAt = existing?.createdAt ?: profile.createdAt, updatedAt = System.currentTimeMillis()))
        if (dao.character() == null) dao.insertCharacter(CharacterEntity())
    }

    suspend fun saveMeal(draft: MealDraft): SaveMealResult = db.withTransaction {
        check(dao.profile() != null) { "先にプロフィールを登録してください。" }
        validate(draft)
        draft.meal.analysisId?.let { key ->
            dao.byAnalysisId(key)?.let { return@withTransaction SaveMealResult(it.mealId, false) }
        }
        val id = dao.insertMeal(draft.meal.copy(mealId = 0))
        dao.insertIngredients(draft.ingredients.map { it.copy(mealId = id) })
        dao.insertNutrition(NutritionEntity(id, draft.nutrition))
        val character = checkNotNull(dao.character())
        dao.insertExperience(ExperienceEntity(characterId = character.characterId, mealId = id,
            eventKey = ExperienceEvents.mealKey(id), delta = ExperienceEvents.MEAL_XP))
        SaveMealResult(id, true)
    }

    suspend fun editMeal(id: Long, name: String?, type: String, eatenAt: Long) = db.withTransaction {
        val meal = checkNotNull(dao.meal(id)) { "記録が見つかりません。" }
        require(type in mealTypes)
        val storedType = mealTypeCode(type)
        dao.updateMeal(meal.copy(dishName = name?.trim()?.takeIf { it.isNotEmpty() }, mealType = storedType,
            eatenAt = eatenAt, mealDate = JapaneseTime.date(eatenAt).toString(),
            updatedAt = System.currentTimeMillis()))
        // 編集では解析値や経験値を再生成しない。
    }

    suspend fun deleteMeal(id: Long) = db.withTransaction {
        dao.deleteMealExperience(id)
        dao.deleteMeal(id) // 材料・栄養はFKのCASCADEで削除。
    }

    private fun validate(draft: MealDraft) {
        val m = draft.meal
        require(m.userId == 1L)
        require(m.mealType in listOf("breakfast", "lunch", "dinner", "snack") && m.mealDate == JapaneseTime.date(m.eatenAt).toString())
        require(m.nutritionStatus in statuses)
        require(listOf(m.totalWeightG, m.unidentifiedWeightG).all { it.isFinite() && it >= 0 })
        // 新しい解析結果は料理名とスコアが両方指定、または両方null。
        // 記録後の利用者による料理名編集とは区別する。
        require((m.dishName == null) == (m.dishConfidence == null))
        require(m.dishName == null || m.dishName.isNotBlank())
        require(m.dishConfidence == null || (m.dishConfidence.isFinite() && m.dishConfidence in 0.0..1.0))
        require(draft.ingredients.map { it.ingredientId }.distinct().size == draft.ingredients.size)
        require(draft.ingredients.all { it.ingredientId.isNotBlank() && it.name.isNotBlank() &&
            it.weightG.isFinite() && it.weightG >= 0 && it.confidence.isFinite() && it.confidence in 0.0..1.0 })
        // 0.1gを許容。十進小数をDoubleで表す誤差だけを吸収する。
        require(kotlin.math.abs(m.totalWeightG - m.unidentifiedWeightG - draft.ingredients.sumOf { it.weightG }) <= .1 + 1e-8)
        val nutrients = draft.nutrition.asMap().values
        require(nutrients.filterNotNull().all { it.isFinite() && it >= 0 })
        when (m.nutritionStatus) {
            "unavailable" -> require(nutrients.all { it == null })
            "estimated" -> require(nutrients.all { it != null } && m.unidentifiedWeightG == 0.0)
            "partial" -> require(nutrients.any { it != null })
        }
    }

    companion object {
        val mealTypes = listOf("朝食", "昼食", "夕食", "間食")
        fun mealTypeCode(label: String): String = listOf("breakfast", "lunch", "dinner", "snack")[mealTypes.indexOf(label).also { require(it >= 0) }]
        private val statuses = listOf("estimated", "partial", "unavailable")
    }
}
