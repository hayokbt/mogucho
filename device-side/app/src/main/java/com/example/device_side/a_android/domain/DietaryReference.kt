package com.example.device_side.a_android.domain

import android.content.Context
import com.example.device_side.a_android.data.local.entity.ProfileEntity
import org.json.JSONObject
import kotlin.math.roundToInt

/** 指標ごとの意味を保持する。推奨量を耐容上限と取り違えない。 */
data class NutrientReference(val lower: Double? = null, val upper: Double? = null, val kind: String) {
    val target: Double? get() = when {
        kind == "maximum" -> null
        lower != null && upper != null -> (lower + upper) / 2
        else -> lower
    }
}
data class DietaryTargets(val energy: Double? = null, val protein: Double? = null,
    val references: Map<String, NutrientReference> = emptyMap(), val note: String = "") {
    fun asMap(): Map<String, Double?> = references.mapValues { it.value.target } +
        mapOf("energy_kcal" to energy, "protein_g" to protein)
}
class DietaryReference(private val rows: List<Row> = emptyList(), private val stages: Map<String, Stage> = emptyMap()) {
    data class Row(val minAge: Int, val maxAge: Int, val sex: String, val energy: List<Double?>, val protein: Double,
        val nutrients: Map<String, NutrientReference> = mapOf("protein_g" to NutrientReference(protein, kind = "recommended")),
        val ironMenstruating: NutrientReference? = null)
    data class Stage(val energyAdd: Double, val add: Map<String, Double>, val replace: Map<String, NutrientReference>)
    fun targets(profile: ProfileEntity?): DietaryTargets {
        if (profile == null || !profile.referenceEligible || profile.lifeStage == "unspecified") return DietaryTargets()
        if (profile.lifeStage != "none" && (profile.sex != "女性" || profile.age !in 12..59)) return DietaryTargets()
        val row = rows.firstOrNull { profile.age in it.minAge..it.maxAge && profile.sex == it.sex } ?: return DietaryTargets()
        // 1〜5歳は表が普通のみ。75歳以上の高い活動レベルは未設定のまま保持。
        var energy = row.energy.getOrNull(if (profile.age < 6) 1 else profile.activityLevel - 1)
        val refs = row.nutrients.toMutableMap()
        if (profile.sex == "女性" && profile.menstruating && profile.lifeStage == "none") {
            if (row.ironMenstruating == null) refs.remove("iron_mg") else refs["iron_mg"] = row.ironMenstruating
        }
        val stage = stages[profile.lifeStage]
        if (profile.lifeStage != "none" && stage == null) return DietaryTargets()
        if (stage != null) {
            energy = energy?.plus(stage.energyAdd)
            refs.putAll(stage.replace)
            stage.add.forEach { (key, add) -> refs[key]?.let { refs[key] = it.copy(lower = it.lower?.plus(add)) } }
        }
        var note = "年齢・性別・活動量に対応する参考値です。"
        if (profile.useWeightEnergy) {
            val bmi = profile.weightKg / (profile.heightCm / 100).let { it * it }
            if (profile.age >= 18 && profile.lifeStage == "none" && bmi in 18.5..24.9 && energy != null) {
                val index = when { profile.age < 30 -> 0; profile.age < 50 -> 1; profile.age < 65 -> 2; profile.age < 75 -> 3; else -> 4 }
                val basal = (if (profile.sex == "男性") listOf(23.7, 22.5, 21.8, 21.6, 21.5)
                    else listOf(22.1, 21.9, 20.7, 20.7, 20.7))[index]
                val pal = when { profile.age < 65 -> listOf(1.5, 1.75, 2.0); profile.age < 75 -> listOf(1.5, 1.7, 1.9); else -> listOf(1.4, 1.7, null) }.getOrNull(profile.activityLevel - 1)
                energy = pal?.let { (basal * profile.weightKg * it).roundToInt().toDouble() }
                note = "体重×基礎代謝基準値×活動係数によるエネルギーの概算です。"
            } else note = "体重による概算の対象外のため、参照体位の表を使います。"
        }
        refs.filterValues { it.kind == "energy_percent" }.forEach { (key, ref) ->
            if (energy == null) refs.remove(key) else {
                val scale = energy / 100 / if (key == "fat_g") 9 else 4
                refs[key] = NutrientReference(ref.lower?.times(scale), ref.upper?.times(scale), "range")
            }
        }
        energy?.let { refs["energy_kcal"] = NutrientReference(it, kind = "estimated_energy") }
        if (energy == null) note += " 選択した活動量のエネルギー基準はありません。"
        return DietaryTargets(energy, refs["protein_g"]?.target, refs.toMap(), note)
    }
    companion object {
        val stageLabels = linkedMapOf("none" to "該当なし", "pregnancy_early" to "妊娠初期", "pregnancy_middle" to "妊娠中期",
            "pregnancy_late" to "妊娠後期", "breastfeeding" to "授乳中", "unspecified" to "未選択（参考値を表示しない）")
        fun load(context: Context): DietaryReference = parse(context.assets.open("dietary_reference_2025.json").bufferedReader().use { it.readText() })
        fun parse(text: String): DietaryReference {
            val root = JSONObject(text)
            fun optional(o: JSONObject, key: String) = if (o.isNull(key)) null else o.getDouble(key)
            fun ref(o: JSONObject) = NutrientReference(optional(o, "lower"), optional(o, "upper"), o.getString("kind"))
            fun refs(o: JSONObject) = o.keys().asSequence().associateWith { ref(o.getJSONObject(it)) }
            val data = root.getJSONArray("rows")
            val rows = (0 until data.length()).map { i ->
                val row = data.getJSONObject(i)
                val nutrients = refs(row.getJSONObject("nutrients"))
                val energy = row.getJSONArray("energy")
                Row(row.getInt("min_age"), row.getInt("max_age"), row.getString("sex"),
                    (0..2).map { if (energy.isNull(it)) null else energy.getDouble(it) },
                    nutrients.getValue("protein_g").lower!!, nutrients,
                    if (row.isNull("iron_menstruating")) null else ref(row.getJSONObject("iron_menstruating")))
            }
            val dataStages = root.getJSONObject("stages")
            val stages = dataStages.keys().asSequence().associateWith { key ->
                val stage = dataStages.getJSONObject(key)
                val add = stage.getJSONObject("add")
                Stage(stage.getDouble("energy_add"), add.keys().asSequence().associateWith { add.getDouble(it) }, refs(stage.getJSONObject("replace")))
            }
            return DietaryReference(rows, stages)
        }
    }
}
