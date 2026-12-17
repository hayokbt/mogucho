package com.example.device_side

import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.domain.*
import org.junit.Assert.*
import org.junit.Test
import java.time.LocalDate

class NutritionTrendsTest {
    private val today = LocalDate.parse("2026-12-18")
    private fun meal(date: LocalDate, energy: Double?, status: String = "estimated"): StoredMeal {
        val stamp = JapaneseTime.timestamp(date.toString(), "12:00")
        return StoredMeal(MealEntity(analysisId = null, dishName = "食事", mealType = "lunch", eatenAt = stamp,
            mealDate = date.toString(), totalWeightG = 0.0, unidentifiedWeightG = 0.0,
            nutritionStatus = status, modelVersion = "test"), emptyList(), NutritionEntity(values = NutritionValues(energy_kcal = energy)))
    }
    @Test fun emptyDaysAndUnknownValuesDoNotBecomeZeroAndFutureIsExcluded() {
        val result = nutritionTrends(listOf(meal(today, 0.0), meal(today.minusDays(1), null),
            meal(today.plusDays(1), 9999.0), meal(today.minusDays(7), 8888.0)), today, 7, DietaryTargets())
        assertEquals(2, result.recordedDays)
        val energy = result.nutrients.getValue("energy_kcal")
        assertEquals(0.0, energy.average!!, 0.0)
        assertEquals(1, energy.knownDays)
        assertEquals(1, energy.partialDays)
        assertEquals(7, result.days.size)
        assertNull(result.nutrients.getValue("protein_g").average)
    }
    @Test fun severalMealsOnOneDayAreSummedBeforeAveragingDays() {
        val result = nutritionTrends(listOf(meal(today, 100.0), meal(today, 200.0), meal(today.minusDays(1), 500.0)), today, 30, DietaryTargets())
        assertEquals(400.0, result.nutrients.getValue("energy_kcal").average!!, 0.0)
    }
    @Test fun partialValuesAndTooFewDaysDoNotClaimNutritionTrend() {
        val ref = NutrientReference(100.0, kind = "recommended")
        assertTrue(NutrientTrend(10.0, 5, 4, 1, null, ref).comparison().contains("比較を保留"))
        assertTrue(NutrientTrend(10.0, 1, 1, 0, null, ref).comparison().contains("3日以上"))
        assertTrue(NutrientTrend(10.0, 5, 5, 0, null, ref.copy(kind = "adequate")).comparison().contains("不足は判定しません"))
        assertTrue(NutrientTrend(101.0, 5, 5, 0, null, ref.copy(lower = null, upper = 100.0, kind = "maximum")).comparison().contains("上限以上"))
    }
    @Test fun comparisonUsesPreviousPeriodAndSuppressesIncompletePreviousDays() {
        val current = (0..2).map { meal(today.minusDays(it.toLong()), 100.0) }
        val previous = (7..9).map { meal(today.minusDays(it.toLong()), 200.0) }
        assertEquals(200.0, nutritionTrends(current + previous, today, 7, DietaryTargets()).nutrients.getValue("energy_kcal").previousAverage!!, 0.0)
        assertNull(nutritionTrends(current + previous + meal(today.minusDays(10), null), today, 7, DietaryTargets()).nutrients.getValue("energy_kcal").previousAverage)
    }
}
