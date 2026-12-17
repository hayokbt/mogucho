package com.example.device_side.a_android.domain

import com.example.device_side.a_android.data.local.entity.StoredMeal
import java.time.LocalDate

data class DailyNutrition(val date: LocalDate, val mealCount: Int, val totals: Map<String, NutrientTotal>)
data class NutrientTrend(val average: Double?, val knownDays: Int, val completeDays: Int, val partialDays: Int,
    val previousAverage: Double?, val reference: NutrientReference?) {
    fun comparison(): String {
        val value = average ?: return "記録なし"
        val ref = reference ?: return "参考値なし"
        if (partialDays > 0) return "部分値を含むため比較を保留"
        if (knownDays < 3) return "傾向の参考には3日以上の記録が必要です"
        return when (ref.kind) {
            "adequate" -> "目安量との比較（不足は判定しません）"
            "maximum" -> if (value >= ref.upper!!) "記録平均が目標上限以上です" else "記録平均は目標上限未満です"
            "range" -> when { value < ref.lower!! -> "記録平均が目標範囲より少なめです"; value > ref.upper!! -> "記録平均が目標範囲より多めです"; else -> "記録平均は目標範囲内です" }
            "estimated_energy" -> "記録平均とエネルギー参考値を表示しています"
            else -> if (value < ref.lower!!) "記録平均が参考値より少なめです" else "記録平均は参考値以上です"
        }
    }
}
data class NutritionTrends(val days: List<DailyNutrition>, val recordedDays: Int, val nutrients: Map<String, NutrientTrend>)

/** 未記録日・未知の栄養を0として平均しない。未来の記録は対象外。 */
fun nutritionTrends(meals: List<StoredMeal>, today: LocalDate, period: Int, targets: DietaryTargets): NutritionTrends {
    require(period == 7 || period == 30)
    val byDate = meals.groupBy { LocalDate.parse(it.meal.mealDate) }
    fun daily(end: LocalDate) = (period - 1 downTo 0).map { offset ->
        val date = end.minusDays(offset.toLong())
        val recorded = byDate[date].orEmpty()
        DailyNutrition(date, recorded.size, nutritionSummary(recorded))
    }
    val days = daily(today)
    val previous = daily(today.minusDays(period.toLong()))
    val refs = targets.references
    val nutrients = days.first().totals.keys.associateWith { key ->
        val known = days.filter { it.totals.getValue(key).knownTotal != null }
        val prior = previous.filter { it.totals.getValue(key).knownTotal != null }
        NutrientTrend(known.takeIf { it.isNotEmpty() }?.map { it.totals.getValue(key).knownTotal!! }?.average(),
            known.size, known.count { it.totals.getValue(key).complete },
            days.count { it.mealCount > 0 && !it.totals.getValue(key).complete },
            prior.takeIf { it.size >= 3 && it.all { day -> day.totals.getValue(key).complete } &&
                previous.none { day -> day.mealCount > 0 && !day.totals.getValue(key).complete } && known.size >= 3 &&
                days.none { day -> day.mealCount > 0 && !day.totals.getValue(key).complete } }
                ?.map { it.totals.getValue(key).knownTotal!! }?.average(), refs[key])
    }
    return NutritionTrends(days, days.count { it.mealCount > 0 }, nutrients)
}
