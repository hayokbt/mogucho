package com.example.device_side

import android.content.Context
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.local.entity.*
import com.example.device_side.a_android.data.repository.*
import com.example.device_side.a_android.data.settings.AppSettings
import com.example.device_side.a_android.domain.*
import com.example.device_side.a_android.ui.sampleDraft
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import org.junit.*
import org.junit.Assert.*
import org.junit.runner.RunWith
import java.io.File

@RunWith(AndroidJUnit4::class)
class LocalStorageTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private lateinit var db: MealDatabase
    private lateinit var repo: MealRepository
    private val profile = ProfileEntity(age = 25, sex = "男性", heightCm = 170.0, weightKg = 60.0, activityLevel = 2)
    @Before fun open() {
        db = Room.inMemoryDatabaseBuilder(context, MealDatabase::class.java).build()
        repo = MealRepository(db)
    }
    @After fun close() { db.close() }
    private suspend fun snapshot() = repo.snapshot.first()!!
    private fun draft(id: String) = sampleDraft(id, "昼食", JapaneseTime.timestamp("2026-12-13", "12:30"))

    @Test fun concurrentDuplicateSaveAwardsOnceAndProfileUpsertKeepsChildren() = runBlocking {
        repo.saveProfile(profile)
        val results = coroutineScope { List(4) { async(Dispatchers.IO) { repo.saveMeal(draft("same")) } }.awaitAll() }
        assertEquals(1, results.count { it.inserted })
        repo.saveProfile(profile.copy(age = 26))
        val data = snapshot()
        assertEquals(1, data.meals.size)
        assertEquals(3, data.meals.single().ingredients.size)
        assertEquals(10, data.character!!.logs.sumOf { it.delta })
        assertEquals(26, data.profile.age)
    }
    @Test fun editingChangesDateWithoutNewXpAndDeleteCascades() = runBlocking {
        repo.saveProfile(profile)
        val id = repo.saveMeal(draft("edit")).id
        repo.editMeal(id, "編集後", "夕食", JapaneseTime.timestamp("2026-12-14", "19:00"))
        val data = snapshot()
        assertEquals("2026-12-14", data.meals.single().meal.mealDate)
        assertEquals("編集後", data.meals.single().meal.dishName)
        assertEquals(520.0, data.meals.single().nutrition!!.values.energy_kcal!!, 0.0)
        assertEquals(10, data.character!!.logs.sumOf { it.delta })
        repo.deleteMeal(id)
        assertTrue(snapshot().meals.isEmpty())
        assertTrue(snapshot().character!!.logs.isEmpty())
        db.query("SELECT COUNT(*) FROM meal_ingredients", null).use { it.moveToFirst(); assertEquals(0, it.getInt(0)) }
        db.query("SELECT COUNT(*) FROM meal_nutrition", null).use { it.moveToFirst(); assertEquals(0, it.getInt(0)) }
    }
    @Test fun failingExperienceInsertRollsBackEntireMeal() = runBlocking {
        repo.saveProfile(profile)
        db.openHelper.writableDatabase.execSQL("CREATE TRIGGER fail_xp BEFORE INSERT ON experience_logs BEGIN SELECT RAISE(ABORT, 'test rollback'); END")
        assertTrue(runCatching { repo.saveMeal(draft("rollback")) }.isFailure)
        assertTrue(snapshot().meals.isEmpty())
        assertTrue(snapshot().character!!.logs.isEmpty())
    }
    @Test fun fileDatabaseSurvivesCloseAndReopen() = runBlocking {
        val name = "persistence-${java.util.UUID.randomUUID()}.db"
        var disk = Room.databaseBuilder(context, MealDatabase::class.java, name).build()
        try {
            val repository = MealRepository(disk)
            repository.saveProfile(profile)
            repository.saveMeal(draft("persist"))
            disk.close()
            disk = Room.databaseBuilder(context, MealDatabase::class.java, name).build()
            val saved = MealRepository(disk).snapshot.first()!!
            assertEquals(25, saved.profile.age)
            assertEquals(1, saved.meals.size)
            assertEquals(10, saved.character!!.logs.sumOf { it.delta })
        } finally { disk.close(); context.deleteDatabase(name) }
    }
    @Test fun missingProfileAndInvalidDataDoNotSave() = runBlocking {
        assertTrue(runCatching { repo.saveMeal(draft("no-profile")) }.isFailure)
        repo.saveProfile(profile)
        assertTrue(runCatching { repo.saveMeal(draft("bad").let { it.copy(meal = it.meal.copy(totalWeightG = -1.0)) }) }.isFailure)
        assertTrue(snapshot().meals.isEmpty())
    }
    @Test fun datastoreSurvivesRecreationAndBundledReferenceLoads() = runBlocking {
        val file = File(context.cacheDir, "settings-${java.util.UUID.randomUUID()}.preferences_pb")
        var job = SupervisorJob()
        var store = PreferenceDataStoreFactory.create(scope = CoroutineScope(job + Dispatchers.IO), produceFile = { file })
        try {
            val settings = AppSettings(context, store)
            settings.save("http://10.0.2.2:8000", "dark")
            settings.completeOnboarding()
            job.cancelAndJoin()
            job = SupervisorJob()
            store = PreferenceDataStoreFactory.create(scope = CoroutineScope(job + Dispatchers.IO), produceFile = { file })
            val restored = AppSettings(context, store).flow.first()
            assertEquals("http://10.0.2.2:8000/", restored.apiBaseUrl)
            assertEquals("dark", restored.themeMode)
            assertTrue(restored.onboardingCompleted)
            assertEquals(2600.0, DietaryReference.load(context).targets(profile).energy!!, 0.0)
        } finally { job.cancelAndJoin(); file.delete() }
    }

    @Test fun selectedLanServiceSurvivesRestartAndManualEditClearsIt() = runBlocking {
        val file = File(context.cacheDir, "lan-settings-${java.util.UUID.randomUUID()}.preferences_pb")
        var job = SupervisorJob()
        var store = PreferenceDataStoreFactory.create(scope = CoroutineScope(job + Dispatchers.IO), produceFile = { file })
        try {
            AppSettings(context, store).save("http://192.168.1.2:8000", "dark", "mogucho-team-c")
            job.cancelAndJoin()
            job = SupervisorJob()
            store = PreferenceDataStoreFactory.create(scope = CoroutineScope(job + Dispatchers.IO), produceFile = { file })
            val settings = AppSettings(context, store)
            assertEquals("mogucho-team-c", settings.flow.first().apiServiceName)
            settings.save("http://10.0.2.2:8000", "light")
            val manual = settings.flow.first()
            assertNull(manual.apiServiceName)
            assertEquals("http://10.0.2.2:8000/", manual.apiBaseUrl)
        } finally { job.cancelAndJoin(); file.delete() }
    }
}
