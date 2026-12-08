package com.example.device_side.a_android.ui

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate

/** 写真素材の代わりに使う、デザイン確認用の食事イラスト。 */
@Composable
internal fun MealIllustration(modifier: Modifier = Modifier) {
    Canvas(modifier) {
        val scale = size.minDimension / 300f
        val origin = Offset((size.width - 300f * scale) / 2, (size.height - 300f * scale) / 2)
        fun point(x: Float, y: Float) = origin + Offset(x * scale, y * scale)
        fun circle(color: Color, radius: Float, x: Float, y: Float) =
            drawCircle(color, radius * scale, point(x, y))
        drawRect(Color(0xFFCDAA50))
        for (i in 0..6) {
            drawLine(Color(0xFFD6B45E), Offset(0f, i * size.height / 6),
                Offset(size.width, i * size.height / 6 - 45 * scale), 2 * scale)
        }
        circle(Color(0xFFB5933E), 116f, 156f, 159f)
        circle(Color(0xFFF6F0D5), 114f, 150f, 147f)
        circle(Color(0xFFE4DABD), 99f, 150f, 147f)
        circle(Color(0xFFFFFBE9), 95f, 150f, 147f)
        // ごはん
        circle(Color(0xFFFFFFF3), 47f, 180f, 112f)
        for (i in 0..42) {
            val x = 151f + (i * 17 % 57)
            val y = 80f + (i * 11 % 59)
            if ((x - 180) * (x - 180) + (y - 112) * (y - 112) < 1500) {
                drawLine(Color(0xFFDCDCC7), point(x, y), point(x + 3, y + 2), scale)
            }
        }
        // グリルチキン
        rotate(-28f, point(119f, 175f)) {
            drawRoundRect(Color(0xFFC98B42), point(78f, 133f), Size(77 * scale, 88 * scale),
                androidx.compose.ui.geometry.CornerRadius(22 * scale))
            drawRoundRect(Color(0xFFF0C98A), point(82f, 137f), Size(69 * scale, 80 * scale),
                androidx.compose.ui.geometry.CornerRadius(20 * scale))
            for (i in 0..4) {
                drawLine(Color(0xFFA76F35), point(87f, 148f + i * 14), point(145f, 148f + i * 14), 3 * scale)
            }
        }
        // ブロッコリー
        for ((x, y) in listOf(92f to 104f, 109f to 91f, 119f to 108f, 192f to 185f, 212f to 177f, 209f to 198f)) {
            drawLine(Color(0xFF729058), point(x, y), point(x + 5, y + 17), 7 * scale)
            circle(Color(0xFF397048), 15f, x, y)
            circle(Color(0xFF538053), 8f, x - 6, y - 4)
            circle(Color(0xFF648B56), 5f, x + 5, y - 7)
        }
        drawCircle(Color(0xFFE0D7B9), 109 * scale, point(150f, 147f), style = Stroke(scale))
    }
}
