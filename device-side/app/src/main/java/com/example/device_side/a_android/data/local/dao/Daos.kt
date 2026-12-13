package com.example.device_side.a_android.data.local.dao

import androidx.room.*
import com.example.device_side.a_android.data.local.entity.*
import kotlinx.coroutines.flow.Flow

@Dao
interface LocalDao {
    @Transaction @Query("SELECT * FROM user_profiles WHERE user_id = 1")
    fun observe(): Flow<LocalSnapshot?>
    @Query("SELECT * FROM user_profiles WHERE user_id = 1") suspend fun profile(): ProfileEntity?
    @Upsert suspend fun saveProfile(profile: ProfileEntity)
    @Upsert suspend fun saveBudget(budget: BudgetEntity)
    @Query("SELECT * FROM characters WHERE user_id = 1") suspend fun character(): CharacterEntity?
    @Insert suspend fun insertCharacter(character: CharacterEntity): Long
    @Query("SELECT * FROM meals WHERE analysis_id = :analysisId LIMIT 1") suspend fun byAnalysisId(analysisId: String): MealEntity?
    @Query("SELECT * FROM meals WHERE meal_id = :id") suspend fun meal(id: Long): MealEntity?
    @Insert suspend fun insertMeal(meal: MealEntity): Long
    @Update suspend fun updateMeal(meal: MealEntity)
    @Insert suspend fun insertIngredients(ingredients: List<IngredientEntity>)
    @Insert suspend fun insertNutrition(nutrition: NutritionEntity)
    @Insert suspend fun insertExperience(log: ExperienceEntity)
    @Query("DELETE FROM experience_logs WHERE meal_id = :id") suspend fun deleteMealExperience(id: Long)
    @Query("DELETE FROM meals WHERE meal_id = :id") suspend fun deleteMeal(id: Long)
}
