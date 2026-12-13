package com.example.device_side

import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.data.settings.AppSettings
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.growth.GrowthProgress
import org.junit.Assert.*
import org.junit.Test
import java.time.LocalDate

class LocalRulesTest {
    private fun meal(date: String, actual: Int, estimated: Int = 9999, energy: Double? = null, status: String = "estimated"): StoredMeal {
        val stamp = JapaneseTime.timestamp(date, "12:00")
        return StoredMeal(MealEntity(analysisId = null, dishName = null, mealType = "昼食",
            eatenAt = stamp, mealDate = date, priceYen = actual, estimatedPriceYen = estimated,
            totalWeightG = 0.0, unidentifiedWeightG = 0.0, nutritionStatus = status,
            priceStatus = "estimated", modelVersion = "test"), emptyList(), NutritionEntity(values = NutritionValues(energy_kcal = energy)))
    }
    @Test fun tokyoDateChangesBeforeUtcMidnight() {
        assertEquals("2026-12-14", JapaneseTime.date(java.time.Instant.parse("2026-12-13T15:00:00Z").toEpochMilli()).toString())
    }
    @Test fun weeklyBudgetExcludesSundayAndEstimatedPrices() {
        val records = listOf(meal("2026-12-06", 9000), meal("2026-12-07", 600), meal("2026-12-13", 400))
        val result = periodBudget(records, BudgetEntity(weekly = 1500), LocalDate.parse("2026-12-13"), false)
        assertEquals("2026-12-07", result.start.toString())
        assertEquals(1000L, result.spent)
        assertEquals(500L, result.remaining)
        assertEquals(1, result.daysLeft)
    }
    @Test fun monthlyBudgetIncludesLeapDayAndExposesOverspend() {
        val records = listOf(meal("2028-02-29", 1200), meal("2028-03-01", 5000))
        val result = periodBudget(records, BudgetEntity(monthly = 1000), LocalDate.parse("2028-02-29"), true)
        assertEquals(1200L, result.spent)
        assertEquals(-200L, result.remaining)
        assertEquals(0L, result.dailyAllowance)
    }
    @Test fun unsetBudgetDiffersFromZeroAndMostRestrictiveWins() {
        val date = LocalDate.parse("2026-12-13")
        assertNull(availableMealBudget(emptyList(), null, date))
        assertEquals(0L, availableMealBudget(emptyList(), BudgetEntity(perMeal = 0), date))
        assertEquals(100L, availableMealBudget(emptyList(), BudgetEntity(perMeal = 600, weekly = 100), date))
    }
    @Test fun unknownNutritionIsNotZeroAndPartialIsPreserved() {
        val result = nutritionSummary(listOf(meal("2026-12-13", 0, energy = 0.0), meal("2026-12-13", 0)))["energy_kcal"]!!
        assertEquals(0.0, result.knownTotal!!, 0.0)
        assertEquals(1, result.missingMeals)
        assertFalse(result.complete)
        assertNull(nutritionSummary(emptyList())["energy_kcal"]!!.knownTotal)
        assertFalse(nutritionSummary(listOf(meal("2026-12-13", 0, energy = 20.0, status = "partial")))["energy_kcal"]!!.complete)
    }
    @Test fun largeExpenseDoesNotOverflowInt() {
        assertEquals(4_000_000_000L, periodBudget(List(2) { meal("2026-12-13", 2_000_000_000) }, null, LocalDate.parse("2026-12-13"), false).spent)
    }
    @Test fun growthBoundariesAndCap() {
        assertEquals(1, GrowthProgress(99).level)
        assertEquals(2, GrowthProgress(100).level)
        assertEquals(10, GrowthProgress(100000).level)
        assertEquals(0, GrowthProgress(900).nextXp)
        assertEquals(1, GrowthProgress(-1).level)
    }
    @Test fun connectionSettingsNormalizeWithoutConnecting() {
        assertEquals("http://10.0.2.2:8000/", AppSettings.normalizeBaseUrl(" http://10.0.2.2:8000 "))
        assertEquals("", AppSettings.normalizeBaseUrl(""))
        assertTrue(runCatching { AppSettings.normalizeBaseUrl("file:///tmp") }.isFailure)
        assertTrue(runCatching { AppSettings.normalizeBaseUrl("https://user:password@example.com") }.isFailure)
    }
    @Test fun referenceRejectsUnsupportedProfilesAndUsesActivityLevel() {
        val reference = DietaryReference(listOf(DietaryReference.Row(18, 29, "男性", listOf(2250.0, 2600.0, 3000.0), 65.0)))
        val profile = ProfileEntity(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, activityLevel = 2)
        assertEquals(2600.0, reference.targets(profile).energy!!, 0.0)
        assertNull(reference.targets(profile.copy(age = 17)).energy)
        assertNull(reference.targets(profile.copy(referenceEligible = false)).energy)
    }
}
