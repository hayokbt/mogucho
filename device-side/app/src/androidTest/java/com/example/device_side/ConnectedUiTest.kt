package com.example.device_side

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.network.*
import com.example.device_side.a_android.state.RemoteState
import com.example.device_side.a_android.ui.*
import com.example.device_side.a_android.ui.screens.*
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class ConnectedUiTest {
    @get:Rule val compose = createComposeRule()
    @Test fun nonFoodScreenOffersRetakeWithoutRegistration() {
        var retaken = false
        compose.setContent { MealDesignTheme {
            RejectedMealScreen(true, ApiClient.errorMessage("NOT_FOOD_IMAGE", 422), {}, { retaken = true })
        } }
        compose.onNodeWithText("料理の写真ではありません").assertIsDisplayed()
        compose.onNodeWithText("この写真は食事として登録できません。食事・経験値は記録していません。").assertIsDisplayed()
        compose.onNodeWithText("食事を記録").assertDoesNotExist()
        compose.onNodeWithText("料理を撮り直す").performClick()
        compose.runOnIdle { assertTrue(retaken) }
    }
    @Test fun unrecognizedAnalysisCannotBeSavedEvenWhenResultScreenIsShown() {
        val result = Analysis("empty", "1.1.0", "食事", 50.0, 50.0, emptyList(),
            com.example.device_side.a_android.data.local.entity.NutritionValues(), "unavailable", emptyList())
        var saved = false
        compose.setContent { MealDesignTheme { AnalyzedMealScreen(result, null, {}) { _, _, _, _ -> saved = true } } }
        compose.onNodeWithText("食事を記録").assertIsNotEnabled()
        compose.runOnIdle { assertFalse(saved) }
    }
    @Test fun selectingLanServerSavesItsNameAndManualEditClearsIt() {
        var savedName: String? = null
        var savedUrl = ""
        compose.setContent { MealDesignTheme {
            AppSettingsScreen(com.example.device_side.a_android.data.settings.SettingsState(), {},
                { url, _, name -> savedUrl = url; savedName = name },
                servers = RemoteState(data = listOf(LanServer("mogucho-team-c", "http://192.168.1.2:8000/"))))
        } }
        compose.onNodeWithText("mogucho-team-c", substring = false).performClick()
        compose.onNodeWithText("設定を保存").performClick()
        compose.runOnIdle { assertEquals("mogucho-team-c", savedName); assertEquals("http://192.168.1.2:8000/", savedUrl) }
        compose.onNodeWithText("API接続先（任意）").performTextReplacement("http://10.0.2.2:8000/")
        compose.onNodeWithText("設定を保存").performClick()
        compose.runOnIdle { assertNull(savedName); assertEquals("http://10.0.2.2:8000/", savedUrl) }
    }
    @Test fun realAnalysisCanBeSavedWithoutKeepingPhoto() {
        val result = ApiCodec.analysis(JSONObject("""{"analysis_id":"ui-analysis","model_version":"actual-test","dish_name":null,"dish_confidence":null,
            "estimated_total_weight_g":100,"unidentified_weight_g":0,"ingredients":[{"ingredient_id":"rice","name":"テストごはん","estimated_weight_g":100,"confidence":0.9}],
            "nutrition":{"energy_kcal":156},"nutrition_status":"partial","warnings":[]}"""))
        var kept: Boolean? = null
        var savedType: String? = null
        var savedName: String? = null
        compose.setContent { MealDesignTheme { AnalyzedMealScreen(result, null, {}) { name, type, _, keep -> kept = keep; savedType = type; savedName = name } } }
        compose.onNodeWithText("料理名").performTextReplacement("手作りカレー")
        androidx.test.espresso.Espresso.closeSoftKeyboard()
        compose.onNodeWithText("テストごはん").performScrollTo().assertIsDisplayed()
        compose.onNodeWithText("写真を端末内の記録に残す").performScrollTo()
        compose.onNode(isToggleable()).performClick()
        compose.onNodeWithText("食事を記録").performClick()
        compose.runOnIdle { assertEquals(false, kept); assertEquals("昼食", savedType); assertEquals("手作りカレー", savedName) }
    }
    @Test fun trendPeriodSelectionShowsMissingDaysWithoutInventedZero() {
        compose.setContent { MealDesignTheme { NutritionScreen({}) } }
        compose.onNodeWithText("7日", substring = false).performClick()
        compose.onNodeWithText("7日間の傾向").assertIsDisplayed()
        compose.onNodeWithText("記録 0/7 日。", substring = true).assertIsDisplayed()
        compose.onNodeWithText("30日", substring = false).performClick()
        compose.onNodeWithText("30日間の傾向").assertIsDisplayed()
    }
    @Test fun unavailableModelOffersRetryAndSettings() {
        var retried = false
        var settings = false
        compose.setContent { MealDesignTheme {
            RemoteContent(RemoteState<Analysis>(error = "解析モデルが準備できていません。"), { retried = true }, {}, { settings = true }) {}
        } }
        compose.onNodeWithText("再試行").performClick()
        compose.onNodeWithText("接続先・アプリ設定").performClick()
        compose.runOnIdle { assertTrue(retried); assertTrue(settings) }
    }
    @Test fun nutritionConstraintsAreSentOnFirstRefresh() {
        var sent: Map<String, Double>? = null
        compose.setContent { MealDesignTheme {
            NutritionRecommendationsScreen(RemoteState(data = emptyList()), 3, 3, { _, _ -> }, {}, {}, {}, {}, {}, {},
                { sent = it })
        } }
        compose.onNodeWithText("栄養の上限（任意）").performClick()
        compose.onNodeWithText("食塩相当量 (g)").performScrollTo().performTextInput("7.5")
        compose.onNodeWithText("現在の栄養で推薦を更新").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(7.5, sent!!["salt_equivalent_g"]!!, 0.0) }
    }
}
