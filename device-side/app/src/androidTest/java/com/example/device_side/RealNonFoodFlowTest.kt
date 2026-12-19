package com.example.device_side

import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.lifecycle.ViewModelProvider
import androidx.test.platform.app.InstrumentationRegistry
import com.example.device_side.a_android.camera.MealPhotos
import com.example.device_side.a_android.data.local.entity.ProfileEntity
import com.example.device_side.a_android.network.*
import com.example.device_side.a_android.state.*
import java.io.File
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.RuleChain
import org.junit.rules.TestRule
import org.junit.runner.Description
import org.junit.runners.model.Statement

/** 用意済み写真で非料理の拒否と、正しい料理の登録を実サーバー経由で確認する。 */
class RealNonFoodFlowTest {
    private val args get() = InstrumentationRegistry.getArguments()
    private val compose = createAndroidComposeRule<MainActivity>()
    private val enabled = TestRule { statement: Statement, _: Description -> object : Statement() {
        override fun evaluate() {
            assumeTrue("実サーバーの明示試験専用", args.getString("liveNonFoodServerName") != null)
            check(InstrumentationRegistry.getInstrumentation().targetContext.packageName.endsWith(".devicetest"))
            statement.evaluate()
        }
    } }
    @get:Rule val rules: RuleChain = RuleChain.outerRule(enabled).around(compose)

    @Test fun nonFoodCannotEarnXpAndFoodStillCan() = runBlocking<Unit> {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val serverName = requireNotNull(args.getString("liveNonFoodServerName"))
        val evidence = File(context.filesDir, "non-food-test-evidence").apply { mkdirs() }
        val result = JSONObject().put("server_name", serverName)
        lateinit var local: LocalViewModel
        lateinit var remote: RemoteViewModel
        compose.runOnUiThread {
            local = ViewModelProvider(compose.activity)[LocalViewModel::class.java]
            remote = ViewModelProvider(compose.activity)[RemoteViewModel::class.java]
        }
        fun waitFor(ready: () -> Boolean) { compose.waitUntil(30_000, ready) }
        fun click(text: String, scroll: Boolean = false) {
            val node = compose.onNodeWithText(text)
            if (scroll) node.performScrollTo()
            node.performClick()
        }
        fun dismiss() {
            waitFor { !local.busy.value && local.message.value != null }
            click("閉じる")
        }
        fun prepare(name: String) {
            val source = File(context.cacheDir, name)
            check(source.isFile)
            val photos = MealPhotos(context)
            val input = photos.captureFile()
            source.copyTo(input)
            val ready = photos.prepare(input)
            compose.runOnUiThread { remote.captured(ready.path) }
        }
        fun screenshot(name: String) {
            compose.waitForIdle()
            File(evidence, "$name.png").outputStream().use {
                compose.onRoot().captureToImage().asAndroidBitmap().compress(android.graphics.Bitmap.CompressFormat.PNG, 100, it)
            }
        }
        fun expectNonFood() {
            waitFor { remote.analysis.value.error != null || remote.analysis.value.data != null }
            assertEquals("NOT_FOOD_IMAGE", remote.analysis.value.errorCode)
            assertNull(remote.analysis.value.data)
            compose.waitForIdle()
            compose.onNodeWithText("料理の写真ではありません").assertIsDisplayed()
            compose.onNodeWithText("食事を記録").assertDoesNotExist()
        }
        try {
            waitFor { !local.state.value.loading }
            check(local.state.value.profile == null && local.state.value.meals.isEmpty())
            compose.runOnUiThread { local.saveProfile(ProfileEntity(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, activityLevel = 2)) }
            dismiss()
            val endpoint = LanEndpointResolver(LanDiscovery(context)).resolve("", serverName)
            compose.runOnUiThread { local.saveSettings(endpoint, "light", serverName) }
            dismiss()
            waitFor { local.state.value.settings.apiServiceName == serverName }

            prepare("not-food.jpg")
            click("＋  食事を撮影", true)
            click("この写真を解析")
            expectNonFood()
            assertTrue(local.state.value.meals.isEmpty())
            assertEquals(0L, local.state.value.growth.totalXp)
            screenshot("01-non-food-no-save-no-xp")
            result.put("non_food_rejected", true).put("xp_after_non_food", 0)

            click("写真の確認に戻る")
            prepare("food.jpg")
            click("この写真を解析")
            waitFor { remote.analysis.value.data != null || remote.analysis.value.error != null }
            assertNull(remote.analysis.value.error)
            assertEquals("1.1.0", remote.analysis.value.data!!.version)
            compose.waitForIdle()
            click("食事を記録")
            dismiss()
            waitFor { local.state.value.meals.size == 1 && local.state.value.growth.totalXp == 10L }
            val id = local.state.value.meals.single().meal.mealId
            screenshot("02-food-saved-with-10xp")
            result.put("food_still_registers", true).put("xp_after_food", 10)

            click("ホーム")
            prepare("not-food.jpg")
            click("＋  食事を撮影", true)
            click("この写真を解析")
            expectNonFood()
            assertEquals(id, local.state.value.meals.single().meal.mealId)
            assertEquals(10L, local.state.value.growth.totalXp)
            screenshot("03-existing-meal-and-xp-unchanged")
            result.put("existing_record_unchanged", true).put("xp_after_second_non_food", 10).put("status", "passed")
        } catch (error: Throwable) {
            result.put("status", "failed").put("error", error.toString())
            runCatching { screenshot("failure") }
            throw error
        } finally {
            File(evidence, "result.json").writeText(result.toString(2))
        }
    }
}
