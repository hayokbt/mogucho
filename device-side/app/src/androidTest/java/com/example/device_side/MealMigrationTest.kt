package com.example.device_side

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.example.device_side.a_android.data.local.MIGRATION_1_2
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.local.entity.NutritionValues
import com.example.device_side.a_android.data.local.entity.ProfileEntity
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.domain.JapaneseTime
import com.example.device_side.a_android.ui.sampleDraft
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

/** 旧スキーマから実際にRoomを開き、端末内の記録を引き継げることを検証する。 */
@RunWith(AndroidJUnit4::class)
class MealMigrationTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val profile = ProfileEntity(age = 25, sex = "男性", heightCm = 170.25, weightKg = 60.25, activityLevel = 2)

    private fun createLegacy(name: String, populated: Boolean = true, collision: Boolean = false) {
        val path = context.getDatabasePath(name)
        path.parentFile!!.mkdirs()
        val asset = "com.example.device_side.a_android.data.local.MealDatabase/1.json"
        val text = InstrumentationRegistry.getInstrumentation().context.assets.open(asset).bufferedReader().use { it.readText() }
        val schema = JSONObject(text).getJSONObject("database")
        SQLiteDatabase.openOrCreateDatabase(path, null).use { db ->
            db.setForeignKeyConstraintsEnabled(true)
            val entities = schema.getJSONArray("entities")
            for (index in 0 until entities.length()) {
                val entity = entities.getJSONObject(index)
                val table = entity.getString("tableName")
                db.execSQL(entity.getString("createSql").replace("\${TABLE_NAME}", table))
                val indices = entity.optJSONArray("indices") ?: org.json.JSONArray()
                for (i in 0 until indices.length()) db.execSQL(indices.getJSONObject(i).getString("createSql").replace("\${TABLE_NAME}", table))
            }
            val setup = schema.getJSONArray("setupQueries")
            for (index in 0 until setup.length()) db.execSQL(setup.getString(index))
            db.version = 1
            if (populated) {
                db.execSQL("INSERT INTO user_profiles VALUES(1,25,'男性',170.25,60.25,2,1,111,222)")
                db.execSQL("INSERT INTO characters VALUES(7,1,'egg','相棒',111,222)")
                db.execSQL("INSERT INTO budget_settings VALUES(1,600,6500,30000,222)")
                val warnings = "[\"PRICE_MISSING:旧価格\",\"NUTRIENT_MISSING:protein_g\",\"UNIDENTIFIED_WEIGHT:その他10g\",\"PRICE_STALE:旧価格\"]"
                val timestamp = JapaneseTime.timestamp("2026-12-13", "12:30")
                db.execSQL("""INSERT INTO meals VALUES(42,1,'legacy-analysis','移行前の食事',0.75,'lunch',?,'2026-12-13',600,280,100.0,10.0,'partial','partial','legacy-test',?,'local/test/meal.jpg',111,222)""", arrayOf<Any>(timestamp, warnings))
                db.execSQL("""INSERT INTO meals VALUES(43,1,NULL,NULL,NULL,'snack',?,'2026-12-13',0,NULL,0.0,0.0,'unavailable','unavailable','legacy-test','不正JSONも破棄しない',NULL,333,444)""", arrayOf(timestamp))
                db.execSQL("INSERT INTO meal_ingredients VALUES(42,'white_rice','白米ごはん',90.0,0.85,280)")
                val fields = NutritionValues().asMap().keys.toList()
                val values: Array<Any?> = arrayOf<Any?>(42L, *fields.mapIndexed { index, key ->
                    when (key) { "energy_kcal" -> 0.0; "protein_g" -> null; else -> index.toDouble() }
                }.toTypedArray())
                db.execSQL("INSERT INTO meal_nutrition(meal_id,${fields.joinToString()}) VALUES(${values.joinToString { "?" }})", values)
                db.execSQL("INSERT INTO meal_nutrition(meal_id) VALUES(43)")
                db.execSQL("INSERT INTO experience_logs VALUES(10,7,42,'meal:42','meal_recorded',10,111)")
                db.execSQL("INSERT INTO experience_logs VALUES(11,7,NULL,'independent-event','manual',5,222)")
                // 既に削除された大きいIDを、移行後に再利用しないことも確認する。
                db.execSQL("UPDATE sqlite_sequence SET seq=900 WHERE name='meals'")
                db.execSQL("UPDATE sqlite_sequence SET seq=800 WHERE name='experience_logs'")
            }
            if (collision) db.execSQL("CREATE TABLE meals_new(block INTEGER)")
        }
    }

    private fun open(name: String): MealDatabase =
        Room.databaseBuilder(context, MealDatabase::class.java, name).addMigrations(MIGRATION_1_2).build()

    @Test fun migrationKeepsMealsNutrientsExperienceIdsAndConstraints() = runBlocking {
        val name = "migration-${UUID.randomUUID()}.db"
        createLegacy(name)
        var db = open(name)
        try {
            var repository = MealRepository(db)
            val saved = repository.snapshot.first()!! // Roomの移行と全テーブルのスキーマ検証も通す。
            assertEquals(170.25, saved.profile.heightCm, 0.0)
            assertEquals(111L, saved.profile.createdAt)
            assertEquals(2, saved.meals.size)
            val meal = saved.meals.first { it.meal.mealId == 42L }
            assertEquals("legacy-analysis", meal.meal.analysisId)
            assertEquals("移行前の食事", meal.meal.dishName)
            assertEquals(0.75, meal.meal.dishConfidence!!, 0.0)
            assertEquals("local/test/meal.jpg", meal.meal.imagePath)
            assertEquals(111L, meal.meal.createdAt)
            assertEquals(222L, meal.meal.updatedAt)
            assertEquals("partial", meal.meal.nutritionStatus)
            assertEquals(10.0, meal.meal.unidentifiedWeightG, 0.0)
            assertEquals(90.0, meal.ingredients.single().weightG, 0.0)
            assertEquals(0.85, meal.ingredients.single().confidence, 0.0)
            meal.nutrition!!.values.asMap().entries.forEachIndexed { index, (key, value) ->
                when (key) { "energy_kcal" -> assertEquals(0.0, value!!, 0.0); "protein_g" -> assertNull(value)
                    else -> assertEquals(index.toDouble(), value!!, 0.0) }
            }
            assertTrue(saved.meals.first { it.meal.mealId == 43L }.nutrition!!.values.asMap().values.all { it == null })
            assertEquals("不正JSONも破棄しない", saved.meals.first { it.meal.mealId == 43L }.meal.warningsJson)
            assertEquals("[\"NUTRIENT_MISSING:protein_g\",\"UNIDENTIFIED_WEIGHT:その他10g\"]", meal.meal.warningsJson)
            assertEquals(7L, saved.character!!.character.characterId)
            assertEquals(15, saved.character!!.logs.sumOf { it.delta })
            assertEquals(42L, saved.character!!.logs.first { it.logId == 10L }.mealId)
            assertNull(saved.character!!.logs.first { it.logId == 11L }.mealId)
            db.query("PRAGMA table_info(meals)", null).use { cursor ->
                val fields = buildList { while (cursor.moveToNext()) add(cursor.getString(1)) }
                assertFalse(fields.any { it.contains("price") })
            }
            db.query("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='budget_settings'", null).use { it.moveToFirst(); assertEquals(0, it.getInt(0)) }
            db.query("PRAGMA foreign_key_check", null).use { assertFalse(it.moveToFirst()) }
            val duplicate = repository.saveMeal(sampleDraft("legacy-analysis", "昼食", meal.meal.eatenAt))
            assertEquals(42L, duplicate.id)
            assertFalse(duplicate.inserted)
            val inserted = repository.saveMeal(sampleDraft("new-after-migration", "昼食", meal.meal.eatenAt))
            assertTrue(inserted.id > 900L)
            assertTrue(repository.snapshot.first()!!.character!!.logs.any { it.logId > 800L })
            repository.editMeal(42L, "移行後に編集", "夕食", meal.meal.eatenAt)
            assertEquals(25, repository.snapshot.first()!!.character!!.logs.sumOf { it.delta })
            db.close()
            db = open(name)
            repository = MealRepository(db)
            assertEquals("移行後に編集", repository.snapshot.first()!!.meals.first { it.meal.mealId == 42L }.meal.dishName)
            repository.deleteMeal(42L)
            val after = repository.snapshot.first()!!
            assertEquals(15, after.character!!.logs.sumOf { it.delta })
            assertFalse(after.meals.any { it.meal.mealId == 42L })
            db.query("SELECT count(*) FROM meal_nutrition WHERE meal_id=42", null).use { it.moveToFirst(); assertEquals(0, it.getInt(0)) }
        } finally { db.close(); context.deleteDatabase(name) }
    }

    @Test fun emptyLegacyDatabaseMigratesAndCanSaveWithoutAnAmount() = runBlocking {
        val name = "migration-empty-${UUID.randomUUID()}.db"
        createLegacy(name, populated = false)
        val db = open(name)
        try {
            val repository = MealRepository(db)
            assertNull(repository.snapshot.first())
            repository.saveProfile(profile)
            repository.saveMeal(sampleDraft("new", "昼食", JapaneseTime.timestamp("2026-12-13", "12:00")))
            assertEquals(10, repository.snapshot.first()!!.character!!.logs.sumOf { it.delta })
        } finally { db.close(); context.deleteDatabase(name) }
    }

    @Test fun failedMigrationRollsBackDroppedChildrenAndKeepsVersionOne() {
        val name = "migration-rollback-${UUID.randomUUID()}.db"
        createLegacy(name, collision = true)
        val db = open(name)
        try {
            assertTrue(runCatching { db.openHelper.writableDatabase }.isFailure)
            db.close()
            SQLiteDatabase.openDatabase(context.getDatabasePath(name).path, null, SQLiteDatabase.OPEN_READONLY).use { old ->
                assertEquals(1, old.version)
                old.rawQuery("SELECT meal_id FROM experience_logs WHERE log_id=10", null).use { it.moveToFirst(); assertEquals(42L, it.getLong(0)) }
                old.rawQuery("SELECT price_yen FROM meals WHERE meal_id=42", null).use { it.moveToFirst(); assertEquals(600, it.getInt(0)) }
                old.rawQuery("SELECT count(*) FROM meal_ingredients", null).use { it.moveToFirst(); assertEquals(1, it.getInt(0)) }
                old.rawQuery("PRAGMA foreign_key_check", null).use { assertFalse(it.moveToFirst()) }
            }
        } finally { db.close(); context.deleteDatabase(name) }
    }
}
