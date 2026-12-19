package com.example.device_side

import android.content.Context
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.network.*
import com.example.device_side.a_android.state.LocalUiState
import java.io.File
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import okhttp3.mockwebserver.*
import org.json.JSONObject
import org.junit.*
import org.junit.Assert.*
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class ApiIntegrationTest {
    private lateinit var server: MockWebServer
    private lateinit var image: File
    private val api = ApiClient()
    private val analysisJson = """{"analysis_id":"real-test","model_version":"model-test","dish_name":"食事",
        "estimated_total_weight_g":150,"unidentified_weight_g":0,
        "ingredients":[{"ingredient_id":"rice","name":"白米","estimated_weight_g":150}],
        "nutrition":{"energy_kcal":234,"salt_equivalent_g":0},"nutrition_status":"partial","warnings":["推定値"]}"""

    @Before fun setup() {
        server = MockWebServer()
        server.start()
        image = File.createTempFile("api-test", ".jpg", ApplicationProvider.getApplicationContext<Context>().cacheDir)
        image.writeBytes(byteArrayOf(1, 2, 3))
    }
    @After fun teardown() { server.shutdown(); image.delete() }
    private fun base() = server.url("/").toString()
    private fun respond(body: String, status: Int = 200) { server.enqueue(MockResponse().setResponseCode(status).setBody(body).setHeader("Content-Type", "application/json")) }

    @Test fun multipartResponseSavesRealAnalysisWithoutDuplicatingExperience() = runBlocking {
        respond(analysisJson)
        val result = api.analyze(base(), image)
        val request = server.takeRequest(2, TimeUnit.SECONDS)!!
        assertEquals("/api/v1/meals/analyze", request.path)
        val body = request.body.readUtf8()
        assertTrue(body.contains("name=\"image\""))
        assertFalse(body.contains("profile"))
        assertFalse(body.contains("budget"))
        val context = ApplicationProvider.getApplicationContext<Context>()
        val db = Room.inMemoryDatabaseBuilder(context, MealDatabase::class.java).build()
        try {
            val repo = MealRepository(db)
            repo.saveProfile(ProfileEntity(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, activityLevel = 2))
            val draft = result.draft("昼食", JapaneseTime.timestamp("2026-12-17", "12:00"), null)
            val first = repo.saveMeal(draft)
            assertFalse(repo.saveMeal(draft).inserted)
            val stored = repo.snapshot.first()!!
            assertEquals(first.id, stored.meals.single().meal.mealId)
            assertEquals("model-test", stored.meals.single().meal.modelVersion)
            assertEquals("食事", stored.meals.single().meal.dishName)
            assertEquals(0.0, stored.meals.single().nutrition!!.values.salt_equivalent_g!!, 0.0)
            assertNull(stored.meals.single().nutrition!!.values.protein_g)
            assertEquals(10, stored.character!!.logs.sumOf { it.delta })
        } finally { db.close() }
    }
    @Test fun unavailableModelIsAnErrorWithoutSampleFallback() = runBlocking {
        respond("""{"error":{"code":"MODEL_NOT_READY","message":"internal path must not be shown"}}""", 503)
        val error = runCatching { api.analyze(base(), image) }.exceptionOrNull() as ApiException
        assertEquals("MODEL_NOT_READY", error.code)
        assertFalse(error.message.contains("internal path"))
    }
    @Test fun nonFoodResponseDoesNotSaveMealOrAwardExperience() = runBlocking {
        respond("""{"error":{"code":"NOT_FOOD_IMAGE","message":"server details"}}""", 422)
        val context = ApplicationProvider.getApplicationContext<Context>()
        val db = Room.inMemoryDatabaseBuilder(context, MealDatabase::class.java).build()
        try {
            val repo = MealRepository(db)
            repo.saveProfile(ProfileEntity(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, activityLevel = 2))
            val error = runCatching {
                val result = api.analyze(base(), image)
                repo.saveMeal(result.draft("昼食", JapaneseTime.timestamp("2026-12-19", "12:00"), null))
            }.exceptionOrNull() as ApiException
            assertEquals("NOT_FOOD_IMAGE", error.code)
            assertTrue(error.message.contains("料理・食べ物の写真ではない"))
            val stored = repo.snapshot.first()!!
            assertTrue(stored.meals.isEmpty())
            assertTrue(stored.character!!.logs.isEmpty())
        } finally { db.close() }
    }
    @Test fun oldServerResultWithNoIdentifiedIngredientsCannotBeRegistered() = runBlocking {
        val result = JSONObject(analysisJson).put("ingredients", org.json.JSONArray()).put("unidentified_weight_g", 150)
        respond(result.toString())
        val error = runCatching { api.analyze(base(), image) }.exceptionOrNull() as ApiException
        assertEquals("FOOD_NOT_RECOGNIZED", error.code)
    }
    @Test fun serverClosingKeepAliveDoesNotBreakNextRecommendation() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(200).setBody(
            """{"status":"ok","model_loaded":true,"database_ready":true,"model_version":"1.1.0"}""")
            .setSocketPolicy(SocketPolicy.DISCONNECT_AT_END))
        assertEquals("ok", api.health(base()).status)
        respond("""{"recommendations":[]}""")
        assertTrue(api.recommendations(base(), JSONObject()).isEmpty())
        assertEquals("/api/v1/health", server.takeRequest(2, TimeUnit.SECONDS)!!.path)
        assertEquals("/api/v1/recommendations", server.takeRequest(2, TimeUnit.SECONDS)!!.path)
    }
    @Test fun interruptedPhotoUploadIsNotAutomaticallyReplayed() = runBlocking {
        server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST))
        val error = runCatching { api.analyze(base(), image) }.exceptionOrNull() as ApiException
        assertEquals("NETWORK_ERROR", error.code)
        assertEquals("/api/v1/meals/analyze", server.takeRequest(2, TimeUnit.SECONDS)!!.path)
        assertEquals(1, server.requestCount)
    }
    @Test fun invalidWeightAndOldPriceFieldsAreRejected() = runBlocking {
        respond(JSONObject(analysisJson).put("estimated_total_weight_g", 150.11).toString())
        assertEquals("INVALID_RESPONSE", (runCatching { api.analyze(base(), image) }.exceptionOrNull() as ApiException).code)
        respond(JSONObject(analysisJson).put("price_yen", 0).toString())
        assertEquals("INVALID_RESPONSE", (runCatching { api.analyze(base(), image) }.exceptionOrNull() as ApiException).code)
    }
    @Test fun recommendationRequestSendsOnlyAggregatesAndOptionalConstraints() = runBlocking {
        val input = ApiCodec.recommendationRequest(LocalUiState(), 2, 1, mapOf("salt_equivalent_g" to 0.0))
        respond("""{"recommendations":[]}""")
        assertTrue(api.recommendations(base(), input).isEmpty())
        val request = server.takeRequest(2, TimeUnit.SECONDS)!!
        assertEquals("/api/v1/recommendations", request.path)
        val sent = JSONObject(request.body.readUtf8())
        assertEquals(setOf("current_nutrition", "target_nutrition", "nutrition_limits", "partial_nutrients", "max_dishes", "limit"), sent.keys().asSequence().toSet())
        assertTrue(sent.getJSONObject("current_nutrition").isNull("energy_kcal"))
        assertTrue(sent.getJSONObject("target_nutrition").isNull("energy_kcal"))
        assertEquals(0.0, sent.getJSONObject("nutrition_limits").getDouble("salt_equivalent_g"), 0.0)
    }
    @Test fun recipeMetadataAndEncodedIdArePreserved() = runBlocking {
        respond("""{"recipe_id":"rice/a","name":"ごはん","serving_weight_g":150,"nutrition":{"energy_kcal":234},
            "recipe_url":"https://example.com/recipe","ingredients":[{"ingredient_id":"rice","name":"米","weight_g":60,"weight_basis":"raw_input"}],
            "calculation_note":"仕上がりと投入量は独立"}""")
        val recipe = api.recipe(base(), "rice/a")
        assertEquals("raw_input", recipe.ingredients.single().basis)
        assertEquals(60.0, recipe.ingredients.single().weight, 0.0)
        assertEquals("/api/v1/recipes/rice%2Fa", server.takeRequest(2, TimeUnit.SECONDS)!!.path)
    }
    @Test fun healthDoesNotTreatHttpSuccessAsModelReadiness() = runBlocking {
        respond("""{"status":"degraded","model_loaded":false,"database_ready":true,"model_version":null}""")
        assertFalse(api.health(base()).modelLoaded)
    }
    @Test fun cancellationStopsWaitingForServer() = runBlocking {
        server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.NO_RESPONSE))
        val job = launch { api.analyze(base(), image) }
        withContext(Dispatchers.IO) { assertNotNull(server.takeRequest(2, TimeUnit.SECONDS)) }
        withTimeout(2000) { job.cancelAndJoin() }
        assertTrue(job.isCancelled)
    }
    @Test fun redirectDoesNotForwardPhotoToAnotherEndpoint() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(307).setHeader("Location", server.url("/other")))
        assertTrue(runCatching { api.analyze(base(), image) }.exceptionOrNull() is ApiException)
        assertEquals(1, server.requestCount)
    }
}
