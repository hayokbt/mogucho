package com.example.device_side.a_android.data.local

import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase

/** 信頼度を廃止し、プロフィールと食事・栄養・画像・XPを保全する。 */
val MIGRATION_2_3: Migration = object : Migration(2, 3) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL("""ALTER TABLE user_profiles ADD COLUMN life_stage TEXT NOT NULL DEFAULT 'none'""")
        db.execSQL("""ALTER TABLE user_profiles ADD COLUMN menstruating INTEGER NOT NULL DEFAULT 0""")
        db.execSQL("""ALTER TABLE user_profiles ADD COLUMN use_weight_energy INTEGER NOT NULL DEFAULT 0""")
        db.execSQL("""UPDATE user_profiles SET life_stage='unspecified' WHERE reference_eligible=0""")
        val mealsSequence = db.query("SELECT seq FROM sqlite_sequence WHERE name='meals'").use { if (it.moveToFirst()) it.getLong(0) else 0L }
        val experience_logsSequence = db.query("SELECT seq FROM sqlite_sequence WHERE name='experience_logs'").use { if (it.moveToFirst()) it.getLong(0) else 0L }
        db.execSQL("""CREATE TEMP TABLE migration_v3_meal_ingredients AS SELECT * FROM meal_ingredients""")
        db.execSQL("""CREATE TEMP TABLE migration_v3_meal_nutrition AS SELECT * FROM meal_nutrition""")
        db.execSQL("""CREATE TEMP TABLE migration_v3_experience_logs AS SELECT * FROM experience_logs""")
        db.execSQL("""DROP TABLE experience_logs""")
        db.execSQL("""DROP TABLE meal_nutrition""")
        db.execSQL("""DROP TABLE meal_ingredients""")
        db.execSQL("""CREATE TABLE IF NOT EXISTS `meals_v3` (`meal_id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `user_id` INTEGER NOT NULL, `analysis_id` TEXT, `dish_name` TEXT, `meal_type` TEXT NOT NULL, `eaten_at` INTEGER NOT NULL, `meal_date` TEXT NOT NULL, `estimated_total_weight_g` REAL NOT NULL, `unidentified_weight_g` REAL NOT NULL, `nutrition_status` TEXT NOT NULL, `model_version` TEXT NOT NULL, `warnings_json` TEXT NOT NULL, `image_path` TEXT, `created_at` INTEGER NOT NULL, `updated_at` INTEGER NOT NULL, FOREIGN KEY(`user_id`) REFERENCES `user_profiles`(`user_id`) ON UPDATE NO ACTION ON DELETE CASCADE )""")
        db.execSQL("""INSERT INTO meals_v3 (meal_id,user_id,analysis_id,dish_name,meal_type,eaten_at,meal_date,estimated_total_weight_g,unidentified_weight_g,nutrition_status,model_version,warnings_json,image_path,created_at,updated_at) SELECT meal_id,user_id,analysis_id,COALESCE(NULLIF(TRIM(dish_name), ''), '食事'),meal_type,eaten_at,meal_date,estimated_total_weight_g,unidentified_weight_g,nutrition_status,model_version,warnings_json,image_path,created_at,updated_at FROM meals""")
        db.execSQL("""DROP TABLE meals""")
        db.execSQL("""ALTER TABLE meals_v3 RENAME TO meals""")
        db.execSQL("""CREATE UNIQUE INDEX IF NOT EXISTS `index_meals_analysis_id` ON `meals` (`analysis_id`)""")
        db.execSQL("""CREATE INDEX IF NOT EXISTS `index_meals_user_id_meal_date` ON `meals` (`user_id`, `meal_date`)""")
        db.execSQL("""CREATE INDEX IF NOT EXISTS `index_meals_user_id_eaten_at` ON `meals` (`user_id`, `eaten_at`)""")
        db.execSQL("""CREATE TABLE IF NOT EXISTS `meal_ingredients` (`meal_id` INTEGER NOT NULL, `ingredient_id` TEXT NOT NULL, `name` TEXT NOT NULL, `estimated_weight_g` REAL NOT NULL, PRIMARY KEY(`meal_id`, `ingredient_id`), FOREIGN KEY(`meal_id`) REFERENCES `meals`(`meal_id`) ON UPDATE NO ACTION ON DELETE CASCADE )""")
        db.execSQL("""INSERT INTO meal_ingredients (meal_id,ingredient_id,name,estimated_weight_g) SELECT meal_id,ingredient_id,name,estimated_weight_g FROM migration_v3_meal_ingredients""")
        db.execSQL("""DROP TABLE migration_v3_meal_ingredients""")
        db.execSQL("""CREATE TABLE IF NOT EXISTS `meal_nutrition` (`meal_id` INTEGER NOT NULL, `energy_kcal` REAL, `protein_g` REAL, `fat_g` REAL, `carbohydrate_g` REAL, `fiber_g` REAL, `salt_equivalent_g` REAL, `calcium_mg` REAL, `iron_mg` REAL, `potassium_mg` REAL, `magnesium_mg` REAL, `zinc_mg` REAL, `vitamin_a_ug` REAL, `vitamin_b1_mg` REAL, `vitamin_b2_mg` REAL, `vitamin_b6_mg` REAL, `vitamin_b12_ug` REAL, `vitamin_c_mg` REAL, `vitamin_d_ug` REAL, `vitamin_e_mg` REAL, PRIMARY KEY(`meal_id`), FOREIGN KEY(`meal_id`) REFERENCES `meals`(`meal_id`) ON UPDATE NO ACTION ON DELETE CASCADE )""")
        db.execSQL("""INSERT INTO meal_nutrition (meal_id,energy_kcal,protein_g,fat_g,carbohydrate_g,fiber_g,salt_equivalent_g,calcium_mg,iron_mg,potassium_mg,magnesium_mg,zinc_mg,vitamin_a_ug,vitamin_b1_mg,vitamin_b2_mg,vitamin_b6_mg,vitamin_b12_ug,vitamin_c_mg,vitamin_d_ug,vitamin_e_mg) SELECT meal_id,energy_kcal,protein_g,fat_g,carbohydrate_g,fiber_g,salt_equivalent_g,calcium_mg,iron_mg,potassium_mg,magnesium_mg,zinc_mg,vitamin_a_ug,vitamin_b1_mg,vitamin_b2_mg,vitamin_b6_mg,vitamin_b12_ug,vitamin_c_mg,vitamin_d_ug,vitamin_e_mg FROM migration_v3_meal_nutrition""")
        db.execSQL("""DROP TABLE migration_v3_meal_nutrition""")
        db.execSQL("""CREATE TABLE IF NOT EXISTS `experience_logs` (`log_id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `character_id` INTEGER NOT NULL, `meal_id` INTEGER, `event_key` TEXT NOT NULL, `event_type` TEXT NOT NULL, `experience_delta` INTEGER NOT NULL, `earned_at` INTEGER NOT NULL, FOREIGN KEY(`character_id`) REFERENCES `characters`(`character_id`) ON UPDATE NO ACTION ON DELETE CASCADE , FOREIGN KEY(`meal_id`) REFERENCES `meals`(`meal_id`) ON UPDATE NO ACTION ON DELETE SET NULL )""")
        db.execSQL("""INSERT INTO experience_logs (log_id,character_id,meal_id,event_key,event_type,experience_delta,earned_at) SELECT log_id,character_id,meal_id,event_key,event_type,experience_delta,earned_at FROM migration_v3_experience_logs""")
        db.execSQL("""CREATE UNIQUE INDEX IF NOT EXISTS `index_experience_logs_event_key` ON `experience_logs` (`event_key`)""")
        db.execSQL("""CREATE INDEX IF NOT EXISTS `index_experience_logs_character_id` ON `experience_logs` (`character_id`)""")
        db.execSQL("""CREATE INDEX IF NOT EXISTS `index_experience_logs_meal_id` ON `experience_logs` (`meal_id`)""")
        db.execSQL("""DROP TABLE migration_v3_experience_logs""")
        db.execSQL("INSERT INTO sqlite_sequence(name,seq) SELECT 'meals',? WHERE NOT EXISTS(SELECT 1 FROM sqlite_sequence WHERE name='meals')", arrayOf<Any>(mealsSequence))
        db.execSQL("UPDATE sqlite_sequence SET seq=MAX(seq, ?) WHERE name='meals'", arrayOf<Any>(mealsSequence))
        db.execSQL("INSERT INTO sqlite_sequence(name,seq) SELECT 'experience_logs',? WHERE NOT EXISTS(SELECT 1 FROM sqlite_sequence WHERE name='experience_logs')", arrayOf<Any>(experience_logsSequence))
        db.execSQL("UPDATE sqlite_sequence SET seq=MAX(seq, ?) WHERE name='experience_logs'", arrayOf<Any>(experience_logsSequence))
        db.query("PRAGMA foreign_key_check").use { check(!it.moveToFirst()) { "移行後の参照が不正です。" } }
    }
}
