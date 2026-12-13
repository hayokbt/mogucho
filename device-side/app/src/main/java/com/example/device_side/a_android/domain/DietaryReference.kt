package com.example.device_side.a_android.domain

import android.content.Context
import com.example.device_side.a_android.data.local.entity.ProfileEntity
import org.json.JSONObject

data class DietaryTargets(val energy: Double? = null, val protein: Double? = null)
class DietaryReference(private val rows: List<Row> = emptyList()) {
    data class Row(val minAge: Int, val maxAge: Int, val sex: String, val energy: List<Double?>, val protein: Double)
    fun targets(profile: ProfileEntity?): DietaryTargets {
        if (profile == null || !profile.referenceEligible) return DietaryTargets()
        val row = rows.firstOrNull { profile.age in it.minAge..it.maxAge && profile.sex == it.sex } ?: return DietaryTargets()
        return DietaryTargets(row.energy.getOrNull(profile.activityLevel - 1), row.protein)
    }
    companion object {
        fun load(context: Context): DietaryReference {
            val root = context.assets.open("dietary_reference_2025.json").bufferedReader().use { JSONObject(it.readText()) }
            val data = root.getJSONArray("rows")
            return DietaryReference((0 until data.length()).map { i ->
                val row = data.getJSONArray(i)
                Row(row.getInt(0), row.getInt(1), row.getString(2),
                    (3..5).map { if (row.isNull(it)) null else row.getDouble(it) }, row.getDouble(6))
            })
        }
    }
}
