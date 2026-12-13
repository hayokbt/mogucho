package com.example.device_side.a_android.data.local.entity

import androidx.room.*

@Entity(tableName = "user_profiles")
data class ProfileEntity(
    @PrimaryKey @ColumnInfo(name = "user_id") val userId: Long = 1,
    val age: Int, val sex: String,
    @ColumnInfo(name = "height_cm") val heightCm: Double,
    @ColumnInfo(name = "weight_kg") val weightKg: Double,
    @ColumnInfo(name = "activity_level") val activityLevel: Int,
    @ColumnInfo(name = "reference_eligible") val referenceEligible: Boolean = true,
    @ColumnInfo(name = "created_at") val createdAt: Long = System.currentTimeMillis(),
    @ColumnInfo(name = "updated_at") val updatedAt: Long = System.currentTimeMillis(),
)

@Entity(tableName = "meals",
    foreignKeys = [ForeignKey(entity = ProfileEntity::class, parentColumns = ["user_id"], childColumns = ["user_id"], onDelete = ForeignKey.CASCADE)],
    indices = [Index("analysis_id", unique = true), Index(value = ["user_id", "meal_date"]), Index(value = ["user_id", "eaten_at"])])
data class MealEntity(
    @PrimaryKey(autoGenerate = true) @ColumnInfo(name = "meal_id") val mealId: Long = 0,
    @ColumnInfo(name = "user_id") val userId: Long = 1,
    @ColumnInfo(name = "analysis_id") val analysisId: String?,
    @ColumnInfo(name = "dish_name") val dishName: String?,
    @ColumnInfo(name = "dish_confidence") val dishConfidence: Double? = null,
    @ColumnInfo(name = "meal_type") val mealType: String,
    @ColumnInfo(name = "eaten_at") val eatenAt: Long,
    @ColumnInfo(name = "meal_date") val mealDate: String,
    @ColumnInfo(name = "price_yen") val priceYen: Int,
    @ColumnInfo(name = "estimated_price_yen") val estimatedPriceYen: Int?,
    @ColumnInfo(name = "estimated_total_weight_g") val totalWeightG: Double,
    @ColumnInfo(name = "unidentified_weight_g") val unidentifiedWeightG: Double,
    @ColumnInfo(name = "nutrition_status") val nutritionStatus: String,
    @ColumnInfo(name = "price_status") val priceStatus: String,
    @ColumnInfo(name = "model_version") val modelVersion: String,
    @ColumnInfo(name = "warnings_json") val warningsJson: String = "[]",
    @ColumnInfo(name = "image_path") val imagePath: String? = null,
    @ColumnInfo(name = "created_at") val createdAt: Long = System.currentTimeMillis(),
    @ColumnInfo(name = "updated_at") val updatedAt: Long = System.currentTimeMillis(),
)

@Entity(tableName = "meal_ingredients", primaryKeys = ["meal_id", "ingredient_id"],
    foreignKeys = [ForeignKey(entity = MealEntity::class, parentColumns = ["meal_id"], childColumns = ["meal_id"], onDelete = ForeignKey.CASCADE)])
data class IngredientEntity(
    @ColumnInfo(name = "meal_id") val mealId: Long = 0,
    @ColumnInfo(name = "ingredient_id") val ingredientId: String,
    val name: String,
    @ColumnInfo(name = "estimated_weight_g") val weightG: Double,
    val confidence: Double,
    @ColumnInfo(name = "estimated_price_yen") val estimatedPriceYen: Int?,
)

/** APIと同名・同単位。未測定はnull、既知のゼロは0。 */
data class NutritionValues(
    val energy_kcal: Double? = null, val protein_g: Double? = null,
    val fat_g: Double? = null, val carbohydrate_g: Double? = null,
    val fiber_g: Double? = null, val salt_equivalent_g: Double? = null,
    val calcium_mg: Double? = null, val iron_mg: Double? = null,
    val potassium_mg: Double? = null, val magnesium_mg: Double? = null,
    val zinc_mg: Double? = null, val vitamin_a_ug: Double? = null,
    val vitamin_b1_mg: Double? = null, val vitamin_b2_mg: Double? = null,
    val vitamin_b6_mg: Double? = null, val vitamin_b12_ug: Double? = null,
    val vitamin_c_mg: Double? = null, val vitamin_d_ug: Double? = null,
    val vitamin_e_mg: Double? = null,
) {
    fun asMap(): Map<String, Double?> = mapOf(
        "energy_kcal" to energy_kcal, "protein_g" to protein_g, "fat_g" to fat_g,
        "carbohydrate_g" to carbohydrate_g, "fiber_g" to fiber_g,
        "salt_equivalent_g" to salt_equivalent_g, "calcium_mg" to calcium_mg,
        "iron_mg" to iron_mg, "potassium_mg" to potassium_mg, "magnesium_mg" to magnesium_mg,
        "zinc_mg" to zinc_mg, "vitamin_a_ug" to vitamin_a_ug, "vitamin_b1_mg" to vitamin_b1_mg,
        "vitamin_b2_mg" to vitamin_b2_mg, "vitamin_b6_mg" to vitamin_b6_mg,
        "vitamin_b12_ug" to vitamin_b12_ug, "vitamin_c_mg" to vitamin_c_mg,
        "vitamin_d_ug" to vitamin_d_ug, "vitamin_e_mg" to vitamin_e_mg,
    )
}

