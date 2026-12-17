package com.example.device_side

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.example.device_side.a_android.data.local.MIGRATION_2_3
import com.example.device_side.a_android.data.local.MealDatabase
import com.example.device_side.a_android.data.repository.MealRepository
import com.example.device_side.a_android.ui.sampleDraft
import com.example.device_side.a_android.domain.JapaneseTime
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

@RunWith(AndroidJUnit4::class)
class MealMigration3Test {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private fun legacy(name: String) {
        val asset = "com.example.device_side.a_android.data.local.MealDatabase/2.json"
        val schema = JSONObject(InstrumentationRegistry.getInstrumentation().context.assets.open(asset).bufferedReader().use { it.readText() }).getJSONObject("database")
        val path = context.getDatabasePath(name)
        path.parentFile!!.mkdirs()
        SQLiteDatabase.openOrCreateDatabase(path, null).use { db ->
            db.setForeignKeyConstraintsEnabled(true)
            val entities = schema.getJSONArray("entities")
            for (index in 0 until entities.length()) {
                val item = entities.getJSONObject(index)
                val table = item.getString("tableName")
                db.execSQL(item.getString("createSql").replace("\${TABLE_NAME}", table))
                item.optJSONArray("indices")?.let { indices -> for (i in 0 until indices.length()) db.execSQL(indices.getJSONObject(i).getString("createSql").replace("\${TABLE_NAME}", table)) }
            }
            val setup = schema.getJSONArray("setupQueries")
            for (i in 0 until setup.length()) db.execSQL(setup.getString(i))
            db.execSQL("INSERT INTO user_profiles VALUES(1,30,'女性',160.0,53.0,2,0,111,222)")
            db.execSQL("INSERT INTO characters VALUES(1,1,'egg','相棒',111,222)")
            db.execSQL("INSERT INTO meals VALUES(42,1,'old',NULL,NULL,'lunch',0,'1970-01-01',100.0,0.0,'partial','test','[]','meal_photos/old.jpg',111,222)")
            db.execSQL("INSERT INTO meal_ingredients VALUES(42,'rice','白米',100.0,0.8)")
            db.execSQL("INSERT INTO meal_nutrition(meal_id,energy_kcal) VALUES(42,0.0)")
            db.execSQL("INSERT INTO experience_logs VALUES(1,1,42,'meal:42','meal_recorded',10,111)")
            db.version = 2
        }
    }
    @Test fun versionTwoKeepsRecordsAndMarksOldUnspecifiedProfile() = runBlocking {
        val name = "v3-${UUID.randomUUID()}.db"
        legacy(name)
        val db = Room.databaseBuilder(context, MealDatabase::class.java, name).addMigrations(MIGRATION_2_3).build()
        try {
            val snapshot = MealRepository(db).snapshot.first()!!
            assertEquals("unspecified", snapshot.profile.lifeStage)
            assertFalse(snapshot.profile.referenceEligible)
            val meal = snapshot.meals.single()
            assertEquals("食事", meal.meal.dishName)
            assertEquals(0.0, meal.nutrition!!.values.energy_kcal!!, 0.0)
            assertNull(meal.nutrition!!.values.protein_g)
            assertEquals("meal_photos/old.jpg", meal.meal.imagePath)
            assertEquals(10, snapshot.character!!.logs.sumOf { it.delta })
            for (table in listOf("meals", "meal_ingredients")) db.query("PRAGMA table_info($table)", null).use { cursor ->
                while (cursor.moveToNext()) assertFalse(cursor.getString(1).contains("confidence"))
            }
        } finally { db.close(); context.deleteDatabase(name) }
    }
    @Test fun allDeletedIdsAreNotReusedAfterVersionTwoMigration() = runBlocking {
        val name = "v3-sequence-${UUID.randomUUID()}.db"
        legacy(name)
        SQLiteDatabase.openDatabase(context.getDatabasePath(name).path, null, SQLiteDatabase.OPEN_READWRITE).use { db ->
            db.execSQL("DELETE FROM experience_logs")
            db.execSQL("DELETE FROM meal_nutrition")
            db.execSQL("DELETE FROM meal_ingredients")
            db.execSQL("DELETE FROM meals")
            db.execSQL("UPDATE sqlite_sequence SET seq=900 WHERE name='meals'")
            db.execSQL("UPDATE sqlite_sequence SET seq=800 WHERE name='experience_logs'")
        }
        val db = Room.databaseBuilder(context, MealDatabase::class.java, name).addMigrations(MIGRATION_2_3).build()
        try {
            val repository = MealRepository(db)
            val result = repository.saveMeal(sampleDraft("new", "昼食", JapaneseTime.timestamp("2026-12-18", "12:00")))
            assertTrue(result.id > 900)
            assertTrue(repository.snapshot.first()!!.character!!.logs.single().logId > 800)
        } finally { db.close(); context.deleteDatabase(name) }
    }
}
