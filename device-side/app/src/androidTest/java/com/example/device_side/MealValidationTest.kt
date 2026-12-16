package com.example.device_side

import android.content.Context
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.local.entity.NutritionValues
import com.example.device_side.a_android.data.local.entity.ProfileEntity
import com.example.device_side.a_android.data.repository.MealDraft
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.domain.JapaneseTime
import com.example.device_side.a_android.ui.sampleDraft
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Before
import org.junit.Test
import org.junit.Assert.*
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class MealValidationTest {
    private lateinit var db: MealDatabase
    private lateinit var repository: MealRepository

    @Before fun setUp() = runBlocking {
        val context = ApplicationProvider.getApplicationContext<Context>()
        db = Room.inMemoryDatabaseBuilder(context, MealDatabase::class.java).build()
        repository = MealRepository(db)
        repository.saveProfile(ProfileEntity(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, activityLevel = 2))
    }
    @After fun tearDown() { db.close() }

    private fun draft(id: String = "validation") =
        sampleDraft(id, "昼食", JapaneseTime.timestamp("2026-12-15", "12:00"))

    private suspend fun assertRejected(vararg invalid: MealDraft) {
        invalid.forEach { value ->
            assertTrue("Invalid analysis must be rejected before saving", runCatching { repository.saveMeal(value) }.exceptionOrNull() is IllegalArgumentException)
        }
        val snapshot = repository.snapshot.first()!!
        assertTrue(snapshot.meals.isEmpty())
        assertTrue(snapshot.character!!.logs.isEmpty())
    }

    @Test fun weightDifferenceOverPointOneDoesNotCreateMealOrExperience() = runBlocking {
        val sample = draft()
        assertRejected(
            sample.copy(meal = sample.meal.copy(totalWeightG = 360.11)),
            sample.copy(meal = sample.meal.copy(totalWeightG = 360.19)),
            sample.copy(meal = sample.meal.copy(totalWeightG = 359.89)),
        )
        repository.saveMeal(sample.copy(meal = sample.meal.copy(totalWeightG = 360.1)))
        assertEquals(1, repository.snapshot.first()!!.meals.size)
        assertEquals(10, repository.snapshot.first()!!.character!!.logs.sumOf { it.delta })
    }

    @Test fun dishNameAndConfidenceMustBeSpecifiedTogetherForNewAnalysis() = runBlocking {
        val sample = draft()
        assertRejected(
            sample.copy(meal = sample.meal.copy(dishName = "料理名")),
            sample.copy(meal = sample.meal.copy(dishConfidence = 0.8)),
            sample.copy(meal = sample.meal.copy(dishName = "", dishConfidence = 0.8)),
            sample.copy(meal = sample.meal.copy(dishName = "料理名", dishConfidence = Double.NaN)),
        )
        repository.saveMeal(sample.copy(meal = sample.meal.copy(dishName = "料理名", dishConfidence = 0.0)))
        assertEquals(0.0, repository.snapshot.first()!!.meals.single().meal.dishConfidence!!, 0.0)
    }

    @Test fun unavailableCannotContainKnownValuesAndUnknownCannotBeEstimated() = runBlocking {
        val sample = draft()
        assertRejected(
            sample.copy(meal = sample.meal.copy(nutritionStatus = "unavailable")),
            sample.copy(meal = sample.meal.copy(nutritionStatus = "estimated")),
            sample.copy(nutrition = NutritionValues()),
        )
        repository.saveMeal(sample.copy(meal = sample.meal.copy(nutritionStatus = "unavailable"), nutrition = NutritionValues()))
        assertTrue(repository.snapshot.first()!!.meals.single().nutrition!!.values.asMap().values.all { it == null })
    }

    @Test fun allKnownZeroValuesArePreservedAndUnidentifiedWeightNeedsPartial() = runBlocking {
        val zero = NutritionValues(
            energy_kcal = 0.0, protein_g = 0.0, fat_g = 0.0, carbohydrate_g = 0.0,
            fiber_g = 0.0, salt_equivalent_g = 0.0, calcium_mg = 0.0, iron_mg = 0.0,
            potassium_mg = 0.0, magnesium_mg = 0.0, zinc_mg = 0.0, vitamin_a_ug = 0.0,
            vitamin_b1_mg = 0.0, vitamin_b2_mg = 0.0, vitamin_b6_mg = 0.0,
            vitamin_b12_ug = 0.0, vitamin_c_mg = 0.0, vitamin_d_ug = 0.0, vitamin_e_mg = 0.0,
        )
        val sample = draft()
        val estimated = sample.copy(meal = sample.meal.copy(nutritionStatus = "estimated"), nutrition = zero)
        assertRejected(estimated.copy(meal = estimated.meal.copy(totalWeightG = 370.0, unidentifiedWeightG = 10.0)))
        repository.saveMeal(estimated)
        assertTrue(repository.snapshot.first()!!.meals.single().nutrition!!.values.asMap().values.all { it == 0.0 })
    }
}