@Entity(tableName = "meal_nutrition",
    foreignKeys = [ForeignKey(entity = MealEntity::class, parentColumns = ["meal_id"], childColumns = ["meal_id"], onDelete = ForeignKey.CASCADE)])
data class NutritionEntity(@PrimaryKey @ColumnInfo(name = "meal_id") val mealId: Long = 0, @Embedded val values: NutritionValues)

@Entity(tableName = "budget_settings",
    foreignKeys = [ForeignKey(entity = ProfileEntity::class, parentColumns = ["user_id"], childColumns = ["user_id"], onDelete = ForeignKey.CASCADE)])
data class BudgetEntity(
    @PrimaryKey @ColumnInfo(name = "user_id") val userId: Long = 1,
    @ColumnInfo(name = "per_meal_budget_yen") val perMeal: Int? = null,
    @ColumnInfo(name = "weekly_budget_yen") val weekly: Int? = null,
    @ColumnInfo(name = "monthly_budget_yen") val monthly: Int? = null,
    @ColumnInfo(name = "updated_at") val updatedAt: Long = System.currentTimeMillis(),
)

@Entity(tableName = "characters",
    foreignKeys = [ForeignKey(entity = ProfileEntity::class, parentColumns = ["user_id"], childColumns = ["user_id"], onDelete = ForeignKey.CASCADE)],
    indices = [Index("user_id", unique = true)])
data class CharacterEntity(
    @PrimaryKey(autoGenerate = true) @ColumnInfo(name = "character_id") val characterId: Long = 0,
    @ColumnInfo(name = "user_id") val userId: Long = 1,
    @ColumnInfo(name = "character_type") val characterType: String = "egg", val name: String? = null,
    @ColumnInfo(name = "created_at") val createdAt: Long = System.currentTimeMillis(),
    @ColumnInfo(name = "updated_at") val updatedAt: Long = System.currentTimeMillis(),
)

@Entity(tableName = "experience_logs", foreignKeys = [
    ForeignKey(entity = CharacterEntity::class, parentColumns = ["character_id"], childColumns = ["character_id"], onDelete = ForeignKey.CASCADE),
    ForeignKey(entity = MealEntity::class, parentColumns = ["meal_id"], childColumns = ["meal_id"], onDelete = ForeignKey.SET_NULL)],
    indices = [Index("event_key", unique = true), Index("character_id"), Index("meal_id")])
data class ExperienceEntity(
    @PrimaryKey(autoGenerate = true) @ColumnInfo(name = "log_id") val logId: Long = 0,
    @ColumnInfo(name = "character_id") val characterId: Long,
    @ColumnInfo(name = "meal_id") val mealId: Long?,
    @ColumnInfo(name = "event_key") val eventKey: String,
    @ColumnInfo(name = "event_type") val eventType: String = "meal_recorded",
    @ColumnInfo(name = "experience_delta") val delta: Int = 10,
    @ColumnInfo(name = "earned_at") val earnedAt: Long = System.currentTimeMillis(),
)

data class StoredMeal(
    @Embedded val meal: MealEntity,
    @Relation(parentColumn = "meal_id", entityColumn = "meal_id") val ingredients: List<IngredientEntity>,
    @Relation(parentColumn = "meal_id", entityColumn = "meal_id") val nutrition: NutritionEntity?,
)
data class StoredCharacter(
    @Embedded val character: CharacterEntity,
    @Relation(parentColumn = "character_id", entityColumn = "character_id") val logs: List<ExperienceEntity>,
)
data class LocalSnapshot(
    @Embedded val profile: ProfileEntity,
    @Relation(parentColumn = "user_id", entityColumn = "user_id", entity = MealEntity::class) val meals: List<StoredMeal>,
    @Relation(parentColumn = "user_id", entityColumn = "user_id") val budget: BudgetEntity?,
    @Relation(parentColumn = "user_id", entityColumn = "user_id", entity = CharacterEntity::class) val character: StoredCharacter?,
)
