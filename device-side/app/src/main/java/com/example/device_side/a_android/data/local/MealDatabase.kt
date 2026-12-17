package com.example.device_side.a_android.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import com.example.device_side.a_android.data.local.dao.LocalDao
import com.example.device_side.a_android.data.local.entity.*

@Database(entities = [ProfileEntity::class, MealEntity::class, IngredientEntity::class,
    NutritionEntity::class, CharacterEntity::class, ExperienceEntity::class],
    version = 3, exportSchema = true)
abstract class MealDatabase : RoomDatabase() {
    abstract fun localDao(): LocalDao
    companion object {
        @Volatile private var instance: MealDatabase? = null
        fun get(context: Context): MealDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(context.applicationContext, MealDatabase::class.java, "meals.db")
                .addMigrations(MIGRATION_1_2, MIGRATION_2_3)
                .build().also { instance = it }
        }
    }
}
