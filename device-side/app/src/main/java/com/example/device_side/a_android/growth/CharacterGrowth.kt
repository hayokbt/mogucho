package com.example.device_side.a_android.growth

data class GrowthProgress(val totalXp: Long = 0) {
    val level: Int get() = (totalXp.coerceAtLeast(0) / 100 + 1).coerceAtMost(10).toInt()
    val currentXp: Int get() = if (level == 10) 100 else (totalXp.coerceAtLeast(0) % 100).toInt()
    val nextXp: Int get() = if (level == 10) 0 else 100 - currentXp
}
