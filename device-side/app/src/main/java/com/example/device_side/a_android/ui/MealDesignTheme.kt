package com.example.device_side.a_android.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.sp

internal val Cream = Color(0xFFFAF9F1)
internal val Forest = Color(0xFF123E2D)
internal val Green = Color(0xFF28694E)
internal val Mint = Color(0xFFE5F2DD)
internal val Muted = Color(0xFF778377)
internal val Line = Color(0xFFE2E7DC)
internal val Amber = Color(0xFFFFF0CC)

@Composable
internal fun MealDesignTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = lightColorScheme(
            primary = Green, onPrimary = Color.White,
            secondary = Forest, background = Cream, surface = Cream,
            onBackground = Forest, onSurface = Forest,
            surfaceVariant = Mint, outline = Line,
            secondaryContainer = Mint, onSecondaryContainer = Forest,
        ),
        typography = androidx.compose.material3.Typography(
            bodyLarge = TextStyle(fontSize = 14.sp, lineHeight = 20.sp),
        ),
        content = {
            androidx.compose.material3.Surface(color = Cream, contentColor = Forest, content = content)
        },
    )
}
