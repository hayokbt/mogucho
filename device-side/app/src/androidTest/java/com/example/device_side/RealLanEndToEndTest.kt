package com.example.device_side

import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.lifecycle.ViewModelProvider
import androidx.test.espresso.Espresso
import androidx.test.platform.app.InstrumentationRegistry
import com.example.device_side.a_android.camera.MealPhotos
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.data.settings.AppSettings
import com.example.device_side.a_android.network.*
import com.example.device_side.a_android.state.*
import java.io.File
import java.net.URI
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.RuleChain
import org.junit.rules.TestRule
import org.junit.runner.Description
import org.junit.runners.model.Statement

/** 明示した実サーバー・専用アプリだけで実行する。通常の回帰テストではスキップする。 */
class RealLanEndToEndTest {
    private val args get() = InstrumentationRegistry.getArguments()
    private val compose = createAndroidComposeRule<MainActivity>()
    private val enabled = TestRule { statement: Statement, _: Description -> object : Statement() {
        override fun evaluate() {
            assumeTrue("liveServerNameを指定した実機試験専用", args.getString("liveServerName") != null)
            check(InstrumentationRegistry.getInstrumentation().targetContext.packageName.endsWith(".devicetest"))
            statement.evaluate()
        }
    } }
    @get:Rule val rules: RuleChain = RuleChain.outerRule(enabled).around(compose)

