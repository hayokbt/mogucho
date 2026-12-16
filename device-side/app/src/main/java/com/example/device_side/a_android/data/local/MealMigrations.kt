package com.example.device_side.a_android.data.local

import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import org.json.JSONArray

/** 金額だけを廃止し、食事・栄養・経験値とその参照を同一トランザクションで引き継ぐ。 */
val MIGRATION_1_2: Migration = object : Migration(1, 2) {
    override fun migrate(db: SupportSQLiteDatabase) {
        val mealSequence = sequence(db, "meals")
        val logSequence = sequence(db, "experience_logs")
        // 親テーブル再作成時のCASCADE/SET NULLを避けるため、子を退避して先に外す。
        db.execSQL("CREATE TEMP TABLE migration_ingredients AS SELECT meal_id, ingredient_id, name, estimated_weight_g, confidence FROM meal_ingredients")
        db.execSQL("CREATE TEMP TABLE migration_nutrition AS SELECT * FROM meal_nutrition")
        db.execSQL("CREATE TEMP TABLE migration_experience AS SELECT * FROM experience_logs")
        db.execSQL("DROP TABLE experience_logs")
        db.execSQL("DROP TABLE meal_nutrition")
        db.execSQL("DROP TABLE meal_ingredients")

        db.execSQL("""CREATE TABLE meals_new (
            meal_id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            user_id INTEGER NOT NULL, analysis_id TEXT, dish_name TEXT, dish_confidence REAL,
            meal_type TEXT NOT NULL, eaten_at INTEGER NOT NULL, meal_date TEXT NOT NULL,
            estimated_total_weight_g REAL NOT NULL, unidentified_weight_g REAL NOT NULL,
            nutrition_status TEXT NOT NULL, model_version TEXT NOT NULL, warnings_json TEXT NOT NULL,
            image_path TEXT, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES user_profiles(user_id) ON UPDATE NO ACTION ON DELETE CASCADE
        )""".trimIndent())
        val mealColumns = "meal_id, user_id, analysis_id, dish_name, dish_confidence, meal_type, eaten_at, meal_date, estimated_total_weight_g, unidentified_weight_g, nutrition_status, model_version, warnings_json, image_path, created_at, updated_at"
        db.execSQL("INSERT INTO meals_new ($mealColumns) SELECT $mealColumns FROM meals")
        db.execSQL("DROP TABLE meals")
        db.execSQL("ALTER TABLE meals_new RENAME TO meals")
        db.execSQL("CREATE UNIQUE INDEX index_meals_analysis_id ON meals(analysis_id)")
        db.execSQL("CREATE INDEX index_meals_user_id_meal_date ON meals(user_id, meal_date)")
        db.execSQL("CREATE INDEX index_meals_user_id_eaten_at ON meals(user_id, eaten_at)")

        db.execSQL("""CREATE TABLE meal_ingredients (
            meal_id INTEGER NOT NULL, ingredient_id TEXT NOT NULL, name TEXT NOT NULL,
            estimated_weight_g REAL NOT NULL, confidence REAL NOT NULL,
            PRIMARY KEY(meal_id, ingredient_id),
            FOREIGN KEY(meal_id) REFERENCES meals(meal_id) ON UPDATE NO ACTION ON DELETE CASCADE
        )""".trimIndent())
        db.execSQL("INSERT INTO meal_ingredients SELECT * FROM migration_ingredients")

        db.execSQL("""CREATE TABLE meal_nutrition (
            meal_id INTEGER NOT NULL PRIMARY KEY, $NUTRIENTS_V2,
            FOREIGN KEY(meal_id) REFERENCES meals(meal_id) ON UPDATE NO ACTION ON DELETE CASCADE
        )""".trimIndent())
        db.execSQL("INSERT INTO meal_nutrition SELECT * FROM migration_nutrition")

        db.execSQL("""CREATE TABLE experience_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            character_id INTEGER NOT NULL, meal_id INTEGER, event_key TEXT NOT NULL,
            event_type TEXT NOT NULL, experience_delta INTEGER NOT NULL, earned_at INTEGER NOT NULL,
            FOREIGN KEY(character_id) REFERENCES characters(character_id) ON UPDATE NO ACTION ON DELETE CASCADE,
            FOREIGN KEY(meal_id) REFERENCES meals(meal_id) ON UPDATE NO ACTION ON DELETE SET NULL
        )""".trimIndent())
        db.execSQL("INSERT INTO experience_logs SELECT * FROM migration_experience")
        db.execSQL("CREATE UNIQUE INDEX index_experience_logs_event_key ON experience_logs(event_key)")
        db.execSQL("CREATE INDEX index_experience_logs_character_id ON experience_logs(character_id)")
        db.execSQL("CREATE INDEX index_experience_logs_meal_id ON experience_logs(meal_id)")
        restoreSequence(db, "meals", mealSequence)
        restoreSequence(db, "experience_logs", logSequence)

        // 値を読んだカーソルを閉じてから更新する。価格以外の警告や元の解析値は維持する。
        val warnings = db.query("SELECT meal_id, warnings_json FROM meals").use { cursor ->
            buildList { while (cursor.moveToNext()) add(cursor.getLong(0) to cursor.getString(1)) }
        }
        warnings.forEach { (id, original) ->
            val cleaned = removePriceWarnings(original)
            if (cleaned != original) db.execSQL("UPDATE meals SET warnings_json=? WHERE meal_id=?", arrayOf<Any>(cleaned, id))
        }
        db.execSQL("DROP TABLE budget_settings")
        db.execSQL("DROP TABLE migration_ingredients")
        db.execSQL("DROP TABLE migration_nutrition")
        db.execSQL("DROP TABLE migration_experience")
        db.query("PRAGMA foreign_key_check").use { check(!it.moveToFirst()) { "移行後の食事データの参照が不正です。" } }
    }
}

// 移行先の列定義は固定し、将来Entityへ項目を追加してもv1→v2の処理を変えない。
private const val NUTRIENTS_V2 = "energy_kcal REAL, protein_g REAL, fat_g REAL, carbohydrate_g REAL, " +
    "fiber_g REAL, salt_equivalent_g REAL, calcium_mg REAL, iron_mg REAL, potassium_mg REAL, " +
    "magnesium_mg REAL, zinc_mg REAL, vitamin_a_ug REAL, vitamin_b1_mg REAL, vitamin_b2_mg REAL, " +
    "vitamin_b6_mg REAL, vitamin_b12_ug REAL, vitamin_c_mg REAL, vitamin_d_ug REAL, vitamin_e_mg REAL"

private fun sequence(db: SupportSQLiteDatabase, table: String): Long =
    db.query("SELECT seq FROM sqlite_sequence WHERE name=?", arrayOf(table)).use { if (it.moveToFirst()) it.getLong(0) else 0L }

private fun restoreSequence(db: SupportSQLiteDatabase, table: String, value: Long) {
    // 削除済みの大きいIDも再利用しない。XPイベントキーとの衝突を防ぐ。
    db.execSQL("INSERT INTO sqlite_sequence(name, seq) SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name=?)", arrayOf<Any>(table, value, table))
    db.execSQL("UPDATE sqlite_sequence SET seq=MAX(seq, ?) WHERE name=?", arrayOf<Any>(value, table))
}

private fun removePriceWarnings(original: String): String = runCatching {
    val values = JSONArray(original)
    val kept = JSONArray()
    var removed = false
    for (index in 0 until values.length()) {
        val value = values.get(index)
        if (value is String && value.trimStart().startsWith("PRICE_")) removed = true
        else kept.put(value)
    }
    if (removed) kept.toString() else original
}.getOrDefault(original)
