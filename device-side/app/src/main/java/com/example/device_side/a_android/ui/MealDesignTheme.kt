package com.example.device_side.a_android.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.sp

internal val DeepForest = Color(0xFF123E2D)
internal val Cream: Color @Composable get() = MaterialTheme.colorScheme.background
internal val Forest: Color @Composable get() = MaterialTheme.colorScheme.onSurface
internal val Green: Color @Composable get() = MaterialTheme.colorScheme.primary
internal val Mint: Color @Composable get() = MaterialTheme.colorScheme.secondaryContainer
internal val Muted: Color @Composable get() = MaterialTheme.colorScheme.onSurfaceVariant
internal val Line: Color @Composable get() = MaterialTheme.colorScheme.outlineVariant
internal val Amber: Color @Composable get() = MaterialTheme.colorScheme.tertiaryContainer

@Composable
internal fun MealDesignTheme(mode: String = "light", content: @Composable () -> Unit) {
    val dark = mode == "dark" || (mode == "system" && isSystemInDarkTheme())
    val colors = if (dark) darkColorScheme(
        primary = Color(0xFFA8D5B3), onPrimary = Color(0xFF123E2D),
        background = Color(0xFF14221B), surface = Color(0xFF1C3025), onBackground = Color(0xFFE6EDDF),
        onSurface = Color(0xFFE6EDDF), secondaryContainer = Color(0xFF294B36),
        onSecondaryContainer = Color(0xFFD9EBCD), onSurfaceVariant = Color(0xFFB3C2AF),
        outlineVariant = Color(0xFF405A46), tertiaryContainer = Color(0xFFFFF0CC),
    ) else lightColorScheme(
        primary = Color(0xFF28694E), onPrimary = Color.White,
        secondary = Color(0xFF123E2D), background = Color(0xFFFAF9F1), surface = Color.White,
        onBackground = Color(0xFF123E2D), onSurface = Color(0xFF123E2D),
        secondaryContainer = Color(0xFFE5F2DD), onSecondaryContainer = Color(0xFF123E2D),
        onSurfaceVariant = Color(0xFF778377), outlineVariant = Color(0xFFE2E7DC),
        tertiaryContainer = Color(0xFFFFF0CC),
    )
    MaterialTheme(colorScheme = colors,
        typography = Typography(bodyLarge = TextStyle(fontSize = 14.sp, lineHeight = 20.sp))) {
        Surface(color = colors.background, contentColor = colors.onBackground, content = content)
    }
}
