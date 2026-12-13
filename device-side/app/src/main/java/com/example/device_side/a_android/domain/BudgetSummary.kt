package com.example.device_side.a_android.domain

import com.example.device_side.a_android.data.local.entity.*
import java.time.*
import java.time.temporal.TemporalAdjusters

object JapaneseTime {
    val zone: ZoneId = ZoneId.of("Asia/Tokyo")
    fun date(millis: Long): LocalDate = Instant.ofEpochMilli(millis).atZone(zone).toLocalDate()
    fun today(): LocalDate = LocalDate.now(zone)
    fun timestamp(date: String, time: String): Long =
        LocalDateTime.of(LocalDate.parse(date), LocalTime.parse(time)).atZone(zone).toInstant().toEpochMilli()
}

data class PeriodBudget(val start: LocalDate, val end: LocalDate, val budget: Int?, val spent: Long, val daysLeft: Int) {
    val remaining: Long? get() = budget?.toLong()?.minus(spent)
    val dailyAllowance: Long? get() = remaining?.coerceAtLeast(0)?.div(daysLeft)
}

fun periodBudget(meals: List<StoredMeal>, settings: BudgetEntity?, today: LocalDate, monthly: Boolean): PeriodBudget {
    val start = if (monthly) today.withDayOfMonth(1) else today.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))
    val end = if (monthly) today.with(TemporalAdjusters.lastDayOfMonth()) else start.plusDays(6)
    val spent = meals.filter { LocalDate.parse(it.meal.mealDate) in start..end }.sumOf { it.meal.priceYen.toLong() }
    return PeriodBudget(start, end, if (monthly) settings?.monthly else settings?.weekly,
        spent, (java.time.temporal.ChronoUnit.DAYS.between(today, end) + 1).toInt())
}

/** 同時に設定された上限のうち最も小さい利用可能額を採用。超過時は0。 */
fun availableMealBudget(meals: List<StoredMeal>, settings: BudgetEntity?, today: LocalDate): Long? =
    listOfNotNull(settings?.perMeal?.toLong(),
        periodBudget(meals, settings, today, false).dailyAllowance,
        periodBudget(meals, settings, today, true).dailyAllowance).minOrNull()
