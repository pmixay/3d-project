package com.hefest.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/**
 * Colours. Taken from the printer itself: the teal of the enclosure and the
 * orange of the hotend. Secondary text stays bright (no mid-grey text).
 */
object C {
    val bg = Color(0xFF0B0F10)
    val card = Color(0xFF161D1F)
    val cardHigh = Color(0xFF202A2D)
    val stroke = Color(0xFF2A3639)
    val text = Color(0xFFF3F7F8)
    val text2 = Color(0xFFCAD5D8)
    val accent = Color(0xFF3CC6CF)
    val accentDeep = Color(0xFF1E7C84)
    val onAccent = Color(0xFF041517)
    val hot = Color(0xFFFF8A3D)
    val warn = Color(0xFFFFC145)
    val danger = Color(0xFFFF6A5C)
    val ok = Color(0xFF5EDB8F)
}

@Composable
fun HefestTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = C.accent,
            onPrimary = C.onAccent,
            secondary = C.hot,
            background = C.bg,
            onBackground = C.text,
            surface = C.card,
            onSurface = C.text,
            surfaceVariant = C.cardHigh,
            onSurfaceVariant = C.text2,
            surfaceContainerHigh = C.cardHigh,
            surfaceContainerLow = C.card,
            surfaceContainer = C.card,
            outline = C.stroke,
            error = C.danger,
        ),
        typography = Typography(
            titleLarge = TextStyle(fontSize = 22.sp, fontWeight = FontWeight.Bold, color = C.text),
            titleMedium = TextStyle(fontSize = 17.sp, fontWeight = FontWeight.SemiBold, color = C.text),
            bodyLarge = TextStyle(fontSize = 16.sp, color = C.text),
            bodyMedium = TextStyle(fontSize = 14.sp, color = C.text2),
            labelLarge = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.SemiBold),
        ),
        content = content,
    )
}
