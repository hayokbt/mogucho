package com.example.device_side

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.data.local.entity.NutritionEntity
import com.example.device_side.a_android.data.local.entity.StoredMeal
import com.example.device_side.a_android.domain.JapaneseTime
import com.example.device_side.a_android.ui.*
import com.example.device_side.a_android.ui.screens.*
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PriceFreeUiTest {
    @get:Rule val compose = createComposeRule()

    private fun assertNoAmounts() {
        listOf("実費", "価格", "材料費", "予算", "食費", "¥").forEach { text ->
            compose.onAllNodes(hasText(text, substring = true)).assertCountEquals(0)
        }
    }

    @Test fun analysisCanBeSavedWithOnlyMealTypeAndDateTime() {
        var saved: Pair<String, Long>? = null
        compose.setContent { MealDesignTheme { AnalysisResultScreen({}, { type, timestamp -> saved = type to timestamp }) } }
        assertNoAmounts()
        compose.onNodeWithText("✓  サンプル食事を記録").assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals("昼食", saved!!.first); assertTrue(saved!!.second > 0L) }
    }

    @Test fun editingDoesNotRequireAnAmountOrMaterialInput() {
        val draft = sampleDraft("edit-ui", "昼食", JapaneseTime.timestamp("2026-12-13", "12:30"))
        val meal = StoredMeal(draft.meal.copy(mealId = 42), draft.ingredients, NutritionEntity(42, draft.nutrition))
        var savedType: String? = null
        compose.setContent { MealDesignTheme { MealEditScreen(meal, {}, { _, type, _ -> savedType = type }) } }
        assertNoAmounts()
        compose.onNodeWithText("変更を保存").assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals("昼食", savedType) }
    }

    @Test fun homeHasFourTabsAndSixteenDestinations() {
        var page: MealPage? = null
        compose.setContent { MealDesignTheme { HomeScreen({}, {}, {}, { page = it }, {}) } }
        assertNoAmounts()
        compose.runOnIdle { assertEquals(16, MealPage.entries.size) }
        listOf("ホーム", "履歴", "推薦", "育成").forEach { compose.onNodeWithText(it).assertIsDisplayed() }
        compose.onNodeWithText("推薦").performClick()
        compose.runOnIdle { assertEquals(MealPage.Recommendations, page) }
    }

    @Test fun recommendationKeepsNutritionAndLinksToNutritionReview() {
        var reviewing = false
        var selected: String? = null
        compose.setContent { MealDesignTheme { RecommendationScreen({ selected = it }, { reviewing = true }, {}, {}) } }
        assertNoAmounts()
        compose.onNodeWithText("鶏むね肉のソテー").performScrollTo().performClick()
        compose.runOnIdle { assertEquals("chicken", selected) }
        compose.onNodeWithText("今日の栄養を確認する").performScrollTo().performClick()
        compose.runOnIdle { assertTrue(reviewing) }
    }
}