    @Test fun livePhotoAnalysisSaveEditRecommendAndDelete() = runBlocking<Unit> {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val serverName = requireNotNull(args.getString("liveServerName"))
        val evidence = File(context.filesDir, "live-test-evidence").apply { mkdirs() }
        val summary = JSONObject().put("server_name", serverName).put("camera_capture", "skipped_by_user")
        val stages = JSONArray()
        summary.put("stages", stages)
        fun checkpoint(name: String) {
            stages.put(name)
            File(evidence, "result.json").writeText(summary.toString(2))
        }
        fun screenshot(name: String) {
            compose.waitForIdle()
            File(evidence, "$name.png").outputStream().use {
                compose.onRoot().captureToImage().asAndroidBitmap().compress(android.graphics.Bitmap.CompressFormat.PNG, 100, it)
            }
        }
        fun click(text: String, scroll: Boolean = false) {
            val node = compose.onNodeWithText(text)
            if (scroll) node.performScrollTo()
            node.performClick()
        }
        lateinit var local: LocalViewModel
        lateinit var remote: RemoteViewModel
        compose.runOnUiThread {
            local = ViewModelProvider(compose.activity)[LocalViewModel::class.java]
            remote = ViewModelProvider(compose.activity)[RemoteViewModel::class.java]
        }
        fun waitFor(message: String, ready: () -> Boolean) {
            try { compose.waitUntil(30_000, ready) }
            catch (error: Throwable) { throw AssertionError("$message: ${local.message.value}; health=${remote.health.value}; analysis=${remote.analysis.value.error}; recommendations=${remote.recommendations.value.error}", error) }
        }
        fun dismissMessage() {
            waitFor("保存完了メッセージ") { !local.busy.value && local.message.value != null }
            click("閉じる")
        }
        try {
            waitFor("端末内データの読込") { !local.state.value.loading }
            check(local.state.value.profile == null && local.state.value.meals.isEmpty()) { "試験アプリを初期状態で実行してください" }
            screenshot("01-home")
            click("A")
            compose.onNodeWithText("年齢").performTextReplacement("25")
            compose.onNodeWithText("身長").performTextReplacement("170")
            compose.onNodeWithText("体重").performTextReplacement("60")
            Espresso.closeSoftKeyboard()
            click("✓  プロフィールを保存")
            dismissMessage()
            waitFor("試験用プロフィールの保存") { local.state.value.profile != null }
            checkpoint("profile_saved_through_ui")

            click("アプリ設定（テーマ・接続先）", true)
            click("LAN内のサーバーを探す", true)
            waitFor("PCのLAN広告") { remote.servers.value.data.orEmpty().any { it.name == serverName } || remote.servers.value.error != null }
            assertNull(remote.servers.value.error)
            click(serverName, true)
            click("設定を保存")
            dismissMessage()
            waitFor("接続先の保存") { local.state.value.settings.apiServiceName == serverName }
            summary.put("initial_url", local.state.value.settings.apiBaseUrl)
            click("接続を確認", true)
            waitFor("実サーバーhealth") { remote.health.value.data != null || remote.health.value.error != null }
            assertNull(remote.health.value.error)
            assertTrue(remote.health.value.data!!.modelLoaded)
            assertTrue(remote.health.value.data!!.databaseReady)
            assertEquals("ok", remote.health.value.data!!.status)
            screenshot("02-lan-health")
            checkpoint("lan_discovery_selection_and_real_health")
            click("‹")
            click("‹")

            val fixture = File(context.cacheDir, "live-meal.jpg")
            check(fixture.isFile) { "cache/live-meal.jpgへ試験用の料理写真を配置してください" }
            val photos = MealPhotos(context)
            val source = photos.captureFile()
            fixture.copyTo(source)
            val prepared = photos.prepare(source)
            compose.runOnUiThread { remote.captured(prepared.path) }
            click("＋  食事を撮影", true)
            compose.onNodeWithText("写真を確認").assertIsDisplayed()
            screenshot("03-photo-confirmation")
            val started = System.nanoTime()
            click("この写真を解析")
            waitFor("実写真のCPU推論") { remote.analysis.value.data != null || remote.analysis.value.error != null }
            assertNull(remote.analysis.value.error)
            val analysis = requireNotNull(remote.analysis.value.data)
            assertEquals("1.1.0", analysis.version)
            assertTrue(analysis.ingredients.isNotEmpty())
            assertNotNull(analysis.nutrition.energy_kcal)
            summary.put("analysis", JSONObject().put("model_version", analysis.version)
                .put("ingredient_count", analysis.ingredients.size).put("total_weight_g", analysis.weight)
                .put("nutrition_status", analysis.status).put("seconds", (System.nanoTime() - started) / 1e9))
            screenshot("04-real-analysis")
            checkpoint("prepared_photo_sent_over_lan_and_real_model_analyzed")

            val mealName = "実機通し試験（料理写真）"
            compose.onNodeWithText("料理名").performTextReplacement(mealName)
            Espresso.closeSoftKeyboard()
            click("食事を記録")
            dismissMessage()
            waitFor("RoomとXPの保存") { local.state.value.meals.size == 1 && local.state.value.growth.totalXp == 10L }
            val saved = local.state.value.meals.single()
            assertEquals(analysis.version, saved.meal.modelVersion)
            assertEquals(mealName, saved.meal.dishName)
            assertEquals(analysis.ingredients.size, saved.ingredients.size)
            assertTrue(File(saved.meal.imagePath!!).isFile)
            val repository = MealRepository(MealDatabase.get(context))
            val duplicate = withContext(Dispatchers.IO) {
                repository.saveMeal(analysis.draft("昼食", saved.meal.eatenAt, saved.meal.imagePath, mealName))
            }
            assertFalse(duplicate.inserted)
            assertEquals(saved.meal.mealId, duplicate.id)
            assertEquals(10L, local.state.value.growth.totalXp)
            screenshot("05-history")
            checkpoint("meal_photo_nutrition_history_and_10xp_saved_no_duplicate_award")

            click(mealName, true)
            click("記録を編集")
            compose.onNodeWithText("料理名").performTextReplacement("実機通し試験・編集済み")
            Espresso.closeSoftKeyboard()
            click("変更を保存")
            dismissMessage()
            waitFor("編集結果") { local.state.value.meals.single().meal.dishName == "実機通し試験・編集済み" }
            assertEquals(10L, local.state.value.growth.totalXp)
            assertEquals(saved.nutrition, local.state.value.meals.single().nutrition)
            screenshot("06-meal-detail-edited")
            checkpoint("meal_edit_preserves_nutrition_and_xp")
            click("‹")

            click("推薦")
            waitFor("実栄養マスターの推薦") { remote.recommendations.value.data != null || remote.recommendations.value.error != null }
            assertNull(remote.recommendations.value.error)
            val recommendations = requireNotNull(remote.recommendations.value.data)
            summary.put("recommendation_count", recommendations.size)
            screenshot("07-recommendations")
            if (recommendations.isNotEmpty()) {
                val selected = recommendations.first().recipes.first()
                compose.onAllNodes(hasText(selected.name, substring = true) and hasClickAction()).onFirst().performScrollTo().performClick()
                waitFor("実料理詳細") { remote.recipe.value.data != null || remote.recipe.value.error != null }
                assertNull(remote.recipe.value.error)
                assertEquals(selected.id, remote.recipe.value.data!!.id)
                assertTrue(remote.recipe.value.data!!.ingredients.isNotEmpty())
                assertNotNull(remote.recipe.value.data!!.url)
                summary.put("recipe_id", selected.id)
                screenshot("08-recipe-detail")
                checkpoint("real_recommendations_and_recipe_detail_through_ui")
                click("‹")
            } else {
                // 不明重量を含む食事では比較できる栄養がなく、空候補も正常な応答。
                assertTrue(local.state.value.nutrition.values.none { it.complete && it.knownTotal != null })
                checkpoint("partial_nutrition_correctly_shows_empty_recommendations")
                // 写真の部分値を完全値へ改変せず、別の明示的な入力で推薦・詳細APIも確認する。
                val endpoint = LanEndpointResolver(LanDiscovery(context)).resolve(local.state.value.settings.apiBaseUrl, serverName)
                val api = ApiClient()
                val input = JSONObject().put("current_nutrition", JSONObject().put("energy_kcal", 520).put("protein_g", 20))
                    .put("target_nutrition", JSONObject().put("energy_kcal", 2000).put("protein_g", 60))
                    .put("max_dishes", 3).put("limit", 3)
                val candidates = api.recommendations(endpoint, input)
                assertEquals(3, candidates.size)
                val ids = candidates.flatMap { it.recipes }.map { it.id }.distinct()
                ids.forEach { id ->
                    val detail = api.recipe(endpoint, id)
                    assertEquals(id, detail.id)
                    assertTrue(detail.ingredients.isNotEmpty())
                    assertNotNull(detail.url)
                }
                summary.put("controlled_recommendation_count", candidates.size).put("controlled_recipe_ids", JSONArray(ids))
                checkpoint("controlled_nutrition_request_returns_three_candidates_and_real_recipe_details")
            }
            click("育成")
            compose.onNodeWithText("10 / 100 XP").performScrollTo().assertIsDisplayed()
            screenshot("09-growth")
            checkpoint("growth_screen_shows_10xp")

            compose.activityRule.scenario.recreate()
            compose.waitForIdle()
            assertEquals(serverName, AppSettings(context).flow.first().apiServiceName)
            assertEquals("実機通し試験・編集済み", repository.snapshot.first()!!.meals.single().meal.dishName)
            checkpoint("activity_recreation_preserves_settings_meal_and_xp")
            click("履歴")
            click("実機通し試験・編集済み", true)
            click("この食事を削除", true)
            click("削除")
            dismissMessage()
            waitFor("削除とXP取消") { local.state.value.meals.isEmpty() && local.state.value.growth.totalXp == 0L }
            assertFalse(File(saved.meal.imagePath!!).exists())
            screenshot("10-history-after-delete")
            checkpoint("delete_removes_meal_photo_nutrition_and_xp")
            summary.put("status", "passed")
        } catch (error: Throwable) {
            summary.put("status", "failed").put("error", error.toString())
            runCatching { screenshot("failure") }
            throw error
        } finally {
            File(evidence, "result.json").writeText(summary.toString(2))
        }
    }
}

/** 同名サーバーを別ポートで再起動した後、保存済みの選択だけで再接続する。 */
class RealLanReconnectTest {
    @Test fun savedSelectionResolvesChangedPortWithoutEditingSettings() = runBlocking<Unit> {
        val args = InstrumentationRegistry.getArguments()
        val expectedPort = args.getString("expectedLanPort")?.toIntOrNull()
        assumeTrue("ポート切替の明示試験専用", expectedPort != null)
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        check(context.packageName.endsWith(".devicetest"))
        val settings = AppSettings(context).flow.first()
        assertNotNull(settings.apiServiceName)
        assertNotEquals(expectedPort, URI(settings.apiBaseUrl).port)
        val current = LanEndpointResolver(LanDiscovery(context)).resolve(settings.apiBaseUrl, settings.apiServiceName)
        assertEquals(expectedPort, URI(current).port)
        assertEquals("ok", ApiClient().health(current).status)
        File(context.filesDir, "live-test-evidence/reconnect.json").apply { parentFile!!.mkdirs() }
            .writeText(JSONObject().put("saved_url", settings.apiBaseUrl).put("resolved_url", current)
                .put("service_name", settings.apiServiceName).put("status", "passed").toString(2))
    }
}
