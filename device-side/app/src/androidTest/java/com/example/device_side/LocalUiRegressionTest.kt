package com.example.device_side

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.domain.JapaneseTime
import com.example.device_side.a_android.state.LocalUiState
import com.example.device_side.a_android.ui.MealDesignTheme
import com.example.device_side.a_android.ui.sampleDraft
import com.example.device_side.a_android.ui.screens.MealHistoryScreen
import com.example.device_side.a_android.ui.screens.ProfileScreen
import java.time.LocalDate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** 実データを使わず、保存した値とUIの受け渡しを検証する。 */
@RunWith(AndroidJUnit4::class)
class LocalUiRegressionTest {
    @get:Rule val compose = createComposeRule()
    private val today = LocalDate.parse("2026-12-13")
    private val profile = ProfileEntity(age = 25, sex = "男性", heightCm = 170.25,
        weightKg = 60.25, activityLevel = 2)

    private fun stateWithMealOn(date: LocalDate): LocalUiState {
        val draft = sampleDraft("future-test", 600, "昼食", JapaneseTime.timestamp(date.toString(), "12:30"))
        val meal = draft.meal.copy(mealId = 42, dishName = "未来日の保存記録")
        return LocalUiState(snapshot = LocalSnapshot(profile,
            listOf(StoredMeal(meal, draft.ingredients, NutritionEntity(42, draft.nutrition))), null, null),
            today = today, loading = false)
    }

    @Test fun futureMealCanBeOpenedByMovingForwardInHistory() {
        var openedId: Long? = null
        compose.setContent {
            MealDesignTheme {
                MealHistoryScreen({ openedId = it }, {}, {}, {}, stateWithMealOn(today.plusDays(1)))
            }
        }
        compose.onNodeWithText("›").assertIsEnabled().performClick()
        compose.onNodeWithText("未来日の保存記録").assertIsDisplayed().performClick()
        compose.runOnIdle { assertEquals(42L, openedId) }
    }

    @Test fun distantSavedDateCanBeSelectedDirectly() {
        val future = today.plusYears(10)
        compose.setContent {
            MealDesignTheme { MealHistoryScreen({}, {}, {}, {}, stateWithMealOn(future)) }
        }
        compose.onNodeWithText("$today ⌄").performClick()
        compose.onNodeWithText(future.toString()).performClick()
        compose.onNodeWithText("未来日の保存記録").assertIsDisplayed()
    }

    @Test fun savingUnchangedProfilePreservesHeightAndWeightPrecision() {
        var saved: ProfileEntity? = null
        compose.setContent { MealDesignTheme { ProfileScreen({}, { saved = it }, initial = profile) } }
        compose.onNodeWithText("✓  プロフィールを保存").performClick()
        compose.runOnIdle {
            assertNotNull(saved)
            assertEquals(profile.heightCm, saved!!.heightCm, 0.0)
            assertEquals(profile.weightKg, saved!!.weightKg, 0.0)
        }
    }
}
