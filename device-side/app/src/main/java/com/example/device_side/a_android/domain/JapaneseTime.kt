package com.example.device_side.a_android.domain

import java.time.*

object JapaneseTime {
    val zone: ZoneId = ZoneId.of("Asia/Tokyo")
    fun date(millis: Long): LocalDate = Instant.ofEpochMilli(millis).atZone(zone).toLocalDate()
    fun today(): LocalDate = LocalDate.now(zone)
    fun timestamp(date: String, time: String): Long =
        LocalDateTime.of(LocalDate.parse(date), LocalTime.parse(time)).atZone(zone).toInstant().toEpochMilli()
}
